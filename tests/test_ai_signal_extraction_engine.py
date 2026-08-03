from __future__ import annotations

from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import Base
from app.models.brand import Brand
from app.models.signal_source import SignalSource
from app.services.signal_engine.enums import SignalCategory
from app.services.signal_engine.models import SignalDefinition, SignalEvidence
from app.services.signal_engine.registry import SignalRegistry
from app.services.signal_engine.service import SignalEngineService
from app.services.signal_extraction.service import AIExtractionService
from app.services.signal_extraction.prompts import JSONExtractionPromptBuilder


class FakeExtractor:
    def __init__(self) -> None:
        self.prompt_builder = JSONExtractionPromptBuilder()

    def extract(self, text: str) -> list[dict[str, object]]:
        if "announced" in text and "product" in text:
            return [
                {
                    "signal_type": "product_launch",
                    "confidence": 0.91,
                    "reason": "The source says the company announced a new product.",
                    "evidence": "announced a new product",
                    "snippet": "Acme announced a new product for enterprise buyers.",
                }
            ]
        return []


def test_ai_signal_extraction_engine_persists_valid_sources_only() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)

    brand = Brand(name="Acme", domain="acme.example", industry="SaaS", country="US")
    source = SignalSource(
        brand_id=None,
        name="Acme company site",
        source_type="company_website",
        url="https://acme.example",
        title="Acme launches enterprise product",
        description="Acme announced a new product for enterprise buyers.",
        created_at=datetime(2026, 8, 1, 9, 0, 0),
    )

    with SessionLocal() as session:
        session.add(brand)
        session.commit()
        session.refresh(brand)
        brand_id = brand.id

        source.brand_id = brand_id
        session.add(source)
        session.commit()
        session.refresh(source)

    registry = SignalRegistry()
    registry.extend(
        SignalDefinition(
            category=SignalCategory.PRODUCT_LAUNCH,
            name="Product Launch Signal",
            description="A new product launch indicates growth momentum",
            weight=0.8,
            score_impact=0.15,
        )
    )
    service = AIExtractionService(
        session_factory=SessionLocal,
        extractor=FakeExtractor(),
        signal_engine=SignalEngineService(registry=registry),
    )

    result = service.extract_for_brand(brand_id)
    assert len(result) == 1
    assert result[0].signal_type == "product_launch"
    assert result[0].confidence == 0.91

    persisted = service.list_signals(brand_id=brand_id)
    assert len(persisted) == 1
    assert persisted[0].source_title == source.title
    assert persisted[0].signal_type == "product_launch"
