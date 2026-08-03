from __future__ import annotations

import json


class JSONExtractionPromptBuilder:
    def __init__(self) -> None:
        self.system_prompt = (
            "You are a grounded evidence-only intent signal extraction assistant. "
            "Return only valid JSON. Use only information explicitly present in the source text. "
            "Do not infer or hallucinate any signal. If no valid signal is supported by the document, return an empty list."
        )

    def build(self, source_text: str, brand_name: str) -> str:
        return (
            f"{self.system_prompt}\n\n"
            "Task: Extract buying-intent signals from the document content for the brand '{brand_name}'.\n"
            "For every supported signal RETURN a JSON object with exactly these keys:\n"
            "- signal_type\n"
            "- confidence\n"
            "- reason\n"
            "- evidence\n"
            "- snippet\n"
            "Rules:\n"
            "1. The confidence must be a number between 0 and 1.\n"
            "2. The reason must cite only text that appears in the source.\n"
            "3. The evidence must be a short direct quote or exact phrase from the source.\n"
            "4. The snippet must be a short excerpt from the source.\n"
            "5. Ignore any signal that cannot be directly supported by the source.\n"
            "6. Output strict JSON only, with a top-level array.\n\n"
            f"Source text:\n{source_text}"
        )

    def parse_response(self, response_text: str) -> list[dict[str, object]]:
        cleaned = response_text.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(cleaned)
        if not isinstance(parsed, list):
            raise ValueError("Expected top-level JSON array")
        return [self._validate_payload(item) for item in parsed]

    def _validate_payload(self, payload: object) -> dict[str, object]:
        if not isinstance(payload, dict):
            raise ValueError("Each extraction item must be a JSON object")

        required = {"signal_type", "confidence", "reason", "evidence", "snippet"}
        missing = required.difference(payload)
        if missing:
            raise ValueError(f"Missing keys: {sorted(missing)}")

        if not isinstance(payload["signal_type"], str) or not payload["signal_type"].strip():
            raise ValueError("signal_type must be a non-empty string")
        if not isinstance(payload["confidence"], (int, float)) or not 0 <= float(payload["confidence"]) <= 1:
            raise ValueError("confidence must be a number between 0 and 1")
        for key in {"reason", "evidence", "snippet"}:
            if not isinstance(payload[key], str) or not payload[key].strip():
                raise ValueError(f"{key} must be a non-empty string")
        return payload
