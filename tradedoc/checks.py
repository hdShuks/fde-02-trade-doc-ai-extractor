"""First-pass LC compliance checks, inspired by common UCP 600 examination practice.

These checks flag likely discrepancies for a human checker. They are not legal advice
and do not replace a trade documents examiner.
"""
from __future__ import annotations

from datetime import timedelta

from .parsing import normalize_name, token_similarity
from .schemas import DocType, ExtractionResult, Finding, Severity

DEFAULT_PRESENTATION_DAYS = 21  # UCP 600 art. 14(c) default when the LC is silent
NAME_MATCH_THRESHOLD = 0.6
GOODS_MATCH_THRESHOLD = 0.5


def _f(rule: str, msg: str, docs: list[str], sev: Severity = Severity.discrepancy) -> Finding:
    return Finding(rule=rule, severity=sev, message=msg, documents=docs)


def check_presentation(docs: list[ExtractionResult]) -> list[Finding]:
    by_type = {d.doc_type: d for d in docs}
    lc = by_type.get(DocType.letter_of_credit)
    inv = by_type.get(DocType.commercial_invoice)
    bl = by_type.get(DocType.bill_of_lading)
    findings: list[Finding] = []

    for required, label in [(lc, "letter of credit"), (inv, "commercial invoice"), (bl, "bill of lading")]:
        if required is None:
            findings.append(_f("missing_document", f"No {label} found in the presentation", [], Severity.warning))
    if lc is None:
        return findings

    lc_no = lc.get("lc_number")
    for d in (inv, bl):
        if d and d.get("lc_number") and lc_no and d.get("lc_number").replace(" ", "") != lc_no.replace(" ", ""):
            findings.append(_f("lc_reference", f"{d.doc_id} quotes LC {d.get('lc_number')} but the credit is {lc_no}", [d.doc_id, lc.doc_id]))

    if inv:
        if inv.get("currency") and lc.get("currency") and inv.get("currency") != lc.get("currency"):
            findings.append(_f("currency", f"Invoice currency {inv.get('currency')} differs from LC currency {lc.get('currency')}", [inv.doc_id, lc.doc_id]))
        amt, lc_amt = inv.get("total_amount"), lc.get("amount")
        if amt is not None and lc_amt is not None:
            tol = (lc.get("tolerance_pct") or 0) / 100
            if amt > lc_amt * (1 + tol) + 1e-6:
                findings.append(_f("amount_exceeds_credit", f"Invoice total {amt:,.2f} exceeds LC amount {lc_amt:,.2f} (+{tol:.0%} tolerance)", [inv.doc_id, lc.doc_id]))
        if inv.get("seller") and lc.get("beneficiary") and token_similarity(inv.get("seller"), lc.get("beneficiary")) < NAME_MATCH_THRESHOLD:
            findings.append(_f("beneficiary_name", f"Invoice issuer '{inv.get('seller')}' does not match beneficiary '{lc.get('beneficiary')}'", [inv.doc_id, lc.doc_id]))
        if inv.get("buyer") and lc.get("applicant") and token_similarity(inv.get("buyer"), lc.get("applicant")) < NAME_MATCH_THRESHOLD:
            findings.append(_f("applicant_name", f"Invoice buyer '{inv.get('buyer')}' does not match applicant '{lc.get('applicant')}'", [inv.doc_id, lc.doc_id]))
        if inv.get("goods_description") and lc.get("goods_description") and token_similarity(inv.get("goods_description"), lc.get("goods_description")) < GOODS_MATCH_THRESHOLD:
            findings.append(_f("goods_description", "Invoice goods description does not correspond with the LC (UCP 600 art. 18(c))", [inv.doc_id, lc.doc_id]))

    if bl:
        for field in ("port_of_loading", "port_of_discharge"):
            a, b = normalize_name(bl.get(field)), normalize_name(lc.get(field))
            if a and b and a != b and a not in b and b not in a:
                findings.append(_f(field, f"B/L {field.replace('_', ' ')} '{bl.get(field)}' differs from LC '{lc.get(field)}'", [bl.doc_id, lc.doc_id]))
        sob, latest = bl.get("shipped_on_board_date"), lc.get("latest_shipment_date")
        if sob and latest and sob > latest:
            findings.append(_f("late_shipment", f"Shipped on board {sob} is after latest shipment date {latest}", [bl.doc_id, lc.doc_id]))
        if sob:
            days = lc.get("presentation_days") or DEFAULT_PRESENTATION_DAYS
            deadline = sob + timedelta(days=days)
            expiry = lc.get("expiry_date")
            if expiry and expiry < deadline:
                deadline = expiry
            findings.append(_f("presentation_deadline", f"Documents must be presented by {deadline} ({days} days after shipment, not later than expiry)", [bl.doc_id], Severity.warning))
    return findings
