#!/usr/bin/env bash
set -e

echo "Setting up semantiz-core development environment..."

# Check dependencies
command -v uv >/dev/null 2>&1 || {
    echo "uv not found. Install: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
}
command -v bun >/dev/null 2>&1 || {
    echo "bun not found. Install: curl -fsSL https://bun.sh/install | bash"
    exit 1
}
command -v ipfs >/dev/null 2>&1 || \
    echo "Warning: ipfs not found. Install kubo: https://dist.ipfs.tech"

# Python deps
echo "Installing Python dependencies..."
cd core && uv sync && cd ..

# Frontend deps
echo "Installing frontend dependencies..."
cd frontend && bun install && cd ..

# Browser extension deps
echo "Installing browser extension dependencies..."
cd browser-extension && bun install && cd ..

# Create .env from example if not present
[ -f .env ] || cp .env.example .env

echo ""
echo "Setup complete. Run 'make dev' to start all services."
