#!/bin/bash

# Test Auto-Install Feature
# Tests that missing packages are automatically detected and installed

set -e

API_BASE="http://localhost/api/preview"

echo "🧪 Testing Auto-Install Feature"
echo "================================"
echo ""

# Step 1: Create preview
echo "1️⃣  Creating preview container..."
RESPONSE=$(curl -s -X POST "$API_BASE/create" -H "Content-Type: application/json" -d '{}')
PREVIEW_ID=$(echo $RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])")
PREVIEW_URL=$(echo $RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['preview_url'])")

echo "   ✅ Preview ID: $PREVIEW_ID"
echo "   🔗 URL: $PREVIEW_URL"
echo ""

# Wait for container to be ready
sleep 3

# Step 2: Push code with a package that's NOT pre-installed
echo "2️⃣  Pushing code with missing package (axios)..."
PUSH_RESPONSE=$(curl -s -X POST "$API_BASE/push" \
  -H "Content-Type: application/json" \
  -d "{
    \"id\": \"$PREVIEW_ID\",
    \"files\": [
      {
        \"path\": \"src/api.ts\",
        \"content\": \"import axios from 'axios';\\n\\nexport async function fetchData() {\\n  const response = await axios.get('https://api.example.com/data');\\n  return response.data;\\n}\"
      },
      {
        \"path\": \"src/App.tsx\",
        \"content\": \"import { useState } from 'react';\\nimport { Rocket } from 'lucide-react';\\nimport { fetchData } from './api';\\n\\nexport default function App() {\\n  const [data, setData] = useState(null);\\n  return <div className='p-4'><Rocket /> <button onClick={async () => setData(await fetchData())}>Fetch</button></div>;\\n}\"
      }
    ]
  }")

echo "   📦 Push response:"
echo "$PUSH_RESPONSE" | python3 -m json.tool
echo ""

# Check if auto-install worked
INSTALLED=$(echo $PUSH_RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin).get('autoInstall', {}).get('installed', []))")
DETECTED=$(echo $PUSH_RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin).get('autoInstall', {}).get('detected', []))")

if [[ "$INSTALLED" == *"axios"* ]]; then
  echo "   ✅ Auto-install SUCCESS: axios was automatically installed!"
else
  echo "   ❌ Auto-install FAILED: axios was not installed"
  echo "   Detected: $DETECTED"
  echo "   Installed: $INSTALLED"
fi
echo ""

# Step 3: Verify package is actually installed in container
echo "3️⃣  Verifying axios is installed in container..."
docker exec "preview-$PREVIEW_ID" sh -c "ls /app/project/node_modules | grep -q axios && echo '✅ axios found' || echo '❌ axios not found'"
echo ""

# Step 4: Check preview is accessible
echo "4️⃣  Checking preview URL..."
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "$PREVIEW_URL")
if [ "$HTTP_CODE" = "200" ]; then
  echo "   ✅ Preview accessible (HTTP $HTTP_CODE)"
else
  echo "   ⚠️  Preview returned HTTP $HTTP_CODE"
fi
echo ""

# Step 5: Check container logs for auto-install messages
echo "5️⃣  Container logs (auto-install activity):"
docker logs "preview-$PREVIEW_ID" 2>&1 | grep -E "(auto-install|Auto-install)" || echo "   (no auto-install logs found)"
echo ""

# Summary
echo "================================"
echo "✅ Test Complete!"
echo "================================"
echo ""
echo "Preview URL: $PREVIEW_URL"
echo "Preview ID: $PREVIEW_ID"
echo ""
echo "To clean up:"
echo "  curl -X POST $API_BASE/delete -H 'Content-Type: application/json' -d '{\"id\": \"$PREVIEW_ID\"}'"
