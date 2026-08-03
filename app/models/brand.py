from __future__ import annotations

from datetime import datetime, UTC
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base

if TYPE_CHECKING:
    from app.models.captured_signal import CapturedSignal
    from app.models.intent_score import IntentScore
    from app.models.outreach_sequence import OutreachSequence
    from app.models.research_run import ResearchRun
    from app.models.scraping_log import ScrapingLog
    from app.models.signal_source import SignalSource


class Brand(Base):
    __tablename__ = "brands"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str | None] = mapped_column(String(255), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(255), nullable=True)
    country: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

    signals: Mapped[list["CapturedSignal"]] = relationship(back_populates="brand", cascade="all, delete-orphan")
    intent_scores: Mapped[list["IntentScore"]] = relationship(back_populates="brand", cascade="all, delete-orphan")
    outreach_sequences: Mapped[list["OutreachSequence"]] = relationship(back_populates="brand", cascade="all, delete-orphan")
    research_runs: Mapped[list["ResearchRun"]] = relationship(back_populates="brand", cascade="all, delete-orphan")
    scraping_logs: Mapped[list["ScrapingLog"]] = relationship(back_populates="brand", cascade="all, delete-orphan")
    signal_sources: Mapped[list["SignalSource"]] = relationship(back_populates="brand", cascade="all, delete-orphan")
