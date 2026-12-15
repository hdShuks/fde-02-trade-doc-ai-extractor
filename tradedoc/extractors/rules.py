"""Deterministic extractor: labelled-field regexes. Fast, explainable, runs offline."""
from __future__ import annotations

import re

from ..parsing import parse_amount, parse_date
from ..schemas import FIELD_SPEC, DocType, ExtractedField, ExtractionResult

# Label synonyms seen on real-world documents (field -> list of label regexes).
LABELS: dict[str, list[str]] = {
    "lc_number": [r"(?:documentary\s+)?credit\s+(?:no|number)\.?", r"l/?c\s+(?:no|number|ref(?:erence)?)\.?"],
    "applicant": [r"applicant"],
    "beneficiary": [r"beneficiary"],
    "currency": [r"currency"],
    "amount": [r"(?:credit\s+)?amount"],
    "tolerance_pct": [r"(?:amount\s+)?tolerance"],
    "expiry_date": [r"(?:date\s+of\s+)?expiry(?:\s+date)?"],
    "latest_shipment_date": [r"latest\s+(?:date\s+of\s+)?shipment(?:\s+date)?"],
    "port_of_loading": [r"port\s+of\s+loading"],
    "port_of_discharge": [r"port\s+of\s+discharge"],
    "goods_description": [r"description\s+of\s+goods", r"goods(?:\s+description)?"],
    "presentation_days": [r"period\s+for\s+presentation", r"presentation\s+period"],
    "invoice_number": [r"invoice\s+(?:no|number)\.?"],
    "invoice_date": [r"invoice\s+date", r"date\s+of\s+invoice"],
    "seller": [r"seller", r"exporter"],
    "buyer": [r"buyer", r"importer"],
    "total_amount": [r"total(?:\s+amount)?(?:\s+due)?", r"invoice\s+total"],
    "bl_number": [r"b/?l\s+(?:no|number)\.?", r"bill\s+of\s+lading\s+(?:no|number)\.?"],
    "shipper": [r"shipper"],
    "consignee": [r"consignee"],
    "shipped_on_board_date": [r"shipped\s+on\s+board(?:\s+date)?", r"on\s+board\s+date"],
    "vessel": [r"vessel(?:\s+name)?"],
}


def _find(text: str, field: str) -> tuple[str | None, str | None, float]:
    for i, label in enumerate(LABELS.get(field, [])):
        m = re.search(rf"(?im)^\s*{label}\s*[:\-]\s*(.+?)\s*$", text)
        if m:
            # First synonym = exact label match -> higher confidence.
            return m.group(1).strip(), m.group(0).strip(), 0.95 if i == 0 else 0.85
    return None, None, 0.0


def _coerce(raw: str, typ: type, field: str):
    if typ is float:
        if field == "tolerance_pct":
            m = re.search(r"(\d+(?:\.\d+)?)\s*%", raw)
            return float(m.group(1)) if m else parse_amount(raw)
        return parse_amount(raw)
    if typ is int:
        m = re.search(r"\d+", raw)
        return int(m.group(0)) if m else None
    if typ.__name__ == "date":
        return parse_date(raw)
    return raw


class RuleExtractor:
    name = "rules"

    def extract(self, doc_id: str, text: str, doc_type: DocType) -> ExtractionResult:
        fields: dict[str, ExtractedField] = {}
        for field, typ in FIELD_SPEC.get(doc_type, {}).items():
            raw, src, conf = _find(text, field)
            value = _coerce(raw, typ, field) if raw else None
            if raw and value is None:
                conf = 0.3  # label found but value unparseable -> force human review
            if field == "currency" and value is None:
                # Fall back to the currency code next to an amount, e.g. "USD 250,000.00".
                m = re.search(r"\b(USD|EUR|GBP|SGD|INR|JPY|CNY|AED)\s?[\d,]+", text)
                if m:
                    value, src, conf = m.group(1), m.group(0), 0.7
            fields[field] = ExtractedField(name=field, value=value, confidence=conf if value is not None else 0.0, source=src)
        return ExtractionResult(doc_id=doc_id, doc_type=doc_type, extractor=self.name, fields=fields)
