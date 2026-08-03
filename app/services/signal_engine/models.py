from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.services.signal_engine.enums import SignalCategory


@dataclass(frozen=True)
class SignalDefinition:
    category: SignalCategory
    name: str
    description: str
    weight: float
    score_impact: float

    def validate(self) -> None:
        if not self.name.strip():
            raise ValueError("Signal name cannot be empty")
        if not 0 <= self.weight <= 1:
            raise ValueError("Signal weight must be between 0 and 1")
        if not -1 <= self.score_impact <= 1:
            raise ValueError("Signal score impact must be between -1 and 1")


@dataclass(frozen=True)
class SignalEvidence:
    category: SignalCategory
    name: str
    description: str
    confidence: float
    metadata: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if not 0 <= self.confidence <= 1:
            raise ValueError("Confidence must be between 0 and 1")
        if not self.description.strip():
            raise ValueError("Evidence description cannot be empty")
