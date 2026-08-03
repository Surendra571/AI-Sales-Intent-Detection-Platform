from __future__ import annotations

from collections.abc import Callable
from typing import Any

from sqlalchemy.orm import Session

from app.models.captured_signal import CapturedSignal
from app.repositories.captured_signal_repository import CapturedSignalRepository


class CapturedSignalService:
    def __init__(self, session_factory: Callable[[], Session]) -> None:
        self.session_factory = session_factory

    def _get_repository(self, session: Session) -> CapturedSignalRepository:
        return CapturedSignalRepository(session)

    def create(self, **kwargs: Any) -> CapturedSignal:
        with self.session_factory() as session:
            repository = self._get_repository(session)
            return repository.create(**kwargs)

    def get_by_id(self, object_id: str) -> CapturedSignal | None:
        with self.session_factory() as session:
            repository = self._get_repository(session)
            return repository.get_by_id(object_id)

    def update(self, object_id: str, **kwargs: Any) -> CapturedSignal | None:
        with self.session_factory() as session:
            repository = self._get_repository(session)
            return repository.update(object_id, **kwargs)

    def delete(self, object_id: str) -> bool:
        with self.session_factory() as session:
            repository = self._get_repository(session)
            return repository.delete(object_id)
