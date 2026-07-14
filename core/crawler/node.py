"""Crawler node: orchestrates fetch → extract → embed → store → index pipeline."""

from __future__ import annotations

import asyncio
from collections import deque
from urllib.parse import urljoin, urlparse

import structlog
from bs4 import BeautifulSoup

from core.config import Settings
from core.crawler.extractor import ContentExtractor
from core.models import ContentRecord

logger = structlog.get_logger(__name__)


class CrawlerNode:
    """Coordinates the full ingestion pipeline for one or many URLs."""

    def __init__(
        self,
        settings: Settings,
        extractor: ContentExtractor,
        embedding_service,       # EmbeddingService — typed loosely to avoid circular imports
        ipfs_adapter,            # IPFSStorageAdapter
        semantic_index,          # SemanticIndex
    ) -> None:
        self.settings = settings
        self.extractor = extractor
        self.embedding_service = embedding_service
        self.ipfs_adapter = ipfs_adapter
        self.semantic_index = semantic_index

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def crawl_url(self, url: str) -> ContentRecord | None:
        """Fetch, extract, embed, store, and index a single URL.

        Returns the ContentRecord on success, or None if the page was
        unreachable / disallowed / already indexed.
        """
        try:
            html, final_url = await self.extractor.fetch(url)
        except PermissionError:
            logger.info("robots.txt blocked", url=url)
            return None
        except Exception as exc:
            logger.warning("fetch failed", url=url, error=str(exc))
            return None

        try:
            content = self.extractor.extract(html, final_url)
        except Exception as exc:
            logger.warning("extraction failed", url=final_url, error=str(exc))
            return None

        # Skip pages with almost no text
        if content["word_count"] < 20:
            logger.debug("skipping low-content page", url=final_url, words=content["word_count"])
            return None

        # Build the text we embed: title + summary gives a compact but representative signal
        embed_text = f"{content['title']} {content['summary']}"
        embedding = self.embedding_service.encode(embed_text)

        # Store full content on IPFS (title + full text)
        ipfs_payload = {
            "url": final_url,
            "title": content["title"],
            "text": content["text"],
            "description": content["description"],
        }
        try:
            cid = await self.ipfs_adapter.add_json(ipfs_payload)
        except Exception as exc:
            logger.warning("IPFS store failed", url=final_url, error=str(exc))
            # Use a deterministic fallback CID so we can still index locally
            import hashlib
            cid = "local-" + hashlib.sha256(final_url.encode()).hexdigest()[:32]

        record = ContentRecord(
            cid=cid,
            url=final_url,
            title=content["title"],
            summary=content["summary"],
            embedding=embedding,
            node_id=self.settings.node_id,
        )

        try:
            await self.semantic_index.add(record)
        except Exception as exc:
            logger.error("index add failed", cid=cid, error=str(exc))
            return None

        logger.info("indexed", cid=cid, url=final_url, title=content["title"])
        return record

    async def crawl_batch(self, urls: list[str], depth: int = 1) -> list[ContentRecord]:
        """BFS crawl starting from seed urls up to given depth.

        Respects settings.crawler_max_pages total page limit.
        Returns all successfully indexed ContentRecords.
        """
        visited: set[str] = set()
        results: list[ContentRecord] = []
        # Queue entries: (url, current_depth)
        queue: deque[tuple[str, int]] = deque((url, 0) for url in urls)

        while queue and len(visited) < self.settings.crawler_max_pages:
            url, current_depth = queue.popleft()
            if url in visited:
                continue
            visited.add(url)

            record = await self.crawl_url(url)
            if record:
                results.append(record)

            # Discover links and enqueue for next depth level
            if current_depth < depth:
                try:
                    html, final_url = await self.extractor.fetch(url)
                    links = self._extract_links(html, final_url)
                    for link in links:
                        if link not in visited:
                            queue.append((link, current_depth + 1))
                except Exception:
                    pass  # link discovery is best-effort

        return results

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _extract_links(self, html: str, base_url: str) -> list[str]:
        """Extract absolute, same-domain <a href> links from HTML."""
        soup = BeautifulSoup(html, "lxml")
        base_netloc = urlparse(base_url).netloc
        links: list[str] = []

        for tag in soup.find_all("a", href=True):
            href = tag["href"]
            # Resolve relative URLs
            absolute = urljoin(base_url, href)
            parsed = urlparse(absolute)

            # Only follow http/https links on the same domain
            if parsed.scheme not in ("http", "https"):
                continue
            if parsed.netloc != base_netloc:
                continue
            # Drop fragment-only links and query-string variants of seen pages
            clean = parsed._replace(fragment="").geturl()
            links.append(clean)

        return list(dict.fromkeys(links))  # deduplicate while preserving order
