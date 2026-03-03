#!/bin/bash
# ═══════════════════════════════════════════════════════════
# R&D: Micro-Container Live Preview Engine
# One-click setup — only uses ports 80 and 443
#
# Usage:
#   chmod +x setup.sh && ./setup.sh
# ═══════════════════════════════════════════════════════════

set -e

echo ""
echo "╔═══════════════════════════════════════════════════════╗"
echo "║  Micro-Container Live Preview Engine                  ║"
echo "║  Setting up... (ports 80 & 443 only)                  ║"
echo "╚═══════════════════════════════════════════════════════╝"
echo ""

# Create .env if it doesn't exist
if [ ! -f .env ]; then
  cp .env.example .env
  echo "[1/4] Created .env from .env.example"
  echo "      Edit DOMAIN in .env if needed (default: localhost)"
else
  echo "[1/4] .env already exists"
fi

# Create Docker network
echo "[2/4] Creating Docker network..."
docker network create preview-net 2>/dev/null || true

# Build the preview sandbox image
echo "[3/4] Building preview sandbox image..."
docker build -t preview-sandbox:latest ./preview-image

# Start everything
echo "[4/4] Starting services..."
docker compose up -d --build

echo ""
echo "╔═══════════════════════════════════════════════════════╗"
echo "║  ✅ READY!                                            ║"
echo "║                                                       ║"
echo "║  Everything runs on port 80:                          ║"
echo "║                                                       ║"
echo "║  API:      http://$(grep DOMAIN .env | cut -d= -f2 | head -1)/api/preview/   ║"
echo "║  Health:   http://$(grep DOMAIN .env | cut -d= -f2 | head -1)/health          ║"
echo "║                                                       ║"
echo "║  Quick test:                                          ║"
echo "║    ./test.sh                                          ║"
echo "║                                                       ║"
echo "║  Logs:                                                ║"
echo "║    docker compose logs -f                             ║"
echo "║                                                       ║"
echo "║  Stop:                                                ║"
echo "║    docker compose down                                ║"
echo "╚═══════════════════════════════════════════════════════╝"
echo ""
