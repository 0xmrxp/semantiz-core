"""Index management routes: stats + submit crawl jobs."""

from __future__ import annotations

import asyncio
import os
import time
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from core.api.dependencies import get_crawler_node, get_semantic_index, get_settings
from core.config import Settings
from core.crawler.node import CrawlerNode
from core.index.semantic_index import SemanticIndex
from core.models import CrawlRequest, IndexStats

router = APIRouter(prefix="/api/v1/index", tags=["index"])

# Track the start time so we can compute uptime
_START_TIME = time.time()

# In-memory job status store (sufficient for a single-node deployment)
_jobs: dict[str, dict] = {}


@router.get("/stats", response_model=IndexStats)
async def get_stats(
    index: SemanticIndex = Depends(get_semantic_index),
    settings: Settings = Depends(get_settings),
) -> IndexStats:
    """Return runtime statistics for the local index node."""
    total_docs = await index.total_documents()
    last_indexed = await index.last_indexed_timestamp()

    # Estimate FAISS index size on disk
    faiss_file = os.path.join(settings.index_path, "index.faiss")
    index_size = os.path.getsize(faiss_file) if os.path.exists(faiss_file) else 0

    return IndexStats(
        total_documents=total_docs,
        index_size_bytes=index_size,
        node_id=settings.node_id,
        uptime_seconds=round(time.time() - _START_TIME, 1),
        last_indexed=last_indexed,
    )


@router.post("/submit", status_code=202)
async def submit_index(
    request: CrawlRequest,
    background_tasks: BackgroundTasks,
    crawler: CrawlerNode = Depends(get_crawler_node),
) -> dict:
    """Enqueue a background crawl job for the submitted URLs.

    Returns a job_id that callers can use to track progress (future work).
    """
    if not request.urls:
        raise HTTPException(status_code=422, detail="urls list must not be empty")

    job_id = str(uuid.uuid4())
    _jobs[job_id] = {"status": "queued", "urls": request.urls, "indexed": 0}

    async def _run_crawl() -> None:
        _jobs[job_id]["status"] = "running"
        try:
            records = await crawler.crawl_batch(request.urls, depth=request.depth)
            _jobs[job_id]["indexed"] = len(records)
            _jobs[job_id]["status"] = "done"
        except Exception as exc:
            _jobs[job_id]["status"] = "error"
            _jobs[job_id]["error"] = str(exc)

    background_tasks.add_task(_run_crawl)
    return {"job_id": job_id, "status": "queued", "urls": request.urls}


@router.get("/jobs/{job_id}")
async def get_job_status(job_id: str) -> dict:
    """Return the status of a previously submitted crawl job."""
    job = _jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    return {"job_id": job_id, **job}
