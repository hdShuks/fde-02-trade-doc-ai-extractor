"""LLM extractor using the Anthropic Messages API over plain HTTP (no SDK needed).

Enabled only when ANTHROPIC_API_KEY and ANTHROPIC_MODEL are set. Text is redacted
before it is sent. Any failure falls back to the rule extractor.
"""
from __future__ import annotations

import json
import logging
import os

import httpx

from ..parsing import parse_amount, parse_date
from ..redact import redact
from ..schemas import FIELD_SPEC, DocType, ExtractedField, ExtractionResult

log = logging.getLogger(__name__)
API_URL = "https://api.anthropic.com/v1/messages"


def _tool_schema(doc_type: DocType) -> dict:
    props = {}
    for field, typ in FIELD_SPEC[doc_type].items():
        props[field] = {
            "type": "object",
            "properties": {
                "value": {"type": ["string", "number", "null"]},
                "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                "source": {"type": ["string", "null"], "description": "verbatim snippet the value came from"},
            },
            "required": ["value", "confidence"],
        }
    return {
        "name": "record_fields",
        "description": f"Record fields extracted from a {doc_type.value.replace('_', ' ')}. Use null when a field is absent. Dates as YYYY-MM-DD.",
        "input_schema": {"type": "object", "properties": props, "required": list(props)},
    }


class LLMExtractor:
    name = "llm"

    def __init__(self, fallback, client: httpx.Client | None = None, timeout: float = 30.0):
        self.fallback = fallback
        self.client = client or httpx.Client(timeout=timeout)
        self.model = os.environ.get("ANTHROPIC_MODEL", "")
        self.api_key = os.environ.get("ANTHROPIC_API_KEY", "")

    def extract(self, doc_id: str, text: str, doc_type: DocType) -> ExtractionResult:
        if doc_type not in FIELD_SPEC:
            return self.fallback.extract(doc_id, text, doc_type)
        try:
            tool = _tool_schema(doc_type)
            resp = self.client.post(
                API_URL,
                headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json={
                    "model": self.model,
                    "max_tokens": 2000,
                    "tools": [tool],
                    "tool_choice": {"type": "tool", "name": tool["name"]},
                    "messages": [{"role": "user", "content": "Extract the fields from this trade document. Copy values exactly; do not guess.\n\n" + redact(text)}],
                },
            )
            resp.raise_for_status()
            block = next(b for b in resp.json()["content"] if b.get("type") == "tool_use")
            return self._to_result(doc_id, doc_type, block["input"])
        except Exception as exc:  # noqa: BLE001 - any failure -> deterministic fallback
            log.warning("LLM extraction failed (%s); falling back to rules", exc)
            return self.fallback.extract(doc_id, text, doc_type)

    def _to_result(self, doc_id: str, doc_type: DocType, data: dict) -> ExtractionResult:
        fields = {}
        for field, typ in FIELD_SPEC[doc_type].items():
            item = data.get(field) or {}
            raw = item.get("value")
            if raw is None:
                value = None
            elif typ is float:
                value = parse_amount(str(raw))
            elif typ is int:
                value = int(parse_amount(str(raw)) or 0) or None
            elif typ.__name__ == "date":
                value = parse_date(str(raw))
            else:
                value = str(raw)
            fields[field] = ExtractedField(name=field, value=value, confidence=float(item.get("confidence", 0.5)) if value is not None else 0.0,
                                           source=item.get("source") or (json.dumps(raw) if raw is not None else None))
        return ExtractionResult(doc_id=doc_id, doc_type=doc_type, extractor=self.name, fields=fields)
