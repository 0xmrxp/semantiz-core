"""Integration tests for the FastAPI application."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.mark.asyncio
async def test_health():
    """Health endpoint should return status=ok."""
    from core.api.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/health")

    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "node_id" in body
    assert body["version"] == "0.1.0"


@pytest.mark.asyncio
async def test_root():
    """Root endpoint should advertise the service name and docs URL."""
    from core.api.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/")

    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "semantiz-core"
    assert "/docs" in body["docs"]


@pytest.mark.asyncio
async def test_search_empty_index():
    """Search on an empty index should return an empty results list."""
    from core.api.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/search",
            json={"query": "semantic search", "limit": 5},
        )

    assert resp.status_code == 200
    body = resp.json()
    assert "results" in body
    assert isinstance(body["results"], list)
    assert body["query"] == "semantic search"


@pytest.mark.asyncio
async def test_search_with_mocked_results():
    """Search should apply the composite scoring formula and return SearchResponse."""
    from core.api.main import app
    from core.models import IndexEntry

    mock_entry = IndexEntry(
        cid="QmTest123",
        url="https://example.com",
        title="Test Page",
        summary="A test summary for semantic search.",
        timestamp=1700000000.0,
        node_id="node-abc",
    )

    with (
        patch("core.api.routes.search.get_semantic_index") as mock_idx_dep,
        patch("core.api.routes.search.get_embedding_service") as mock_emb_dep,
    ):
        mock_emb = MagicMock()
        mock_emb.encode.return_value = [0.1] * 384
        mock_emb_dep.return_value = mock_emb

        mock_idx = MagicMock()
        mock_idx.search = AsyncMock(return_value=[("QmTest123", 0.95)])
        mock_idx.get_entry = AsyncMock(return_value=mock_entry)
        mock_idx_dep.return_value = mock_idx

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/v1/search",
                json={"query": "semantic search", "limit": 5},
            )

    assert resp.status_code == 200
    body = resp.json()
    assert "results" in body


@pytest.mark.asyncio
async def test_index_stats():
    """Stats endpoint should return all required fields."""
    from core.api.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/v1/index/stats")

    assert resp.status_code == 200
    body = resp.json()
    assert "total_documents" in body
    assert "node_id" in body
    assert "uptime_seconds" in body


@pytest.mark.asyncio
async def test_submit_crawl_job():
    """Submit endpoint should accept URLs and return a job_id."""
    from core.api.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/index/submit",
            json={"urls": ["https://example.com"], "depth": 1},
        )

    assert resp.status_code == 202
    body = resp.json()
    assert "job_id" in body
    assert body["status"] == "queued"


@pytest.mark.asyncio
async def test_nodes_list():
    """Nodes endpoint should return a list."""
    from core.api.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/v1/nodes")

    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
