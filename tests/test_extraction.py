from datetime import date

from tradedoc.classify import classify
from tradedoc.extractors.rules import RuleExtractor
from tradedoc.redact import redact
from tradedoc.schemas import DocType


def test_classifies_each_sample(clean_docs):
    types = [classify(t)[0] for t in clean_docs.values()]
    assert types == [DocType.letter_of_credit, DocType.commercial_invoice, DocType.bill_of_lading]


def test_unknown_document():
    assert classify("hello world")[0] == DocType.unknown


def test_lc_fields(clean_docs):
    r = RuleExtractor().extract("lc", clean_docs["01_letter_of_credit.txt"], DocType.letter_of_credit)
    assert r.get("lc_number") == "LKB-LC-2026-0417"
    assert r.get("amount") == 250000.0
    assert r.get("tolerance_pct") == 5.0
    assert r.get("latest_shipment_date") == date(2026, 11, 30)
    assert r.get("presentation_days") == 21
    assert r.fields["amount"].source.startswith("Amount")


def test_bl_fields(clean_docs):
    r = RuleExtractor().extract("bl", clean_docs["03_bill_of_lading.txt"], DocType.bill_of_lading)
    assert r.get("shipped_on_board_date") == date(2026, 11, 20)
    assert r.get("port_of_loading") == "Mundra, India"


def test_unparseable_value_is_low_confidence():
    r = RuleExtractor().extract("x", "COMMERCIAL INVOICE\nInvoice Date: sometime soon\n", DocType.commercial_invoice)
    assert r.fields["invoice_date"].value is None


def test_redaction_masks_account_numbers():
    out = redact("Beneficiary Account Number: 0042 7781 9930 1145 email ops@example.com IBAN GB82 WEST 1234 5698 7654 32")
    assert "0042" not in out and "ops@example.com" not in out and "GB82" not in out
