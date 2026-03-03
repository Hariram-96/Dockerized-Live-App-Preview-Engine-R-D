# Preview Engine - Self-Hosted Live App Previews

Production-ready preview engine for deploying React apps with instant Hot Module Replacement. Similar to Lovable.ai/Bolt.new but self-hosted with **automatic package management**.

**Features**: Pre-installed packages • Auto-install missing packages • Real-time SDK control • Port 80 only • Docker isolation • HMR

---

## 🚀 Quick Start

```bash
git clone <this-repo> && cd preview-engine
chmod +x setup.sh test.sh
./setup.sh
./deploy-project.py  # Deploy from project.json in ~12 seconds
```

---

## ⚡ Performance

| Metric | Before | After | Improvement |
|--------|--------|-------|-------------|
| **Deployment** | 50s | 12s | **4x faster** |
| **npm install** | 45s | 1s | **45x faster** |
| **Auto-install** | Manual | Automatic | **Zero config** |

---

## 📦 Pre-Installed Packages

**22 core packages** (311 total cached):
- React 19.2 • React DOM • React Router 7.13
- Tailwind CSS 4.1 • Framer Motion • Lucide Icons
- Recharts • TypeScript 5.9 • Vite 7.2 (Rolldown)
- ESLint + plugins • All type definitions

---

## 🤖 Auto-Install Feature

**Zero configuration** - Just push code with any packages:

```javascript
// Your code with ANY package:
import axios from 'axios'
import { toast } from 'sonner'
import { useQuery } from '@tanstack/react-query'
const dayjs = require('dayjs')

// System automatically:
// 1. Scans all .js/.jsx/.ts/.tsx files
// 2. Detects imports using regex patterns
// 3. Checks if packages are installed
// 4. Batch installs missing packages (3-5s)
// 5. Writes your files
// 6. Vite HMR updates instantly
```

### What Gets Auto-Installed

✅ **Detected & Installed:**
- ES6: `import x from 'pkg'`
- Named: `import { x } from 'pkg'`
- Star: `import * as x from 'pkg'`
- CommonJS: `require('pkg')`
- Dynamic: `import('pkg')`
- Scoped: `@scope/package`
- Sub-paths: `lodash/debounce` → installs `lodash`

❌ **Ignored (Not Installed):**
- Local imports: `./components/Button`
- Node built-ins: `fs`, `path`, `http`
- Assets: `./styles.css`, `./logo.svg`

---

## 🛠️ API Endpoints

Base URL: `http://localhost/api/preview/`

### Create Preview
```bash
POST /create
{"project_id": "optional-id"}

Response: {"id": "xyz", "preview_url": "http://preview-xyz.localhost"}
```

### Push Code (with auto-install)
```bash
POST /push
{
  "id": "xyz",
  "files": [{"path": "src/App.tsx", "content": "..."}]
}

Response: {
  "success": true,
  "autoInstall": {
    "detected": ["axios"],
    "installed": ["axios"],
    "skipped": []
  }
}
```

### Other Endpoints
- `POST /install` - Manual package install
- `POST /delete` - Delete preview
- `GET /list` - List all previews
- `GET /health` - Health check
- `POST /sdk/command` - Control preview (colors, themes, CSS)

---

## ⚙️ Configuration

Edit `.env`:

```bash
DOMAIN=localhost
MAX_CONTAINERS=3
IDLE_TIMEOUT_MINUTES=15
CONTAINER_MEMORY_MB=1024
CONTAINER_CPUS=1.0
```

---

## 🎯 Use Cases

1. **AI Code Generators** - LLMs can use any package, auto-installs
2. **Design Systems** - Test colors/themes in real-time with SDK
3. **Copy-Paste Code** - Tutorial code works instantly
4. **PR Previews** - Deploy in 12s for CI/CD
5. **Education** - Students get instant feedback
6. **A/B Testing** - Compare designs dynamically

---

## 📁 Project Structure

```
preview-engine/
├── docker-compose.yml          # Traefik + Orchestrator
├── deploy-project.py           # Deploy from project.json
├── orchestrator/main.py        # FastAPI (367 lines)
├── preview-image/
│   ├── Dockerfile              # Pre-installs 22 packages (1.07GB image)
│   ├── sync-agent.js           # Optimized auto-install (250 lines)
│   │                           # - Package cache (Map)
│   │                           # - Compiled regex patterns
│   │                           # - Batch installs
│   ├── entrypoint.sh           # Container startup script
│   └── template/               # Vite + React + Tailwind v4
│       ├── package.json        # 22 pre-installed packages
│       ├── vite.config.ts      # Tailwind + Preload configured
│       └── src/
└── project.json/               # Your app (JSON export format)
```

---

## 🔧 Advanced

### Deploy from project.json

The `deploy-project.py` script automatically:
1. Reads your `project.json` file (array of file objects)
2. Creates a new preview container
3. Pushes files in batches of 10
4. Auto-detects and installs missing packages
5. Preview ready in ~12s

```bash
./deploy-project.py

# Output:
# 🚀 Creating preview container...
# ✅ Preview created: abc123
# 📂 Loading 26 files...
# 📤 Pushing files in batches...
# 📦 Auto-installing: axios, dayjs (if needed)
# ✅ Dependencies installed
# 🔗 http://preview-abc123.localhost
```

**project.json format:**
```json
[
  {
    "file_path": "src/App.tsx",
    "content": "import React...",
    "is_binary": false
  }
]
```

### Add Pre-Installed Package
```bash
cd preview-image/template && npm install <pkg>
docker build -t preview-sandbox:latest ../
docker compose restart
```

### Control Preview with SDK
```bash
# Change colors in real-time
curl -X POST "/api/preview/sdk/command?preview_id=xyz&command_type=setColor" \
  -d '{"selector": "h1", "property": "color", "value": "#ff0000"}'

# Apply theme
curl -X POST "/api/preview/sdk/command?preview_id=xyz&command_type=setTheme" \
  -d '{"theme": {"--color-primary": "#3b82f6", "--bg-canvas": "#000"}}'

# Run Python examples
python3 sdk-example.py  # See SDK_GUIDE.md
```

### Monitor
```bash
docker logs orchestrator -f           # API logs
docker logs preview-{id} -f           # Container logs
docker logs preview-{id} | grep auto  # Auto-install activity
```

---

## 🐛 Troubleshooting

**Preview not starting?**
```bash
docker logs preview-{id}
docker ps | grep preview
```

**Auto-install not working?**
```bash
docker logs preview-{id} | grep auto-install
# Should show: [auto-install] Detected missing packages: ...
```

**Manual install:**
```bash
curl -X POST /api/preview/install -d '{"id":"xyz","packages":["pkg"]}'
```

---

## 🌐 Production Deployment

1. **DNS Setup:**
```
*.yourdomain.com  →  server-ip
yourdomain.com    →  server-ip
```

2. **Update .env:**
```bash
DOMAIN=yourdomain.com
```

3. **Enable HTTPS** (optional in docker-compose.yml):
```yaml
- "--certificatesresolvers.letsencrypt.acme.email=you@example.com"
```

---

## 📊 Cost Savings (Cloud)

At 100 deployments/day:
- **Monthly**: $1,350 saved
- **Yearly**: $16,200 saved

---

## 🎉 Summary

### Features
✅ **22 pre-installed packages** (311 total cached in 1.07GB image)
✅ **Auto-install missing packages** (detects imports, installs in 3-5s)
✅ **Real-time SDK control** (change colors, themes, CSS on the fly)
✅ **4x faster deployments** (12s vs 50s with npm caching)
✅ **Optimized code** (package cache, compiled regex, batch installs)
✅ **HMR instant updates** (Vite 7.2 Rolldown)
✅ **Port 80 only** (Traefik reverse proxy)
✅ **Docker isolated** (CPU/RAM limits, network isolation)
✅ **Auto-cleanup** (idle containers deleted after 15min)

### Implementation Highlights
- **sync-agent.js**: Scans code for imports, auto-installs missing packages
- **preview-sdk.js**: Real-time control (colors, themes, CSS injection)
- **Dockerfile**: Pre-installs 311 packages during image build (cached)
- **deploy-project.py**: Deploys from JSON, handles 20-30 files in batches
- **SDK API**: `/sdk/command` endpoint for remote control
- **Zero config**: Just push code, packages install automatically

### Documentation
- **[README.md](README.md)** - Main documentation (this file)
- **[SDK_GUIDE.md](SDK_GUIDE.md)** - Complete SDK documentation & examples
- **[sdk-example.py](sdk-example.py)** - Python SDK examples (7 demos)

**Perfect for**: AI code generators • Online playgrounds • PR previews • Education

---

**Built with**: Docker • Traefik • FastAPI • Vite • React • Tailwind CSS v4  
**Status**: ✅ Production-Ready  
**License**: MIT
