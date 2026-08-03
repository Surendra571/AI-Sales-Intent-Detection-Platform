from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db.session import SessionLocal
from app.services.research_pipeline.service import ResearchPipelineService
from app.services.research_pipeline.strategies import build_default_strategies

router = APIRouter(prefix="/api/v1", tags=["research"])


class ResearchRequest(BaseModel):
    brand_id: str
    source_types: list[str] | None = None


class ResearchResponse(BaseModel):
    brand_id: str
    research_run_id: str | None = None
    item_count: int


@router.post("/research", response_model=ResearchResponse)
def run_research(payload: ResearchRequest) -> ResearchResponse:
    service = ResearchPipelineService(session_factory=SessionLocal, strategies=build_default_strategies())

    try:
        result = service.run_brand_research(payload.brand_id, payload.source_types)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return ResearchResponse(
        brand_id=payload.brand_id,
        research_run_id=getattr(result.research_run, "id", None),
        item_count=len(result.items),
    )


@router.get("/research/{brand_id}")
def list_research(brand_id: str) -> list[dict[str, object]]:
    service = ResearchPipelineService(session_factory=SessionLocal, strategies=build_default_strategies())
    return [
        {
            "id": item.id,
            "title": item.title,
            "url": item.url,
            "content": item.description,
            "published_date": item.published_date,
            "source_type": item.source_type,
        }
        for item in service.list_items(brand_id)
    ]
