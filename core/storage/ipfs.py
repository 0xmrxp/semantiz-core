"""Content-addressed storage via the IPFS HTTP API."""

from __future__ import annotations

import json
from typing import Optional

import aiohttp
import structlog

logger = structlog.get_logger(__name__)


class IPFSStorageAdapter:
    """Thin async wrapper around the IPFS HTTP API (Kubo).

    Uses the RPC endpoint (default :5001) for write operations and the
    gateway (default :8080) for availability checks.
    """

    def __init__(self, api_url: str, gateway_url: str = "http://127.0.0.1:8080") -> None:
        # Strip trailing slash for consistent URL building
        self.api_url = api_url.rstrip("/")
        self._gateway_url = gateway_url.rstrip("/")
        self._session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30)
            )
        return self._session

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    # ------------------------------------------------------------------
    # Connection check
    # ------------------------------------------------------------------

    async def connect(self) -> bool:
        """Ping the IPFS node. Returns True if alive."""
        try:
            session = await self._get_session()
            async with session.post(f"{self.api_url}/api/v0/id") as resp:
                return resp.status == 200
        except Exception as exc:
            logger.warning("IPFS not reachable", error=str(exc))
            return False

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    async def add_json(self, data: dict) -> str:
        """Serialise dict to JSON, add to IPFS, and return the CID string."""
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")

        session = await self._get_session()
        form = aiohttp.FormData()
        form.add_field(
            "file",
            payload,
            filename="data.json",
            content_type="application/json",
        )
        async with session.post(
            f"{self.api_url}/api/v0/add",
            data=form,
            params={"pin": "true"},
        ) as resp:
            resp.raise_for_status()
            result = await resp.json(content_type=None)
            cid: str = result["Hash"]
            logger.debug("IPFS add", cid=cid, size=result.get("Size"))
            return cid

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    async def get_json(self, cid: str) -> Optional[dict]:
        """Fetch a CID from IPFS and deserialise JSON. Returns None on error."""
        try:
            session = await self._get_session()
            async with session.post(
                f"{self.api_url}/api/v0/cat",
                params={"arg": cid},
            ) as resp:
                if resp.status != 200:
                    return None
                raw = await resp.read()
                return json.loads(raw)
        except Exception as exc:
            logger.warning("IPFS get failed", cid=cid, error=str(exc))
            return None

    # ------------------------------------------------------------------
    # Pin
    # ------------------------------------------------------------------

    async def pin(self, cid: str) -> bool:
        """Pin a CID to the local node. Returns True on success."""
        try:
            session = await self._get_session()
            async with session.post(
                f"{self.api_url}/api/v0/pin/add",
                params={"arg": cid},
            ) as resp:
                return resp.status == 200
        except Exception as exc:
            logger.warning("IPFS pin failed", cid=cid, error=str(exc))
            return False

    # ------------------------------------------------------------------
    # Availability check
    # ------------------------------------------------------------------

    async def is_available(self, cid: str) -> bool:
        """Check whether a CID is retrievable via the local gateway."""
        try:
            session = await self._get_session()
            url = f"{self._gateway_url}/ipfs/{cid}"
            async with session.head(url, allow_redirects=True) as resp:
                return resp.status < 400
        except Exception:
            return False

    def gateway_url(self, cid: str) -> str:
        """Return the public gateway URL for a given CID."""
        return f"{self._gateway_url}/ipfs/{cid}"
