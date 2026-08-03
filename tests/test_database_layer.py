from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import Base
from app.services.brand_service import BrandService
from app.services.captured_signal_service import CapturedSignalService
from app.services.intent_score_service import IntentScoreService


def test_crud_services_work_with_sqlalchemy() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)

    brand_service = BrandService(session_factory=SessionLocal)
    signal_service = CapturedSignalService(session_factory=SessionLocal)
    score_service = IntentScoreService(session_factory=SessionLocal)

    brand = brand_service.create(
        name="Northstar Labs",
        domain="northstarlabs.com",
        industry="D2C",
        country="US",
        description="Direct-to-consumer wellness brand",
    )

    signal = signal_service.create(
        company=brand.name,
        signal_type="product_launch",
        source_url="https://example.com/launch",
        source_title="Northstar launches new product",
        source_snippet="Expanded into new product line",
        confidence=0.91,
        discovered_at=datetime(2026, 8, 1, 12, 0, 0),
        brand_id=brand.id,
    )

    score = score_service.create(
        brand_id=brand.id,
        weighted_score=0.87,
        reasoning="Strong launch momentum and repeat purchase signals",
        explanation="Recent funding and expansion signals increased the score",
    )

    assert brand.id is not None
    assert signal.id is not None
    assert score.id is not None

    loaded_brand = brand_service.get_by_id(brand.id)
    assert loaded_brand is not None
    assert loaded_brand.name == "Northstar Labs"

    loaded_signal = signal_service.get_by_id(signal.id)
    assert loaded_signal is not None
    assert loaded_signal.signal_type == "product_launch"

    loaded_score = score_service.get_by_id(score.id)
    assert loaded_score is not None
    assert loaded_score.weighted_score == 0.87

    updated_brand = brand_service.update(brand.id, name="Northstar Labs Inc")
    assert updated_brand is not None
    assert updated_brand.name == "Northstar Labs Inc"

    brand_service.delete(brand.id)
    assert brand_service.get_by_id(brand.id) is None
