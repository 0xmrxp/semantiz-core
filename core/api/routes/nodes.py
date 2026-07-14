"""Node registry routes."""

from __future__ import annotations

import time

import aiosqlite
from fastapi import APIRouter, Depends, HTTPException

from core.api.dependencies import get_settings
from core.config import Settings
from core.models import NodeProfile

router = APIRouter(prefix="/api/v1/nodes", tags=["nodes"])

_NODE_SCHEMA = """
CREATE TABLE IF NOT EXISTS node_profiles (
    node_id           TEXT PRIMARY KEY,
    reputation_score  REAL DEFAULT 1.0,
    uptime_ratio      REAL DEFAULT 1.0,
    contribution_count INTEGER DEFAULT 0,
    last_seen         REAL
);
"""


async def _ensure_node_table(db_path: str) -> None:
    async with aiosqlite.connect(db_path) as db:
        await db.execute(_NODE_SCHEMA)
        await db.commit()


@router.get("", response_model=list[NodeProfile])
async def list_nodes(
    settings: Settings = Depends(get_settings),
) -> list[NodeProfile]:
    """Return all known nodes from the local database."""
    await _ensure_node_table(settings.db_path)
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT node_id, reputation_score, uptime_ratio, "
            "contribution_count, last_seen FROM node_profiles"
        ) as cursor:
            rows = await cursor.fetchall()

    return [
        NodeProfile(
            node_id=row["node_id"],
            reputation_score=row["reputation_score"],
            uptime_ratio=row["uptime_ratio"],
            contribution_count=row["contribution_count"],
            last_seen=row["last_seen"] or 0.0,
        )
        for row in rows
    ]


@router.get("/{node_id}", response_model=NodeProfile)
async def get_node(
    node_id: str,
    settings: Settings = Depends(get_settings),
) -> NodeProfile:
    """Return the profile for a specific node, or 404 if not found."""
    await _ensure_node_table(settings.db_path)
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT node_id, reputation_score, uptime_ratio, "
            "contribution_count, last_seen FROM node_profiles WHERE node_id = ?",
            (node_id,),
        ) as cursor:
            row = await cursor.fetchone()

    if row is None:
        # Return the local node's own profile if the requested ID matches
        if node_id == settings.node_id:
            return NodeProfile(
                node_id=node_id,
                reputation_score=1.0,
                uptime_ratio=1.0,
                contribution_count=0,
                last_seen=time.time(),
            )
        raise HTTPException(status_code=404, detail="node not found")

    return NodeProfile(
        node_id=row["node_id"],
        reputation_score=row["reputation_score"],
        uptime_ratio=row["uptime_ratio"],
        contribution_count=row["contribution_count"],
        last_seen=row["last_seen"] or 0.0,
    )


@router.post("/heartbeat", status_code=200)
async def node_heartbeat(
    profile: NodeProfile,
    settings: Settings = Depends(get_settings),
) -> dict:
    """Upsert a node's heartbeat into the local known-nodes table."""
    await _ensure_node_table(settings.db_path)
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            """
            INSERT INTO node_profiles
                (node_id, reputation_score, uptime_ratio, contribution_count, last_seen)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(node_id) DO UPDATE SET
                reputation_score   = excluded.reputation_score,
                uptime_ratio       = excluded.uptime_ratio,
                contribution_count = excluded.contribution_count,
                last_seen          = excluded.last_seen
            """,
            (
                profile.node_id,
                profile.reputation_score,
                profile.uptime_ratio,
                profile.contribution_count,
                profile.last_seen,
            ),
        )
        await db.commit()
    return {"ok": True}
