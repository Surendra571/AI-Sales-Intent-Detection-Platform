from __future__ import annotations

from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import Base
from app.models.brand import Brand
from app.services.research_pipeline.service import ResearchPipelineService
from app.services.research_pipeline.strategies import BaseResearchStrategy, ResearchItemPayload


class StaticStrategy(BaseResearchStrategy):
    def __init__(self, source_type: str) -> None:
        super().__init__(source_type)

    async def collect(self, brand: Brand, context: dict | None = None) -> list[ResearchItemPayload]:
        return [
            ResearchItemPayload(
                title="Acme expands into enterprise",
                url="https://acme.example/enterprise",
                content="Acme announced a new enterprise offering.",
                published_date=datetime(2026, 8, 1, 9, 0, 0),
                source_type=self.source_type,
                source_name="company-website",
            )
        ]


def test_research_pipeline_persists_items_and_skips_duplicates() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)

    brand = Brand(name="Acme", domain="acme.example", industry="SaaS", country="US")
    with SessionLocal() as session:
        session.add(brand)
        session.commit()
        session.refresh(brand)

    pipeline = ResearchPipelineService(
        session_factory=SessionLocal,
        strategies={"company_website": StaticStrategy("company_website")},
    )

    first_run = pipeline.run_brand_research(brand.id, source_types=["company_website"])
    assert first_run.research_run is not None
    assert len(first_run.items) == 1

    second_run = pipeline.run_brand_research(brand.id, source_types=["company_website"])
    assert len(second_run.items) == 0

    persisted_items = pipeline.list_items(brand_id=brand.id)
    assert len(persisted_items) == 1
    assert persisted_items[0].title == "Acme expands into enterprise"
