"""Redact account numbers and similar identifiers before any external model call."""
from __future__ import annotations

import re

_PATTERNS = [
    (re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){2,7}(?:[ ]?[A-Z0-9]{1,3})?\b"), "[IBAN]"),
    (re.compile(r"(?i)(account\s*(?:no\.?|number|#)?\s*[:\-]?\s*)(\d[\d \-]{6,}\d)"), r"\1[ACCOUNT]"),
    (re.compile(r"\b(?:\d[ \-]?){13,19}\b"), "[CARD_OR_ACCOUNT]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[EMAIL]"),
]


def redact(text: str) -> str:
    for pattern, repl in _PATTERNS:
        text = pattern.sub(repl, text)
    return text
