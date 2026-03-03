#!/bin/bash
# ═══════════════════════════════════════════════════════════
# Test the Preview Engine — all requests go through port 80
# ═══════════════════════════════════════════════════════════

set -e

# Load domain from .env
if [ -f .env ]; then
  export $(grep -v '^#' .env | xargs)
fi
DOMAIN="${DOMAIN:-localhost}"
API="http://${DOMAIN}"

echo ""
echo "══════════════════════════════════════════"
echo "  Testing Preview Engine"
echo "  API: ${API}"
echo "══════════════════════════════════════════"

# Health check
echo ""
echo "── Health Check ──"
curl -s "${API}/health" | python3 -m json.tool 2>/dev/null || curl -s "${API}/health"

# Create a preview
echo ""
echo "── Creating preview container ──"
RESULT=$(curl -s -X POST "${API}/api/preview/create" \
  -H "Content-Type: application/json" \
  -d '{"project_id": "demo"}')

echo "$RESULT" | python3 -m json.tool 2>/dev/null || echo "$RESULT"

PREVIEW_URL=$(echo "$RESULT" | grep -o '"preview_url":"[^"]*"' | cut -d'"' -f4)

# Push code
echo ""
echo "── Pushing sample React app ──"
curl -s -X POST "${API}/api/preview/push" \
  -H "Content-Type: application/json" \
  -d '{
    "id": "demo",
    "files": [{
      "path": "src/App.tsx",
      "content": "import { useState } from '\''react'\''\n\nexport default function App() {\n  const [count, setCount] = useState(0)\n\n  return (\n    <div style={{\n      display: '\''flex'\'', flexDirection: '\''column'\'',\n      alignItems: '\''center'\'', justifyContent: '\''center'\'',\n      minHeight: '\''100vh'\'', fontFamily: '\''system-ui'\'',\n      background: '\''linear-gradient(135deg, #667eea 0%, #764ba2 100%)'\'',\n      color: '\''white'\''\n    }}>\n      <h1 style={{ fontSize: '\''3rem'\'' }}>🚀 It Works!</h1>\n      <p style={{ opacity: 0.9 }}>Micro-Container Live Preview Engine</p>\n      <button\n        onClick={() => setCount(c => c + 1)}\n        style={{\n          marginTop: '\''1.5rem'\'', padding: '\''12px 32px'\'',\n          fontSize: '\''1.1rem'\'', borderRadius: '\''8px'\'',\n          border: '\''none'\'', background: '\''white'\'',\n          color: '\''#764ba2'\'', fontWeight: '\''bold'\'',\n          cursor: '\''pointer'\''\n        }}\n      >\n        Clicked {count} times\n      </button>\n    </div>\n  )\n}"
    }]
  }' | python3 -m json.tool 2>/dev/null

# List containers
echo ""
echo "── Active containers ──"
curl -s "${API}/api/preview/list" | python3 -m json.tool 2>/dev/null

echo ""
echo "══════════════════════════════════════════"
echo "  ✅ SUCCESS!"
echo ""
echo "  Preview URL: ${PREVIEW_URL}"
echo ""
echo "  Open in browser → ${PREVIEW_URL}"
echo ""
echo "  Clean up:"
echo "    curl -X POST ${API}/api/preview/delete \\"
echo "      -H 'Content-Type: application/json' \\"
echo "      -d '{\"id\":\"demo\"}'"
echo "══════════════════════════════════════════"
echo ""
