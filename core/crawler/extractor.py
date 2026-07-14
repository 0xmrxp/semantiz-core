"""HTML content extractor with robots.txt support."""

import re
import unicodedata
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import aiohttp
import structlog
from bs4 import BeautifulSoup

from core.config import settings

logger = structlog.get_logger(__name__)

# Tags whose content we strip entirely before extracting body text
_NOISE_TAGS = {"script", "style", "nav", "footer", "header", "aside", "noscript", "iframe"}


class ContentExtractor:
    """Fetches and parses web pages, respecting robots.txt."""

    def __init__(self) -> None:
        # robots.txt cache: base_url → RobotFileParser (or None if fetch failed)
        self._robots_cache: dict[str, RobotFileParser | None] = {}
        self._session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                headers={"User-Agent": settings.crawler_user_agent},
                timeout=aiohttp.ClientTimeout(total=settings.crawler_timeout),
            )
        return self._session

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    # ------------------------------------------------------------------
    # robots.txt helpers
    # ------------------------------------------------------------------

    def _robots_url(self, url: str) -> str:
        parsed = urlparse(url)
        return f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    async def _fetch_robots(self, base_url: str) -> RobotFileParser | None:
        if base_url in self._robots_cache:
            return self._robots_cache[base_url]

        rp = RobotFileParser()
        rp.set_url(base_url)
        try:
            session = await self._get_session()
            async with session.get(base_url, allow_redirects=True) as resp:
                if resp.status == 200:
                    text = await resp.text(errors="replace")
                    rp.parse(text.splitlines())
                    self._robots_cache[base_url] = rp
                    return rp
        except Exception:
            pass
        # Cache failure so we don't keep retrying
        self._robots_cache[base_url] = None
        return None

    async def is_allowed(self, url: str) -> bool:
        """Return True if the crawler's user agent is allowed to fetch url."""
        robots_url = self._robots_url(url)
        rp = await self._fetch_robots(robots_url)
        if rp is None:
            return True  # can't read robots.txt → allow by convention
        return rp.can_fetch(settings.crawler_user_agent, url)

    # ------------------------------------------------------------------
    # Fetch
    # ------------------------------------------------------------------

    async def fetch(self, url: str) -> tuple[str, str]:
        """Fetch a URL, following redirects.

        Returns (html, final_url).
        Raises aiohttp.ClientError on network errors.
        """
        if not await self.is_allowed(url):
            logger.info("blocked by robots.txt", url=url)
            raise PermissionError(f"robots.txt disallows: {url}")

        session = await self._get_session()
        async with session.get(url, allow_redirects=True) as resp:
            resp.raise_for_status()
            content_type = resp.headers.get("Content-Type", "")
            if "text/html" not in content_type and "text/" not in content_type:
                raise ValueError(f"Non-HTML content type: {content_type}")
            html = await resp.text(errors="replace")
            final_url = str(resp.url)
        return html, final_url

    # ------------------------------------------------------------------
    # Extraction
    # ------------------------------------------------------------------

    def extract(self, html: str, url: str) -> dict:
        """Parse HTML and return structured content.

        Returns a dict with keys: title, text, summary, description, word_count.
        """
        soup = BeautifulSoup(html, "lxml")

        # Remove noise elements in-place
        for tag in soup.find_all(_NOISE_TAGS):
            tag.decompose()

        title = self._extract_title(soup)
        description = self._extract_meta_description(soup)
        text = self.clean_text(soup.get_text(separator=" ", strip=True))
        summary = text[:300]
        word_count = len(text.split())

        return {
            "title": title,
            "text": text,
            "summary": summary,
            "description": description,
            "word_count": word_count,
            "url": url,
        }

    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Prefer <title>, fall back to first <h1>."""
        tag = soup.find("title")
        if tag and tag.get_text(strip=True):
            return tag.get_text(strip=True)
        h1 = soup.find("h1")
        if h1 and h1.get_text(strip=True):
            return h1.get_text(strip=True)
        return "Untitled"

    def _extract_meta_description(self, soup: BeautifulSoup) -> str:
        meta = soup.find("meta", attrs={"name": "description"})
        if meta and meta.get("content"):
            return str(meta["content"])
        return ""

    def clean_text(self, text: str) -> str:
        """Normalize unicode, collapse whitespace."""
        # NFKC normalizes ligatures, full-width chars, etc.
        text = unicodedata.normalize("NFKC", text)
        # Collapse runs of whitespace (including newlines) to single space
        text = re.sub(r"\s+", " ", text).strip()
        return text
