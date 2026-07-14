"""FAISS vector index backed by a SQLite metadata store."""

from __future__ import annotations

import os
import json
from typing import Optional

import aiosqlite
import numpy as np
import structlog

from core.models import ContentRecord, IndexEntry

logger = structlog.get_logger(__name__)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS index_entries (
    cid       TEXT PRIMARY KEY,
    url       TEXT NOT NULL,
    title     TEXT,
    summary   TEXT,
    timestamp REAL,
    node_id   TEXT
);
"""

_FAISS_FILE = "index.faiss"
_MAP_FILE = "cid_map.json"


class SemanticIndex:
    """FAISS vector index + SQLite metadata store.

    Vectors are stored in a FAISS IndexFlatIP (inner product).  Because we
    normalise all vectors to unit length before insertion, inner product ==
    cosine similarity, which is what we want for semantic ranking.
    """

    def __init__(self, index_path: str, db_path: str, dim: int) -> None:
        self.dim = dim
        self.index_path = index_path
        self.db_path = db_path
        self._faiss_index = None      # faiss.IndexFlatIP
        self._cid_map: list[str] = [] # position i in FAISS → CID string

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def initialize(self) -> None:
        """Create DB tables and load (or create) the FAISS index."""
        import faiss

        os.makedirs(self.index_path, exist_ok=True)

        # Set up SQLite metadata store
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(_SCHEMA)
            await db.commit()
            logger.info("SQLite schema ready", db=self.db_path)

        faiss_file = os.path.join(self.index_path, _FAISS_FILE)
        map_file = os.path.join(self.index_path, _MAP_FILE)

        if os.path.exists(faiss_file) and os.path.exists(map_file):
            # Resume from persisted index
            self._faiss_index = faiss.read_index(faiss_file)
            with open(map_file) as f:
                self._cid_map = json.load(f)
            logger.info(
                "FAISS index loaded",
                vectors=self._faiss_index.ntotal,
                dim=self.dim,
            )
        else:
            self._faiss_index = faiss.IndexFlatIP(self.dim)
            logger.info("FAISS index created", dim=self.dim)

    # ------------------------------------------------------------------
    # Mutation
    # ------------------------------------------------------------------

    async def add(self, record: ContentRecord) -> None:
        """Add a ContentRecord to the index.

        Normalises the embedding vector before inserting into FAISS so that
        inner product == cosine similarity.
        """
        vec = np.array([record.embedding], dtype=np.float32)
        # Normalise to unit length
        norm = np.linalg.norm(vec, axis=1, keepdims=True)
        if norm[0, 0] > 0:
            vec /= norm

        self._faiss_index.add(vec)  # type: ignore[union-attr]
        self._cid_map.append(record.cid)

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO index_entries
                    (cid, url, title, summary, timestamp, node_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    record.cid,
                    record.url,
                    record.title,
                    record.summary,
                    record.timestamp,
                    record.node_id,
                ),
            )
            await db.commit()

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------

    async def search(
        self, query_vector: list[float], top_k: int = 20
    ) -> list[tuple[str, float]]:
        """Find the top_k most similar documents.

        Returns list of (cid, similarity_score) sorted by descending score.
        """
        if self._faiss_index is None or self._faiss_index.ntotal == 0:  # type: ignore[union-attr]
            return []

        vec = np.array([query_vector], dtype=np.float32)
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec /= norm

        k = min(top_k, self._faiss_index.ntotal)  # type: ignore[union-attr]
        distances, indices = self._faiss_index.search(vec, k)  # type: ignore[union-attr]

        results: list[tuple[str, float]] = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < 0 or idx >= len(self._cid_map):
                continue
            cid = self._cid_map[idx]
            # Inner product on unit vectors gives cosine similarity in [-1, 1];
            # clamp to [0, 1] for cleaner downstream scoring
            score = max(0.0, float(dist))
            results.append((cid, score))

        return results

    async def get_entry(self, cid: str) -> Optional[IndexEntry]:
        """Retrieve metadata for a single CID from SQLite."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT cid, url, title, summary, timestamp, node_id "
                "FROM index_entries WHERE cid = ?",
                (cid,),
            ) as cursor:
                row = await cursor.fetchone()
        if row is None:
            return None
        return IndexEntry(
            cid=row["cid"],
            url=row["url"],
            title=row["title"] or "",
            summary=row["summary"] or "",
            timestamp=row["timestamp"] or 0.0,
            node_id=row["node_id"] or "",
        )

    async def total_documents(self) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT COUNT(*) FROM index_entries") as cursor:
                row = await cursor.fetchone()
        return row[0] if row else 0

    async def last_indexed_timestamp(self) -> Optional[float]:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT MAX(timestamp) FROM index_entries"
            ) as cursor:
                row = await cursor.fetchone()
        return row[0] if row and row[0] is not None else None

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    async def save(self) -> None:
        """Persist the FAISS index and CID map to disk."""
        if self._faiss_index is None:
            return
        import faiss

        os.makedirs(self.index_path, exist_ok=True)
        faiss_file = os.path.join(self.index_path, _FAISS_FILE)
        map_file = os.path.join(self.index_path, _MAP_FILE)

        faiss.write_index(self._faiss_index, faiss_file)
        with open(map_file, "w") as f:
            json.dump(self._cid_map, f)

        logger.info("FAISS index saved", vectors=self._faiss_index.ntotal)
