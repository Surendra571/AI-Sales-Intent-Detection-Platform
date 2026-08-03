from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.captured_signal import CapturedSignal
from app.models.intent_score import IntentScore


class IntentScoringEngine:
    DEFAULT_CONFIG: dict[str, int] = {
        "hiring": 20,
        "funding": 15,
        "leadership_change": 10,
        "complaint": 30,
        "competitor_mention": 40,
        "warehouse_expansion": 15,
        "shipping_delay_mention": 25,
        "product_launch": 12,
        "tech_stack": 8,
        "expansion": 14,
        "returns_policy_change": 9,
    }

    def __init__(self, config_path: str | Path | None = None) -> None:
        self.config_path = Path(config_path or "config/intent_scoring.yaml")
        self.weights = self._load_weights()

    def _load_weights(self) -> dict[str, int]:
        if self.config_path.exists():
            with self.config_path.open("r", encoding="utf-8") as handle:
                loaded = yaml.safe_load(handle) or {}
            if isinstance(loaded, dict):
                merged = dict(self.DEFAULT_CONFIG)
                merged.update({str(key): int(value) for key, value in loaded.items() if isinstance(value, (int, float))})
                return merged
        return dict(self.DEFAULT_CONFIG)

    def score_brand(self, brand_id: str, session_factory: Callable[[], Session]) -> dict[str, Any]:
        with session_factory() as session:
            signals = session.scalars(
                select(CapturedSignal).where(CapturedSignal.brand_id == brand_id).order_by(CapturedSignal.created_at.desc())
            ).all()

            if not signals:
                return {
                    "overall_score": 0.0,
                    "reasoning": "No extracted intent signals were found for this brand.",
                    "confidence": 0.0,
                    "top_evidence": "",
                    "llm_summary": "No evidence-backed signals were available for ranking.",
                    "ranking": "low",
                }

            scored_records: list[tuple[str, float, float, str, str]] = []
            for signal in signals:
                weight = self.weights.get(signal.signal_type, 0)
                if weight <= 0:
                    continue
                contribution = round(weight * float(signal.confidence), 4)
                scored_records.append(
                    (
                        signal.signal_type,
                        contribution,
                        float(signal.confidence),
                        signal.evidence or signal.source_snippet,
                        signal.reason or signal.source_snippet,
                    )
                )

            if not scored_records:
                return {
                    "overall_score": 0.0,
                    "reasoning": "No supported signal weights were configured for the detected signal types.",
                    "confidence": 0.0,
                    "top_evidence": "",
                    "llm_summary": "No evidence-backed signals were available for ranking.",
                    "ranking": "low",
                }

            total_weight = sum(self.weights.get(signal_type, 0) for signal_type, _, _, _, _ in scored_records)
            max_possible = sum(self.weights.values())
            total_points = sum(contribution for _, contribution, _, _, _ in scored_records)
            overall_score = round(min(100.0, (total_points / max_possible) * 100.0), 2)

            weighted_confidence = sum(confidence * self.weights.get(signal_type, 0) for signal_type, _, confidence, _, _ in scored_records)
            confidence = round(weighted_confidence / max(total_weight, 1), 4)

            signal_counts = Counter(signal_type for signal_type, _, _, _, _ in scored_records)
            top_signal_type, top_contribution, _, top_evidence, reason = max(
                scored_records,
                key=lambda item: (item[1], self.weights.get(item[0], 0), item[2]),
            )
            top_evidence_text = top_evidence.strip() if top_evidence else ""

            reasoning_parts = [
                f"{signal_type} contributes {self.weights.get(signal_type, 0)} weighted points (detected {count} time(s))."
                for signal_type, count in signal_counts.items()
            ]
            reasoning = " ".join(reasoning_parts)
            llm_summary = self._build_summary(brand_id, signal_counts, overall_score)

            intent_score = IntentScore(
                brand_id=brand_id,
                weighted_score=overall_score,
                reasoning=reasoning,
                explanation=llm_summary,
            )
            session.add(intent_score)
            session.commit()
            session.refresh(intent_score)

            ranking = self._rank(overall_score)
            return {
                "overall_score": overall_score,
                "reasoning": reasoning,
                "confidence": confidence,
                "top_evidence": top_evidence_text,
                "llm_summary": llm_summary,
                "ranking": ranking,
            }

    def _build_summary(self, brand_id: str, signal_counts: Counter[str], overall_score: float) -> str:
        signal_names = [
            f"{signal_type.replace('_', ' ')} ({count})"
            for signal_type, count in sorted(signal_counts.items())
        ]
        return (
            f"Brand {brand_id} shows an overall intent score of {overall_score:.2f}. "
            f"Detected signals: {', '.join(signal_names)}. "
            "This indicates sustained buying momentum driven by the strongest evidence-backed signal mix."
        )

    def _rank(self, overall_score: float) -> str:
        if overall_score >= 75:
            return "very_high"
        if overall_score >= 50:
            return "high"
        if overall_score >= 25:
            return "medium"
        return "low"
