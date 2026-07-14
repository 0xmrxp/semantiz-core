#!/usr/bin/env bash
set -e

# Start IPFS daemon in background if not already running
if ! pgrep -x "ipfs" > /dev/null; then
    echo "Starting IPFS daemon..."
    ipfs daemon --init &
    IPFS_PID=$!
    # Give the daemon a moment to bind its ports
    sleep 3
else
    echo "IPFS daemon already running."
fi

# Start FastAPI backend in background
echo "Starting semantiz API on http://localhost:8000 ..."
(cd core && uv run uvicorn core.api.main:app --host 0.0.0.0 --port 8000 --reload) &
API_PID=$!

# Start Vite frontend dev server in background
echo "Starting frontend on http://localhost:3000 ..."
(cd frontend && bun run dev) &
FRONTEND_PID=$!

echo ""
echo "  API:      http://localhost:8000"
echo "  Docs:     http://localhost:8000/docs"
echo "  Frontend: http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop all services."

# Wait for any background job to exit; kill the others on Ctrl+C
trap 'kill $API_PID $FRONTEND_PID 2>/dev/null; exit 0' INT TERM
wait
