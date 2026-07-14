"""FastAPI application entry point.

Bootstrap order (lifespan):
  1. Generate node_id if not configured
  2. Initialize SemanticIndex (SQLite + FAISS)
  3. Connect to IPFS (non-fatal if offline)
  4. Wire all services together and attach to app.state
  5. On shutdown: save FAISS index, close connections
"""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.api.routes import index as index_router
from core.api.routes import nodes as nodes_router
from core.api.routes import search as search_router
from core.config import settings
from core.crawler.extractor import ContentExtractor
from core.crawler.node import CrawlerNode
from core.embedding.service import EmbeddingService
from core.index.semantic_index import SemanticIndex
from core.storage.ipfs import IPFSStorageAdapter

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise all services on startup; clean up on shutdown."""

    # Assign node_id: use configured value or generate a stable random one
    node_id = settings.node_id or str(uuid.uuid4())
    settings.node_id = node_id
    logger.info("semantiz node starting", node_id=node_id)

    # -- Embedding service (lazy-loads model on first encode call)
    embedding_service = EmbeddingService(
        model_name=settings.embedding_model,
        batch_size=settings.embedding_batch_size,
    )

    # -- Semantic index
    semantic_index = SemanticIndex(
        index_path=settings.index_path,
        db_path=settings.db_path,
        dim=settings.embedding_dim,
    )
    await semantic_index.initialize()

    # -- IPFS adapter
    ipfs_adapter = IPFSStorageAdapter(
        api_url=settings.ipfs_api_url,
        gateway_url=settings.ipfs_gateway_url,
    )
    alive = await ipfs_adapter.connect()
    if not alive:
        logger.warning(
            "IPFS node not reachable — content will be indexed locally only",
            url=settings.ipfs_api_url,
        )

    # -- Crawler stack
    extractor = ContentExtractor()
    crawler_node = CrawlerNode(
        settings=settings,
        extractor=extractor,
        embedding_service=embedding_service,
        ipfs_adapter=ipfs_adapter,
        semantic_index=semantic_index,
    )

    # Attach everything to app.state so dependency injectors can reach it
    app.state.settings = settings
    app.state.embedding_service = embedding_service
    app.state.semantic_index = semantic_index
    app.state.ipfs_adapter = ipfs_adapter
    app.state.extractor = extractor
    app.state.crawler_node = crawler_node

    logger.info("semantiz node ready")
    yield

    # -- Shutdown
    logger.info("semantiz node shutting down")
    await semantic_index.save()
    await extractor.close()
    await ipfs_adapter.close()
    logger.info("shutdown complete")


app = FastAPI(
    title="semantiz-core",
    version="0.1.0",
    description="Decentralized semantic search engine API",
    lifespan=lifespan,
)

# Allow all origins in development; tighten in production via env
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register route modules
app.include_router(search_router.router)
app.include_router(index_router.router)
app.include_router(nodes_router.router)


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "node_id": settings.node_id,
        "version": "0.1.0",
    }


@app.get("/")
async def root() -> dict:
    return {
        "name": "semantiz-core",
        "docs": "/docs",
    }


# Allow running directly: python -m core.api.main
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "core.api.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
