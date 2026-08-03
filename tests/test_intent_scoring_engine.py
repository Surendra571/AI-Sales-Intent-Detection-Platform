from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import Base
from app.models.brand import Brand
from app.models.captured_signal import CapturedSignal
from app.services.intent_scoring.engine import IntentScoringEngine


def test_intent_scoring_engine_combines_signal_weights_and_persists_summary() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)

    brand = Brand(name="Acme", domain="acme.example", industry="SaaS", country="US")
    with SessionLocal() as session:
        session.add(brand)
        session.commit()
        session.refresh(brand)
        brand_id = brand.id

        session.add(
            CapturedSignal(
                brand_id=brand_id,
                source_id=None,
                company=brand.name,
                signal_type="hiring",
                source_url="https://acme.example/jobs",
                source_title="Hiring spree",
                source_snippet="We are hiring 8 new engineers.",
                evidence="We are hiring 8 new engineers.",
                reason="Hiring activity indicates expansion.",
                confidence=0.9,
                discovered_at=datetime.now(UTC),
            )
        )
        session.add(
            CapturedSignal(
                brand_id=brand_id,
                source_id=None,
                company=brand.name,
                signal_type="funding",
                source_url="https://acme.example/funding",
                source_title="Funding round",
                source_snippet="Acme closed a new funding round.",
                evidence="closed a new funding round",
                reason="Funding activity indicates investment momentum.",
                confidence=0.8,
                discovered_at=datetime.now(UTC),
            )
        )
        session.add(
            CapturedSignal(
                brand_id=brand_id,
                source_id=None,
                company=brand.name,
                signal_type="shipping_delay_mention",
                source_url="https://acme.example/fulfillment",
                source_title="Shipping issue",
                source_snippet="Customers are reporting shipping delays.",
                evidence="shipping delays",
                reason="Shipping delays indicate pressure on fulfilment.",
                confidence=0.7,
                discovered_at=datetime.now(UTC),
            )
        )
        session.commit()

    config_path = Path("config/intent_scoring.yaml")
    engine_service = IntentScoringEngine(config_path=config_path)
    result = engine_service.score_brand(brand_id=brand_id, session_factory=SessionLocal)

    assert 0 <= result["overall_score"] <= 100
    assert result["ranking"] in {"low", "medium", "high", "very_high"}
    assert result["confidence"] >= 0
    assert result["top_evidence"]
    assert result["llm_summary"]
    assert "hiring" in result["reasoning"].lower()
    assert "funding" in result["reasoning"].lower()
