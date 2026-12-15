import httpx

from tradedoc.extractors.llm import LLMExtractor
from tradedoc.extractors.rules import RuleExtractor
from tradedoc.schemas import DocType


def _client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_llm_result_is_parsed_and_text_redacted(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("ANTHROPIC_MODEL", "test-model")
    seen = {}

    def handler(request):
        seen["body"] = request.content.decode()
        return httpx.Response(200, json={"content": [{"type": "tool_use", "name": "record_fields", "input": {
            "invoice_number": {"value": "INV-1", "confidence": 0.9, "source": "Invoice No: INV-1"},
            "total_amount": {"value": "USD 1,250.50", "confidence": 0.8},
            "invoice_date": {"value": "2026-11-18", "confidence": 0.95},
        }}]})

    ex = LLMExtractor(fallback=RuleExtractor(), client=_client(handler))
    r = ex.extract("inv", "COMMERCIAL INVOICE\nAccount Number: 1234 5678 9012 3456", DocType.commercial_invoice)
    assert r.extractor == "llm"
    assert r.get("total_amount") == 1250.50
    assert r.get("invoice_date").isoformat() == "2026-11-18"
    assert r.get("seller") is None
    assert "1234 5678" not in seen["body"]


def test_llm_failure_falls_back_to_rules(monkeypatch, clean_docs):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("ANTHROPIC_MODEL", "test-model")
    ex = LLMExtractor(fallback=RuleExtractor(), client=_client(lambda r: httpx.Response(500)))
    r = ex.extract("lc", clean_docs["01_letter_of_credit.txt"], DocType.letter_of_credit)
    assert r.extractor == "rules"
    assert r.get("amount") == 250000.0
