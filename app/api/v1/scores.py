from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select

from app.api.dependencies import AuthContext, get_auth_context, get_pagination
from app.db.session import SessionLocal
from app.models.intent_score import IntentScore
from app.services.intent_scoring.engine import IntentScoringEngine

router = APIRouter(prefix="/api/v1", tags=["scores"])


class ScoreRequest(BaseModel):
    brand_id: str


@router.post("/score")
def score_brand(payload: ScoreRequest, auth: AuthContext = Depends(get_auth_context)) -> dict[str, Any]:
    del auth
    try:
        engine = IntentScoringEngine(config_path=Path("config/intent_scoring.yaml"))
        result = engine.score_brand(brand_id=payload.brand_id, session_factory=SessionLocal)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "success": True,
        "data": result,
        "meta": {"brand_id": payload.brand_id},
    }


@router.get("/scores")
def list_scores(
    brand_id: str | None = Query(default=None),
    pagination: dict[str, int] = Depends(get_pagination),
    auth: AuthContext = Depends(get_auth_context),
) -> dict[str, Any]:
    del auth
    with SessionLocal() as session:
        stmt = select(IntentScore)
        count_stmt = select(func.count(IntentScore.id))
        if brand_id:
            stmt = stmt.where(IntentScore.brand_id == brand_id)
            count_stmt = count_stmt.where(IntentScore.brand_id == brand_id)
        items = session.scalars(stmt.order_by(IntentScore.created_at.desc()).offset(pagination["offset"]).limit(pagination["limit"])).all()
        total = session.scalar(count_stmt) or 0
        return {
            "success": True,
            "data": [
                {
                    "id": item.id,
                    "brand_id": item.brand_id,
                    "weighted_score": item.weighted_score,
                    "reasoning": item.reasoning,
                    "explanation": item.explanation,
                }
                for item in items
            ],
            "meta": {
                "limit": pagination["limit"],
                "offset": pagination["offset"],
                "count": len(items),
                "total": total,
            },
        }
