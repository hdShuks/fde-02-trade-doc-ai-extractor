from __future__ import annotations

from .schemas import DocType

_SIGNALS = {
    DocType.letter_of_credit: ["documentary credit", "letter of credit", "issuing bank", "latest date of shipment", "ucp"],
    DocType.commercial_invoice: ["commercial invoice", "invoice no", "invoice number", "total amount", "unit price"],
    DocType.bill_of_lading: ["bill of lading", "shipped on board", "port of loading", "vessel", "consignee", "notify party"],
}


def classify(text: str) -> tuple[DocType, float]:
    """Keyword classifier. Returns the doc type and a 0-1 confidence."""
    low = text.lower()
    scores = {t: sum(s in low for s in sig) for t, sig in _SIGNALS.items()}
    best = max(scores, key=scores.get)
    total = sum(scores.values())
    if scores[best] == 0:
        return DocType.unknown, 0.0
    # Titles are the strongest signal.
    head = low[:200]
    for t, title in [(DocType.letter_of_credit, "documentary credit"), (DocType.commercial_invoice, "commercial invoice"),
                     (DocType.bill_of_lading, "bill of lading")]:
        if title in head:
            return t, min(1.0, 0.7 + 0.3 * scores[t] / len(_SIGNALS[t]))
    return best, round(scores[best] / total, 2)
