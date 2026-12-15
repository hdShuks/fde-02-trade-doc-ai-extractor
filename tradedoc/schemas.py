from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class DocType(str, Enum):
    letter_of_credit = "letter_of_credit"
    commercial_invoice = "commercial_invoice"
    bill_of_lading = "bill_of_lading"
    unknown = "unknown"


class ExtractedField(BaseModel):
    name: str
    value: Any = None
    confidence: float = Field(0.0, ge=0, le=1)
    source: str | None = Field(None, description="Text snippet the value was read from")


class ExtractionResult(BaseModel):
    doc_id: str
    doc_type: DocType
    extractor: str
    fields: dict[str, ExtractedField] = {}

    def get(self, name: str) -> Any:
        f = self.fields.get(name)
        return f.value if f else None

    def low_confidence(self, threshold: float) -> list[str]:
        return [n for n, f in self.fields.items() if f.value is not None and f.confidence < threshold]


class Severity(str, Enum):
    discrepancy = "discrepancy"
    warning = "warning"


class Finding(BaseModel):
    rule: str
    severity: Severity
    message: str
    documents: list[str]


class Status(str, Enum):
    clean = "clean_first_pass"         # no findings, still needs human sign-off
    discrepant = "discrepant"
    needs_review = "needs_human_review"  # missing docs or low-confidence fields


class PresentationReport(BaseModel):
    presentation_id: str
    status: Status
    findings: list[Finding]
    documents: list[ExtractionResult]
    low_confidence_fields: dict[str, list[str]] = {}
    note: str = "First-pass check only. A trade checker must confirm before any decision."


# Fields expected per document type, with type hints used for parsing.
FIELD_SPEC: dict[DocType, dict[str, type]] = {
    DocType.letter_of_credit: {
        "lc_number": str, "applicant": str, "beneficiary": str, "currency": str,
        "amount": float, "tolerance_pct": float, "expiry_date": date,
        "latest_shipment_date": date, "port_of_loading": str, "port_of_discharge": str,
        "goods_description": str, "presentation_days": int,
    },
    DocType.commercial_invoice: {
        "invoice_number": str, "invoice_date": date, "seller": str, "buyer": str,
        "lc_number": str, "currency": str, "total_amount": float, "goods_description": str,
    },
    DocType.bill_of_lading: {
        "bl_number": str, "shipper": str, "consignee": str, "port_of_loading": str,
        "port_of_discharge": str, "shipped_on_board_date": date, "vessel": str,
        "goods_description": str, "lc_number": str,
    },
}
