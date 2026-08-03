from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.intent_score import IntentScore
from app.repositories.base_repository import BaseRepository


class IntentScoreRepository(BaseRepository[IntentScore]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, IntentScore)
