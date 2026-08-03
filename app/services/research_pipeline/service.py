from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.brand import Brand
from app.models.research_run import ResearchRun
from app.models.scraping_log import ScrapingLog
from app.models.signal_source import SignalSource
from app.repositories.brand_repository import BrandRepository
from app.services.research_pipeline.strategies import BaseResearchStrategy, ResearchItemPayload


class ResearchPipelineService:
    def __init__(self, session_factory: Callable[[], Session], strategies: dict[str, BaseResearchStrategy]) -> None:
        self.session_factory = session_factory
        self.strategies = strategies

    def _get_brand_repository(self, session: Session) -> BrandRepository:
        return BrandRepository(session)

    def run_brand_research(self, brand_id: str, source_types: list[str] | None = None) -> Any:
        with self.session_factory() as session:
            brand = self._get_brand_repository(session).get_by_id(brand_id)
            if brand is None:
                raise ValueError(f"Brand {brand_id} does not exist")

            selected_sources = source_types or list(self.strategies)
            run = ResearchRun(brand_id=brand.id, status="running", summary="Research pipeline started")
            session.add(run)
            session.commit()
            session.refresh(run)

            persisted_items: list[SignalSource] = []
            failed_sources: list[str] = []
            for source_type in selected_sources:
                strategy = self.strategies.get(source_type)
                if strategy is None:
                    continue

                try:
                    items = asyncio.run(strategy.collect(brand, context={"brand_id": brand.id}))
                except Exception as exc:  # pragma: no cover - defensive path
                    failed_sources.append(source_type)
                    self._log(session, brand.id, source_type, "failed", str(exc), None)
                    continue

                if not items:
                    self._log(session, brand.id, source_type, "empty", "No research items returned", None)
                    continue

                for item in items:
                    if self._already_exists(session, brand.id, item.url):
                        continue

                    signal_source = SignalSource(
                        brand_id=brand.id,
                        name=item.source_name or item.title,
                        source_type=item.source_type,
                        url=item.url,
                        title=item.title,
                        description=item.content,
                        published_date=item.published_date,
                        created_at=datetime.now(UTC),
                    )
                    session.add(signal_source)
                    session.flush()
                    persisted_items.append(signal_source)
                    self._log(session, brand.id, source_type, "success", "Research item persisted", item.url)

            run.status = "completed_with_errors" if failed_sources else "completed"
            run.summary = f"Persisted {len(persisted_items)} research items"
            session.commit()
            return type("ResearchRunResult", (), {"research_run": run, "items": persisted_items})()

    def list_items(self, brand_id: str) -> list[SignalSource]:
        with self.session_factory() as session:
            return (
                session.query(SignalSource)
                .filter(SignalSource.brand_id == brand_id)
                .order_by(SignalSource.created_at.desc())
                .all()
            )

    def _already_exists(self, session: Session, brand_id: str, url: str) -> bool:
        normalized_url = (url or "").strip().lower()
        if not normalized_url:
            return False
        existing = (
            session.query(SignalSource)
            .filter(SignalSource.brand_id == brand_id)
            .filter(func.lower(SignalSource.url) == normalized_url)
            .first()
        )
        return existing is not None

    def _log(
        self,
        session: Session,
        brand_id: str,
        source_type: str,
        status: str,
        message: str,
        source_url: str | None,
    ) -> None:
        log = ScrapingLog(
            brand_id=brand_id,
            source_url=source_url or "",
            status=status,
            message=f"{source_type}: {message}",
            created_at=datetime.now(UTC),
        )
        session.add(log)
