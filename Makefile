.PHONY: install dev test lint build-contracts test-contracts clean

# Install all dependencies (Python + frontend + extension)
install:
	cd core && uv sync
	cd frontend && bun install
	cd browser-extension && bun install

# Start all dev servers (API + frontend + IPFS)
dev:
	bash scripts/start-dev.sh

# Run Python tests
test:
	cd core && uv run pytest -v

# Run linter
lint:
	cd core && uv run ruff check .
	cd frontend && bun run lint

# Compile Solidity contracts
build-contracts:
	cd contracts && forge build

# Run Solidity tests
test-contracts:
	cd contracts && forge test -vvv

# Remove build artifacts and caches
clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	rm -rf core/.venv frontend/dist browser-extension/dist
	rm -rf contracts/out contracts/cache
	rm -rf frontend/node_modules browser-extension/node_modules
