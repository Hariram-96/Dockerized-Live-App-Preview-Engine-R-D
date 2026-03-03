"""
Preview Engine — FastAPI Orchestrator

Manages Docker containers for live app previews.
Runs behind Traefik on port 80 — no extra ports needed.

Routes (via Traefik):
    POST   /api/preview/create     → Create preview container
    POST   /api/preview/push       → Push code files
    POST   /api/preview/install    → Install npm packages
    POST   /api/preview/delete     → Delete container
    GET    /api/preview/list       → List active containers
    GET    /api/preview/{id}       → Get container info
    GET    /health                 → Health check
"""

import os
import time
import secrets
import asyncio
import logging
from typing import Optional
from contextlib import asynccontextmanager

import docker
import httpx
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


# ─── Config ───────────────────────────────────────────────

DOMAIN = os.getenv("DOMAIN", "localhost")
IMAGE_NAME = os.getenv("IMAGE_NAME", "preview-sandbox:latest")
NETWORK_NAME = os.getenv("NETWORK_NAME", "preview-net")
MAX_CONTAINERS = int(os.getenv("MAX_CONTAINERS", "3"))
IDLE_TIMEOUT_MINUTES = int(os.getenv("IDLE_TIMEOUT_MINUTES", "15"))
CONTAINER_MEMORY_MB = int(os.getenv("CONTAINER_MEMORY_MB", "200"))
CONTAINER_CPUS = float(os.getenv("CONTAINER_CPUS", "0.5"))


# ─── Logger ───────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("preview-engine")


# ─── Docker Client ────────────────────────────────────────

docker_client = docker.from_env()


# ─── Container Store ─────────────────────────────────────

_containers: dict[str, dict] = {}


# ─── Models ──────────────────────────────────────────────

class CreateRequest(BaseModel):
    project_id: Optional[str] = None


class PushRequest(BaseModel):
    id: str
    files: list[dict]  # [{"path": "src/App.tsx", "content": "..."}]


class InstallRequest(BaseModel):
    id: str
    packages: list[str]


class DeleteRequest(BaseModel):
    id: str


# ─── Lifespan (startup / shutdown) ──────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("=" * 55)
    logger.info("  Preview Engine starting")
    logger.info(f"  Domain:         {DOMAIN}")
    logger.info(f"  Max containers: {MAX_CONTAINERS}")
    logger.info(f"  Idle timeout:   {IDLE_TIMEOUT_MINUTES} min")
    logger.info(f"  Memory/CPU:     {CONTAINER_MEMORY_MB}MB / {CONTAINER_CPUS} CPU")
    logger.info("=" * 55)

    # Recover any existing preview containers from a previous run
    await _recover_containers()

    # Start idle cleanup task
    cleanup_task = asyncio.create_task(_idle_cleanup_loop())

    yield

    # Shutdown — stop all preview containers
    cleanup_task.cancel()
    await _cleanup_all()


# ─── App ─────────────────────────────────────────────────

app = FastAPI(
    title="Preview Engine",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── ROUTES ──────────────────────────────────────────────

@app.post("/api/preview/create")
async def create_preview(req: CreateRequest):
    """Spin up a new Docker container with Vite + React."""

    if len(_containers) >= MAX_CONTAINERS:
        raise HTTPException(
            status_code=429,
            detail=f"Limit reached ({MAX_CONTAINERS} containers). Delete one first.",
        )

    preview_id = req.project_id or secrets.token_hex(4)
    container_name = f"preview-{preview_id}"
    hostname = f"{container_name}.{DOMAIN}"

    # Return existing
    if preview_id in _containers:
        _containers[preview_id]["last_activity"] = time.time()
        return _containers[preview_id]

    logger.info(f"[+] Creating: {container_name}")

    try:
        container = docker_client.containers.run(
            image=IMAGE_NAME,
            name=container_name,
            detach=True,
            mem_limit=f"{CONTAINER_MEMORY_MB}m",
            nano_cpus=int(CONTAINER_CPUS * 1e9),
            network=NETWORK_NAME,
            labels={
                "traefik.enable": "true",

                # ── Vite dev server (port 5173) ──
                f"traefik.http.routers.{container_name}.rule":
                    f"Host(`{hostname}`)",
                f"traefik.http.routers.{container_name}.entrypoints": "web",
                f"traefik.http.routers.{container_name}.priority": "20",
                f"traefik.http.routers.{container_name}.service": container_name,
                f"traefik.http.services.{container_name}.loadbalancer.server.port":
                    "5173",

                # ── Sync agent (port 3001) via /___sync path ──
                f"traefik.http.routers.{container_name}-sync.rule":
                    f"Host(`{hostname}`) && PathPrefix(`/___sync`)",
                f"traefik.http.routers.{container_name}-sync.entrypoints": "web",
                f"traefik.http.routers.{container_name}-sync.priority": "30",
                f"traefik.http.routers.{container_name}-sync.service":
                    f"{container_name}-sync",
                f"traefik.http.services.{container_name}-sync.loadbalancer.server.port":
                    "3001",
                f"traefik.http.middlewares.{container_name}-strip.stripprefix.prefixes":
                    "/___sync",
                f"traefik.http.routers.{container_name}-sync.middlewares":
                    f"{container_name}-strip",

                # ── Metadata ──
                "preview.managed": "true",
                "preview.id": preview_id,
            },
        )
    except docker.errors.APIError as e:
        raise HTTPException(status_code=500, detail=str(e))

    # Wait for Vite to boot
    await asyncio.sleep(3)

    info = {
        "id": preview_id,
        "container_id": container.id,
        "container_name": container_name,
        "preview_url": f"http://{hostname}",
        "sync_url": f"http://{hostname}/___sync",
        "internal_sync_url": f"http://{container_name}:3001",
        "status": "running",
        "created_at": time.time(),
        "last_activity": time.time(),
    }

    _containers[preview_id] = info
    logger.info(f"[✓] Ready: http://{hostname}")

    return info


@app.post("/api/preview/push")
async def push_code(req: PushRequest):
    """Push files → Vite HMR → instant preview update."""

    info = _containers.get(req.id)
    if not info:
        raise HTTPException(status_code=404, detail="Container not found")

    info["last_activity"] = time.time()

    try:
        async with httpx.AsyncClient(timeout=30) as http:
            resp = await http.post(
                f"{info['internal_sync_url']}/files",
                json={"files": req.files},
            )
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPError as e:
        raise HTTPException(status_code=500, detail=f"Sync failed: {e}")


@app.post("/api/preview/install")
async def install_packages(req: InstallRequest):
    """Install npm packages inside a container."""

    info = _containers.get(req.id)
    if not info:
        raise HTTPException(status_code=404, detail="Container not found")

    info["last_activity"] = time.time()

    try:
        async with httpx.AsyncClient(timeout=120) as http:
            resp = await http.post(
                f"{info['internal_sync_url']}/install",
                json={"packages": req.packages},
            )
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPError as e:
        raise HTTPException(status_code=500, detail=f"Install failed: {e}")


@app.post("/api/preview/delete")
async def delete_preview(req: DeleteRequest):
    """Stop and remove a preview container."""

    info = _containers.pop(req.id, None)
    if not info:
        return {"success": True, "detail": "Already deleted"}

    await _remove_container(info["container_id"], info["container_name"])
    return {"success": True}


@app.get("/api/preview/list")
async def list_previews():
    """List all active preview containers."""
    return list(_containers.values())


@app.get("/api/preview/{preview_id}")
async def get_preview(preview_id: str):
    """Get info for a specific preview container."""
    info = _containers.get(preview_id)
    if not info:
        raise HTTPException(status_code=404, detail="Container not found")
    return info


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "active_containers": len(_containers),
        "max_containers": MAX_CONTAINERS,
        "domain": DOMAIN,
    }


@app.post("/api/preview/sdk/command")
async def sdk_command(preview_id: str, command_type: str, payload: dict = Body(...)):
    """Send SDK command to preview for real-time control"""
    info = _containers.get(preview_id)
    if not info:
        raise HTTPException(status_code=404, detail="Preview not found")

    try:
        async with httpx.AsyncClient(timeout=10) as http:
            resp = await http.post(
                f"{info['internal_sync_url']}/sdk/command",
                json={"type": command_type, "payload": payload}
            )
            resp.raise_for_status()
            return {"success": True, "preview_id": preview_id, "command": command_type}
    except httpx.HTTPError as e:
        raise HTTPException(status_code=500, detail=f"SDK command failed: {e}")


# ─── Internal Helpers ────────────────────────────────────

async def _remove_container(container_id: str, name: str):
    """Stop and remove a Docker container."""
    try:
        container = docker_client.containers.get(container_id)
        container.stop(timeout=5)
        container.remove(force=True)
        logger.info(f"[-] Removed: {name}")
    except docker.errors.NotFound:
        logger.info(f"[-] Already gone: {name}")
    except docker.errors.APIError as e:
        logger.error(f"[!] Remove error for {name}: {e}")


async def _recover_containers():
    """On startup, recover any running preview containers from a previous run."""
    try:
        existing = docker_client.containers.list(
            filters={"label": "preview.managed=true"}
        )
        for container in existing:
            preview_id = container.labels.get("preview.id", "")
            if not preview_id:
                continue

            container_name = container.name
            hostname = f"{container_name}.{DOMAIN}"

            _containers[preview_id] = {
                "id": preview_id,
                "container_id": container.id,
                "container_name": container_name,
                "preview_url": f"http://{hostname}",
                "sync_url": f"http://{hostname}/___sync",
                "internal_sync_url": f"http://{container_name}:3001",
                "status": "running",
                "created_at": time.time(),
                "last_activity": time.time(),
            }
            logger.info(f"[↻] Recovered: {container_name}")

        if existing:
            logger.info(f"[↻] Recovered {len(existing)} containers")
    except Exception as e:
        logger.error(f"[!] Recovery failed: {e}")


async def _idle_cleanup_loop():
    """Background task: auto-delete containers idle for too long."""
    timeout = IDLE_TIMEOUT_MINUTES * 60

    while True:
        await asyncio.sleep(60)
        now = time.time()
        to_delete = [
            pid for pid, info in _containers.items()
            if (now - info["last_activity"]) > timeout
        ]
        for pid in to_delete:
            info = _containers.pop(pid, None)
            if info:
                logger.info(f"[idle] Auto-deleting: preview-{pid}")
                await _remove_container(info["container_id"], info["container_name"])


async def _cleanup_all():
    """Shutdown: stop all managed preview containers."""
    logger.info("[shutdown] Stopping all preview containers...")
    for pid in list(_containers.keys()):
        info = _containers.pop(pid, None)
        if info:
            await _remove_container(info["container_id"], info["container_name"])
    logger.info("[shutdown] Done")
