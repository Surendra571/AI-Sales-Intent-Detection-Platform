from __future__ import annotations

import csv
import json
from collections import defaultdict
from datetime import datetime, UTC
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.brand import Brand
from app.models.captured_signal import CapturedSignal
from app.models.intent_score import IntentScore
from app.models.outreach_sequence import OutreachSequence
from app.models.research_run import ResearchRun
from app.models.signal_source import SignalSource


class ReportGenerator:
    def __init__(self, output_dir: str | Path = "output") -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate(self, brand_id: str, session_factory: Any) -> dict[str, str]:
        with session_factory() as session:
            brand = session.get(Brand, brand_id)
            if brand is None:
                raise ValueError(f"Brand {brand_id} does not exist")

            signals = session.scalars(select(CapturedSignal).where(CapturedSignal.brand_id == brand_id)).all()
            scores = session.scalars(select(IntentScore).where(IntentScore.brand_id == brand_id)).all()
            outreach = session.scalars(select(OutreachSequence).where(OutreachSequence.brand_id == brand_id)).all()
            research_items = session.scalars(select(SignalSource).where(SignalSource.brand_id == brand_id)).all()
            runs = session.scalars(select(ResearchRun).where(ResearchRun.brand_id == brand_id)).all()

        signals_payload = [
            {
                "brand_id": signal.brand_id,
                "signal_type": signal.signal_type,
                "source_url": signal.source_url,
                "source_title": signal.source_title,
                "source_snippet": signal.source_snippet,
                "evidence": signal.evidence,
                "reason": signal.reason,
                "confidence": signal.confidence,
            }
            for signal in signals
        ]

        scores_payload = [
            {
                "brand_id": score.brand_id,
                "weighted_score": score.weighted_score,
                "reasoning": score.reasoning,
                "explanation": score.explanation,
                "created_at": score.created_at.isoformat(),
            }
            for score in scores
        ]

        outreach_payload = [
            {
                "id": item.id,
                "sequence_name": item.sequence_name,
                "content": item.content,
                "created_at": item.created_at.isoformat(),
            }
            for item in outreach
        ]

        company_ranking = self._rank_companies(session_factory)

        markdown_path = self.output_dir / "research_summary.md"
        csv_signals_path = self.output_dir / "signals.csv"
        csv_scores_path = self.output_dir / "intent_scores.csv"
        outreach_path = self.output_dir / "outreach.json"
        memo_path = self.output_dir / "memo.pdf"

        self._write_markdown(markdown_path, brand, company_ranking, scores_payload, signals_payload, research_items, runs)
        self._write_csv(csv_signals_path, signals_payload)
        self._write_csv(csv_scores_path, scores_payload)
        self._write_json(outreach_path, outreach_payload)
        self._write_placeholder_pdf(memo_path)

        return {
            "research_summary": str(markdown_path),
            "intent_scores": str(csv_scores_path),
            "signals": str(csv_signals_path),
            "outreach": str(outreach_path),
            "memo": str(memo_path),
        }

    def _rank_companies(self, session_factory: Any) -> list[dict[str, Any]]:
        with session_factory() as session:
            rows = session.execute(
                select(Brand.id, Brand.name, IntentScore.weighted_score)
                .join(IntentScore, IntentScore.brand_id == Brand.id, isouter=True)
                .order_by(IntentScore.weighted_score.desc())
            ).all()

        ranked = []
        seen: set[str] = set()
        for brand_id, name, weighted_score in rows:
            if brand_id in seen:
                continue
            seen.add(brand_id)
            ranked.append({"brand_id": brand_id, "company": name, "weighted_score": weighted_score or 0.0})
        return ranked

    def _write_markdown(
        self,
        path: Path,
        brand: Brand,
        company_ranking: list[dict[str, Any]],
        scores_payload: list[dict[str, Any]],
        signals_payload: list[dict[str, Any]],
        research_items: list[SignalSource],
        runs: list[ResearchRun],
    ) -> None:
        top_score = max((item["weighted_score"] for item in scores_payload), default=0.0)
        top_signal_type = ""
        if signals_payload:
            counts = defaultdict(int)
            for signal in signals_payload:
                counts[signal["signal_type"]] += 1
            top_signal_type = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[0][0]

        lines = [
            f"# Research Summary for {brand.name}",
            "",
            "## Company Ranking",
            "",
            "| Company | Weighted Score |",
            "| --- | ---: |",
        ]
        for item in company_ranking[:5]:
            lines.append(f"| {item['company']} | {item['weighted_score']:.2f} |")

        lines.extend([
            "",
            "## Signals",
            "",
            "| Signal Type | Confidence | Evidence |",
            "| --- | ---: | --- |",
        ])
        for signal in signals_payload[:10]:
            lines.append(f"| {signal['signal_type']} | {signal['confidence']:.2f} | {signal['evidence'] or signal['source_snippet']} |")

        lines.extend([
            "",
            "## Reasoning and LLM Explanation",
            "",
            f"- Highest score: {top_score:.2f}",
            f"- Dominant signal type: {top_signal_type}",
        ])
        for score in scores_payload[:3]:
            lines.append(f"- Reasoning: {score['reasoning']}")
            lines.append(f"- LLM explanation: {score['explanation']}")

        lines.extend([
            "",
            "## Limitations",
            "",
            "- Model output remains bounded by source evidence and prompt constraints.",
            "- Ranking is only as strong as the quality and freshness of the captured signals.",
            "",
            "## Future Improvements",
            "",
            "- Add a persistent report history and curated PDF export.",
            "- Add retrieval-ranked evidence synthesis to better summarize the strongest signal cluster.",
            "- Add stricter confidence calibration and additional signal taxonomy coverage.",
            "",
            "## Research Collection Summary",
            "",
            f"- Research items captured: {len(research_items)}",
            f"- Research runs: {len(runs)}",
        ])

        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _write_csv(self, path: Path, rows: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not rows:
            path.write_text("", encoding="utf-8")
            return
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    def _write_json(self, path: Path, payload: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _write_placeholder_pdf(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 144] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n4 0 obj\n<< /Length 49 >>\nstream\nBT /F1 12 Tf 20 100 Td (Memo placeholder) Tj ET\nendstream\nendobj\n5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\nxref\n0 6\n0000000000 65535 f \n0000000010 00000 n \n0000000063 00000 n \n0000000122 00000 n \n0000000241 00000 n \n0000000290 00000 n \ntrailer\n<< /Root 1 0 R /Size 6 >>\nstartxref\n365\n%%EOF\n",
            encoding="utf-8",
        )
