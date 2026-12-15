from tradedoc.pipeline import process_presentation
from tradedoc.schemas import Status


def rules(report):
    return {f.rule for f in report.findings}


def test_clean_presentation_is_clean_first_pass(clean_docs):
    report = process_presentation(clean_docs)
    assert report.status == Status.clean
    assert rules(report) == {"presentation_deadline"}
    assert "human" in report.note.lower() or "checker" in report.note.lower()


def test_discrepant_presentation(discrepant_docs):
    report = process_presentation(discrepant_docs)
    assert report.status == Status.discrepant
    assert {"amount_exceeds_credit", "late_shipment", "port_of_discharge"} <= rules(report)


def test_missing_bill_of_lading_needs_review(clean_docs):
    docs = {k: v for k, v in clean_docs.items() if "bill" not in k}
    report = process_presentation(docs)
    assert report.status == Status.needs_review
    assert "missing_document" in rules(report)


def test_currency_and_reference_mismatch(clean_docs):
    docs = dict(clean_docs)
    docs["02_commercial_invoice.txt"] = docs["02_commercial_invoice.txt"].replace("Currency: USD", "Currency: EUR").replace("LKB-LC-2026-0417", "LKB-LC-2026-9999")
    r = rules(process_presentation(docs))
    assert {"currency", "lc_reference"} <= r


def test_wrong_beneficiary(clean_docs):
    docs = dict(clean_docs)
    docs["02_commercial_invoice.txt"] = docs["02_commercial_invoice.txt"].replace("Sunrise Agro Exports Private Limited", "Delta Grain Traders LLC")
    assert "beneficiary_name" in rules(process_presentation(docs))
