from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup

from app.models.brand import Brand


@dataclass(slots=True)
class ResearchItemPayload:
    title: str
    url: str
    content: str
    published_date: datetime | None = None
    source_type: str = "unknown"
    source_name: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseResearchStrategy(ABC):
    def __init__(self, source_type: str, name: str | None = None) -> None:
        self.source_type = source_type
        self.name = name or source_type

    @abstractmethod
    async def collect(self, brand: Brand, context: dict | None = None) -> list[ResearchItemPayload]:
        raise NotImplementedError


class BaseHttpResearchStrategy(BaseResearchStrategy):
    def __init__(
        self,
        source_type: str,
        name: str | None = None,
        *,
        rate_limit_delay: float = 0.25,
        max_retries: int = 2,
        timeout: float = 10.0,
        max_parallelism: int = 4,
    ) -> None:
        super().__init__(source_type, name)
        self.rate_limit_delay = rate_limit_delay
        self.max_retries = max_retries
        self.timeout = timeout
        self.max_parallelism = max_parallelism
        self._semaphore = asyncio.Semaphore(max_parallelism)

    async def collect(self, brand: Brand, context: dict | None = None) -> list[ResearchItemPayload]:
        targets = self.build_targets(brand, context)
        if not targets:
            return []

        headers = {"User-Agent": "Mozilla/5.0 (compatible; AI-Sales-Intent/1.0; +https://example.com)"}
        async with httpx.AsyncClient(headers=headers, timeout=self.timeout) as client:
            tasks = [self._scrape_target(client, target) for target in targets]
            results = await asyncio.gather(*tasks)
        return [item for item in results if item is not None]

    @staticmethod
    def _normalize_domain(value: str) -> str:
        value = value.strip().lower().replace("http://", "").replace("https://", "")
        return value.rstrip("/")

    def build_targets(self, brand: Brand, context: dict | None = None) -> list[str]:
        return []

    async def _scrape_target(self, client: httpx.AsyncClient, target: str) -> ResearchItemPayload | None:
        for attempt in range(self.max_retries + 1):
            try:
                async with self._semaphore:
                    response = await client.get(target)
                    response.raise_for_status()
                html = response.text
                soup = BeautifulSoup(html, "html.parser")
                title = self._extract_title(soup, target)
                content = self._extract_content(soup)
                published_date = self._extract_published_date(soup)
                if title and content:
                    return ResearchItemPayload(
                        title=title,
                        url=target,
                        content=content,
                        published_date=published_date,
                        source_type=self.source_type,
                        source_name=self.name or target,
                    )
                return None
            except (httpx.HTTPError, RuntimeError, ValueError):
                if attempt >= self.max_retries:
                    return None
                await asyncio.sleep(0.5 * (attempt + 1))
        return None

    def _extract_title(self, soup: BeautifulSoup, fallback_url: str) -> str:
        tag = soup.find("title")
        if tag and tag.get_text(strip=True):
            return tag.get_text(strip=True)
        meta = soup.find("meta", attrs={"property": "og:title"}) or soup.find("meta", attrs={"name": "twitter:title"})
        if meta and meta.get("content"):
            return str(meta.get("content"))
        return fallback_url

    def _extract_content(self, soup: BeautifulSoup) -> str:
        for selector in (["article", "main"], ["body"]):
            container = soup.select_one(", ".join(selector))
            if container:
                text = container.get_text(" ", strip=True)
                if text:
                    return text[:5000]
        return soup.get_text(" ", strip=True)[:5000]

    def _extract_published_date(self, soup: BeautifulSoup) -> datetime | None:
        for candidate in [
            soup.find("time"),
            soup.find("meta", attrs={"property": "article:published_time"}),
            soup.find("meta", attrs={"name": "pubdate"}),
        ]:
            if candidate is None:
                continue
            raw_value = None
            if hasattr(candidate, "get"):
                raw_value = candidate.get("datetime") or candidate.get("content")
            if raw_value:
                try:
                    return datetime.fromisoformat(str(raw_value).replace("Z", "+00:00"))
                except ValueError:
                    continue
        return None


class CompanyWebsiteStrategy(BaseHttpResearchStrategy):
    def __init__(self) -> None:
        super().__init__("company_website", "Company Website")

    def build_targets(self, brand: Brand, context: dict | None = None) -> list[str]:
        domain = self._normalize_domain(brand.domain or brand.name)
        return [f"https://{domain}", f"https://www.{domain}"]


class NewsStrategy(BaseHttpResearchStrategy):
    def __init__(self) -> None:
        super().__init__("news", "News")

    def build_targets(self, brand: Brand, context: dict | None = None) -> list[str]:
        domain = self._normalize_domain(brand.domain or brand.name)
        return [f"https://{domain}/news", f"https://{domain}/press"]


class BlogStrategy(BaseHttpResearchStrategy):
    def __init__(self) -> None:
        super().__init__("blog", "Blog")

    def build_targets(self, brand: Brand, context: dict | None = None) -> list[str]:
        domain = self._normalize_domain(brand.domain or brand.name)
        return [f"https://{domain}/blog", f"https://{domain}/blogs"]


class PressReleaseStrategy(BaseHttpResearchStrategy):
    def __init__(self) -> None:
        super().__init__("press_release", "Press Release")

    def build_targets(self, brand: Brand, context: dict | None = None) -> list[str]:
        domain = self._normalize_domain(brand.domain or brand.name)
        return [f"https://{domain}/press-releases", f"https://{domain}/press"]


class LinkedInStrategy(BaseHttpResearchStrategy):
    def __init__(self) -> None:
        super().__init__("linkedin", "LinkedIn")

    def build_targets(self, brand: Brand, context: dict | None = None) -> list[str]:
        slug = self._slugify(brand.name)
        return [f"https://www.linkedin.com/company/{slug}"]

    def _slugify(self, value: str) -> str:
        return "".join(ch if ch.isalnum() else "-" for ch in value.lower()).strip("-")


class JobBoardStrategy(BaseHttpResearchStrategy):
    def __init__(self) -> None:
        super().__init__("job_board", "Job Board")

    def build_targets(self, brand: Brand, context: dict | None = None) -> list[str]:
        query = quote_plus(f"{brand.name} jobs")
        return [f"https://www.google.com/search?q={query}"]


class TrustpilotStrategy(BaseHttpResearchStrategy):
    def __init__(self) -> None:
        super().__init__("trustpilot", "Trustpilot")

    def build_targets(self, brand: Brand, context: dict | None = None) -> list[str]:
        query = quote_plus(brand.name)
        return [f"https://www.trustpilot.com/search?query={query}"]


class G2Strategy(BaseHttpResearchStrategy):
    def __init__(self) -> None:
        super().__init__("g2", "G2")

    def build_targets(self, brand: Brand, context: dict | None = None) -> list[str]:
        query = quote_plus(brand.name)
        return [f"https://www.g2.com/search?query={query}"]


class RedditStrategy(BaseHttpResearchStrategy):
    def __init__(self) -> None:
        super().__init__("reddit", "Reddit")

    def build_targets(self, brand: Brand, context: dict | None = None) -> list[str]:
        query = quote_plus(brand.name)
        return [f"https://www.reddit.com/search/?q={query}"]


class TwitterStrategy(BaseHttpResearchStrategy):
    def __init__(self) -> None:
        super().__init__("twitter", "Twitter/X")

    def build_targets(self, brand: Brand, context: dict | None = None) -> list[str]:
        query = quote_plus(brand.name)
        return [f"https://www.x.com/search?q={query}"]


class GoogleSearchStrategy(BaseHttpResearchStrategy):
    def __init__(self) -> None:
        super().__init__("google_search", "Google Search")

    def build_targets(self, brand: Brand, context: dict | None = None) -> list[str]:
        query = quote_plus(brand.name)
        return [f"https://www.google.com/search?q={query}"]


def build_default_strategies() -> dict[str, BaseResearchStrategy]:
    return {
        "company_website": CompanyWebsiteStrategy(),
        "news": NewsStrategy(),
        "blog": BlogStrategy(),
        "press_release": PressReleaseStrategy(),
        "linkedin": LinkedInStrategy(),
        "job_board": JobBoardStrategy(),
        "trustpilot": TrustpilotStrategy(),
        "g2": G2Strategy(),
        "reddit": RedditStrategy(),
        "twitter": TwitterStrategy(),
        "google_search": GoogleSearchStrategy(),
    }
