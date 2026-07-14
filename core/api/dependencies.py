"""FastAPI dependency injection — singleton service instances.

All singletons are stored on the app.state object, which is populated
by the lifespan context manager in main.py.  Dependency functions retrieve
them so route handlers stay thin and easy to test.
"""

from __future__ import annotations

from fastapi import Request

from core.config import Settings
from core.crawler.extractor import ContentExtractor
from core.crawler.node import CrawlerNode
from core.embedding.service import EmbeddingService
from core.index.semantic_index import SemanticIndex
from core.storage.ipfs import IPFSStorageAdapter


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_embedding_service(request: Request) -> EmbeddingService:
    return request.app.state.embedding_service


def get_semantic_index(request: Request) -> SemanticIndex:
    return request.app.state.semantic_index


def get_ipfs_adapter(request: Request) -> IPFSStorageAdapter:
    return request.app.state.ipfs_adapter


def get_crawler_node(request: Request) -> CrawlerNode:
    return request.app.state.crawler_node


def get_extractor(request: Request) -> ContentExtractor:
    return request.app.state.extractor
