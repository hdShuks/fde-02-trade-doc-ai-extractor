from __future__ import annotations

import logging
import os
from typing import Protocol

from ..schemas import DocType, ExtractionResult

log = logging.getLogger(__name__)


class Extractor(Protocol):
    name: str

    def extract(self, doc_id: str, text: str, doc_type: DocType) -> ExtractionResult: ...


def get_extractor() -> Extractor:
    """Pick the LLM extractor only when the operator has configured one; otherwise rules.

    Required env vars for the LLM path: ANTHROPIC_API_KEY and ANTHROPIC_MODEL.
    The LLM extractor falls back to rules on any error, so the pipeline never stops.
    """
    from .rules import RuleExtractor

    if os.getenv("ANTHROPIC_API_KEY") and os.getenv("ANTHROPIC_MODEL"):
        from .llm import LLMExtractor

        log.info("using LLM extractor with rules fallback")
        return LLMExtractor(fallback=RuleExtractor())
    return RuleExtractor()
