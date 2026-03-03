"""
SDK Routes for Preview Control
Allows external control of preview screens
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
import httpx

router = APIRouter()

# Models
class SetColorCommand(BaseModel):
    selector: str
    property: str
    value: str

class SetCSSVariableCommand(BaseModel):
    name: str
    value: str

class SetThemeCommand(BaseModel):
    theme: Dict[str, str]

class InjectCSSCommand(BaseModel):
    css: str

class ExecuteJSCommand(BaseModel):
    code: str

class SDKCommandRequest(BaseModel):
    preview_id: str
    type: str
    payload: Dict[str, Any]


@router.post("/sdk/setColor")
async def set_color(preview_id: str, command: SetColorCommand):
    """Set color for specific selector in preview"""
    return await send_sdk_command(preview_id, {
        "type": "setColor",
        "payload": {
            "selector": command.selector,
            "property": command.property,
            "value": command.value
        }
    })


@router.post("/sdk/setCSSVariable")
async def set_css_variable(preview_id: str, command: SetCSSVariableCommand):
    """Set CSS variable in preview"""
    return await send_sdk_command(preview_id, {
        "type": "setCSSVariable",
        "payload": {
            "name": command.name if command.name.startswith('--') else f'--{command.name}',
            "value": command.value
        }
    })


@router.post("/sdk/setTheme")
async def set_theme(preview_id: str, command: SetThemeCommand):
    """Apply theme (CSS variables) to preview"""
    return await send_sdk_command(preview_id, {
        "type": "setTheme",
        "payload": {"theme": command.theme}
    })


@router.post("/sdk/injectCSS")
async def inject_css(preview_id: str, command: InjectCSSCommand):
    """Inject CSS string into preview"""
    return await send_sdk_command(preview_id, {
        "type": "injectCSS",
        "payload": {"css": command.css}
    })


@router.post("/sdk/executeJS")
async def execute_js(preview_id: str, command: ExecuteJSCommand):
    """Execute JavaScript in preview"""
    return await send_sdk_command(preview_id, {
        "type": "executeJS",
        "payload": {"code": command.code}
    })


@router.post("/sdk/reload")
async def reload_preview(preview_id: str):
    """Reload preview"""
    return await send_sdk_command(preview_id, {
        "type": "reload",
        "payload": {}
    })


@router.post("/sdk/command")
async def custom_command(request: SDKCommandRequest):
    """Send custom SDK command"""
    return await send_sdk_command(request.preview_id, {
        "type": request.type,
        "payload": request.payload
    })


# Helper function
async def send_sdk_command(preview_id: str, command: Dict[str, Any]):
    """Send command to preview container"""
    from .main import _containers  # Import from main

    info = _containers.get(preview_id)
    if not info:
        raise HTTPException(status_code=404, detail="Preview not found")

    try:
        async with httpx.AsyncClient(timeout=10) as http:
            resp = await http.post(
                f"{info['internal_sync_url']}/sdk/command",
                json=command
            )
            resp.raise_for_status()
            return {"success": True, "command": command}
    except httpx.HTTPError as e:
        raise HTTPException(status_code=500, detail=f"SDK command failed: {e}")
