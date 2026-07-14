"""Search route: POST /api/v1/search"""

from __future__ import annotations

import time

from fastapi import APIRouter, Depends

from core.api.dependencies import get_embedding_service, get_semantic_index
from core.embedding.service import EmbeddingService
from core.index.semantic_index import SemanticIndex
from core.models import SearchQuery, SearchResponse, SearchResult

router = APIRouter(prefix="/api/v1/search", tags=["search"])

# How freshness is computed: docs older than this many seconds get score 0
_FRESHNESS_WINDOW_SECONDS = 30 * 24 * 3600  # 30 days


def _compute_freshness(timestamp: float) -> float:
    """Normalise document age to [0, 1] — 1 = just indexed, 0 = very old."""
    age = time.time() - timestamp
    if age <= 0:
        return 1.0
    ratio = 1.0 - (age / _FRESHNESS_WINDOW_SECONDS)
    return max(0.0, min(1.0, ratio))


@router.post("", response_model=SearchResponse)
async def search(
    query: SearchQuery,
    index: SemanticIndex = Depends(get_semantic_index),
    embedding: EmbeddingService = Depends(get_embedding_service),
) -> SearchResponse:
    """Semantic search over the local index.

    Scoring formula:
        score = 0.7 * cosine_similarity + 0.2 * reputation + 0.1 * freshness

    Reputation is fixed at 1.0 in this release (no cross-node aggregation yet).
    """
    t0 = time.perf_counter()

    query_vec = embedding.encode(query.query)
    raw_hits = await index.search(query_vec, top_k=query.limit * 2)

    results: list[SearchResult] = []
    for cid, similarity in raw_hits:
        entry = await index.get_entry(cid)
        if entry is None:
            continue

        freshness = _compute_freshness(entry.timestamp)
        # Reputation is placeholder 1.0; real value comes from NodeProfile once
        # cross-node reputation is implemented
        reputation = 1.0
        score = 0.7 * similarity + 0.2 * (reputation / 5.0) + 0.1 * freshness

        if score < query.min_score:
            continue

        results.append(
            SearchResult(
                cid=cid,
                url=entry.url,
                title=entry.title,
                summary=entry.summary,
                score=round(score, 4),
                similarity=round(similarity, 4),
                node_id=entry.node_id,
                freshness=round(freshness, 4),
            )
        )
        if len(results) >= query.limit:
            break

    took_ms = (time.perf_counter() - t0) * 1000
    return SearchResponse(
        query=query.query,
        results=results,
        total=len(results),
        took_ms=round(took_ms, 2),
    )
