# semantiz-core

Production implementation of the semantiz Web4 decentralized semantic search engine. See [semantiz](https://github.com/0xmrxp/semantiz) for architecture blueprint and research.

## Quick Start

```bash
# Install dependencies
uv sync
ipfs daemon &         # start IPFS node
uv run python -m core.api.main
```

## Tech Stack

| Layer | Technology |
|---|---|
| API | FastAPI + uvicorn |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| Vector Index | FAISS (IVF flat, inner product) |
| Storage | IPFS (content-addressed) |
| Metadata DB | SQLite + aiosqlite |
| Cache | Redis |
| Smart Contracts | Solidity 0.8.24 + Foundry |
| Frontend | React 18 + Vite + Tailwind CSS |
| Browser Extension | Manifest V3 (Chrome/Brave) |

## Contributing

Open an issue or PR on GitHub. All code must pass `make lint` and `make test` before merging.
