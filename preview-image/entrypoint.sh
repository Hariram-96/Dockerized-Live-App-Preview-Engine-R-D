#!/bin/sh
cd /app/project
npx vite --host 0.0.0.0 --port 5173 &
node /app/sync-agent.js &
wait
