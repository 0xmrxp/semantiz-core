from pydantic import BaseModel, Field
from typing import Optional
import time


class ContentRecord(BaseModel):
    cid: str                          # IPFS content identifier
    url: str
    title: str
    summary: str                      # first 300 chars of cleaned text
    embedding: list[float]            # dense vector
    timestamp: float = Field(default_factory=time.time)
    node_id: str = ""                 # indexing node


class IndexEntry(BaseModel):
    cid: str
    url: str
    title: str
    summary: str
    timestamp: float
    node_id: str


class NodeProfile(BaseModel):
    node_id: str
    reputation_score: float = 1.0    # 0.0–5.0
    uptime_ratio: float = 1.0
    contribution_count: int = 0
    last_seen: float = Field(default_factory=time.time)


class SearchQuery(BaseModel):
    query: str
    limit: int = Field(default=10, ge=1, le=50)
    min_score: float = Field(default=0.0, ge=0.0, le=1.0)


class SearchResult(BaseModel):
    cid: str
    url: str
    title: str
    summary: str
    score: float                      # composite ranking score
    similarity: float                 # raw cosine similarity
    node_id: str
    freshness: float                  # normalised 0–1


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
    total: int
    took_ms: float


class CrawlRequest(BaseModel):
    urls: list[str]
    depth: int = Field(default=1, ge=1, le=3)


class IndexStats(BaseModel):
    total_documents: int
    index_size_bytes: int
    node_id: str
    uptime_seconds: float
    last_indexed: Optional[float]
