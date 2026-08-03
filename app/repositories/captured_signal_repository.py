from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.captured_signal import CapturedSignal
from app.repositories.base_repository import BaseRepository


class CapturedSignalRepository(BaseRepository[CapturedSignal]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, CapturedSignal)
