from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.brand import Brand
from app.models.captured_signal import CapturedSignal
from app.models.signal_source import SignalSource
from app.repositories.captured_signal_repository import CapturedSignalRepository
from app.services.signal_engine.models import SignalEvidence
from app.services.signal_engine.service import SignalEngineService
from app.services.signal_extraction.prompts import JSONExtractionPromptBuilder


class AIExtractionService:
    def __init__(
        self,
        session_factory: Callable[[], Session],
        extractor: Any,
        signal_engine: SignalEngineService,
        prompt_builder: JSONExtractionPromptBuilder | None = None,
    ) -> None:
        self.session_factory = session_factory
        self.extractor = extractor
        self.signal_engine = signal_engine
        self.prompt_builder = prompt_builder or JSONExtractionPromptBuilder()

    def _get_repository(self, session: Session) -> CapturedSignalRepository:
        return CapturedSignalRepository(session)

    def extract_for_brand(self, brand_id: str) -> list[CapturedSignal]:
        with self.session_factory() as session:
            session.expire_on_commit = False
            brand_name = session.scalar(select(Brand.name).where(Brand.id == brand_id))
            if brand_name is None:
                raise ValueError(f"Brand {brand_id} does not exist")

            sources = session.query(SignalSource).filter(SignalSource.brand_id == brand_id).all()
            persisted: list[CapturedSignal] = []
            for source in sources:
                source_text = source.description or source.title or source.url or ""
                if not source_text.strip():
                    continue

                prompt = self.prompt_builder.build(source_text, brand_name)
                extracted = self._run_with_validation(prompt, source_text)
                for item in extracted:
                    signal_type = str(item["signal_type"])
                    confidence = float(item["confidence"])
                    evidence = str(item["evidence"])
                    snippet = str(item["snippet"])
                    reason = str(item["reason"])

                    try:
                        definition = self.signal_engine.get_definition_by_name(signal_type)
                    except ValueError:
                        continue

                    if not self._grounded_in_source(source_text, evidence, snippet, reason):
                        continue

                    evidence_object = SignalEvidence(
                        category=definition.category,
                        name=definition.name,
                        description=reason,
                        confidence=confidence,
                        metadata={"source_url": source.url, "evidence": evidence, "snippet": snippet},
                    )
                    evidence_object.validate()

                    signal = CapturedSignal(
                        brand_id=brand_id,
                        source_id=source.id,
                        company=brand_name,
                        signal_type=signal_type,
                        source_url=source.url or "",
                        source_title=source.title or "",
                        source_snippet=snippet,
                        evidence=evidence,
                        reason=reason,
                        confidence=confidence,
                        discovered_at=datetime.now(UTC),
                    )
                    session.add(signal)
                    session.flush()
                    persisted.append(signal)
            session.commit()
            return persisted

    def _run_with_validation(self, prompt: str, source_text: str) -> list[dict[str, object]]:
        attempts = 0
        while attempts < 3:
            try:
                raw_response = self.extractor.extract(prompt)
                if isinstance(raw_response, str):
                    parsed = self.prompt_builder.parse_response(raw_response)
                    if not parsed:
                        return []
                    return parsed
                if isinstance(raw_response, list):
                    parsed = []
                    for item in raw_response:
                        if isinstance(item, dict):
                            parsed.append(self.prompt_builder._validate_payload(item))
                    return parsed
                raise ValueError("Extractor returned unsupported format")
            except Exception:
                attempts += 1
        return []

    def _grounded_in_source(self, source_text: str, evidence: str, snippet: str, reason: str) -> bool:
        lowered_source = source_text.lower()
        return (
            evidence.lower() in lowered_source
            or snippet.lower() in lowered_source
            or reason.lower() in lowered_source
        )

    def list_signals(self, brand_id: str) -> list[CapturedSignal]:
        with self.session_factory() as session:
            session.expire_on_commit = False
            return (
                session.query(CapturedSignal)
                .filter(CapturedSignal.brand_id == brand_id)
                .order_by(CapturedSignal.created_at.desc())
                .all()
            )
