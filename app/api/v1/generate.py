from __future__ import annotations

from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel

from app.api.dependencies import AuthContext, get_auth_context

router = APIRouter(prefix="/api/v1", tags=["generate"])


class GenerateRequest(BaseModel):
    brand_id: str
    prompt: str


def _run_generation_task(brand_id: str, prompt: str) -> None:
    # Placeholder background workflow for downstream generation orchestration.
    return None


@router.post("/generate")
def generate_payload(
    payload: GenerateRequest,
    background_tasks: BackgroundTasks,
    auth: AuthContext = Depends(get_auth_context),
) -> dict[str, Any]:
    del auth
    if not payload.prompt.strip():
        raise HTTPException(status_code=400, detail="prompt must be non-empty")

    background_tasks.add_task(_run_generation_task, payload.brand_id, payload.prompt)
    return {
        "success": True,
        "data": {
            "brand_id": payload.brand_id,
            "status": "queued",
            "prompt": payload.prompt,
        },
        "meta": {"background": True},
    }
