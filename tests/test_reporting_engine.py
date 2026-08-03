from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import Base
from app.models.brand import Brand
from app.models.captured_signal import CapturedSignal
from app.models.intent_score import IntentScore
from app.models.outreach_sequence import OutreachSequence
from app.services.reporting.generator import ReportGenerator


def test_report_generator_writes_expected_outputs() -> None:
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
            IntentScore(
                brand_id=brand_id,
                weighted_score=72.5,
                reasoning="Hiring and funding are the dominant evidence-backed signals.",
                explanation="This brand shows strong buying momentum and expansion intent.",
            )
        )
        session.add(
            OutreachSequence(
                brand_id=brand_id,
                sequence_name="follow_up",
                content=" Personalized outreach message",
            )
        )
        session.commit()

    generator = ReportGenerator(output_dir=Path("output"))
    output_map = generator.generate(brand_id=brand_id, session_factory=SessionLocal)

    assert Path(output_map["research_summary"]).exists()
    assert Path(output_map["intent_scores"]).exists()
    assert Path(output_map["signals"]).exists()
    assert Path(output_map["outreach"]).exists()
    assert Path(output_map["memo"]).exists()
