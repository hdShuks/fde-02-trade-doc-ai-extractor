from __future__ import annotations

import uuid
from pathlib import Path

from .checks import check_presentation
from .classify import classify
from .extractors import Extractor, get_extractor
from .schemas import DocType, ExtractionResult, PresentationReport, Severity, Status

CONFIDENCE_THRESHOLD = 0.8


def read_document(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader  # optional dependency
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Install pypdf to read PDFs: pip install pypdf") from exc
        return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    return path.read_text(encoding="utf-8", errors="replace")


def extract_document(doc_id: str, text: str, extractor: Extractor | None = None) -> ExtractionResult:
    doc_type, _ = classify(text)
    return (extractor or get_extractor()).extract(doc_id, text, doc_type)


def process_presentation(docs: dict[str, str], extractor: Extractor | None = None,
                         presentation_id: str | None = None, threshold: float = CONFIDENCE_THRESHOLD) -> PresentationReport:
    extractor = extractor or get_extractor()
    results = [extract_document(doc_id, text, extractor) for doc_id, text in docs.items()]
    findings = check_presentation(results)
    low = {r.doc_id: r.low_confidence(threshold) for r in results if r.low_confidence(threshold)}
    missing_required = [r.doc_id for r in results if r.doc_type != DocType.unknown and
                        any(r.fields[n].value is None for n in ("lc_number",) if n in r.fields and r.doc_type == DocType.letter_of_credit)]
    if any(f.severity == Severity.discrepancy for f in findings):
        status = Status.discrepant
    elif low or missing_required or any(f.rule == "missing_document" for f in findings):
        status = Status.needs_review
    else:
        status = Status.clean
    return PresentationReport(presentation_id=presentation_id or uuid.uuid4().hex[:8], status=status,
                              findings=findings, documents=results, low_confidence_fields=low)


def process_folder(folder: str | Path, extractor: Extractor | None = None) -> PresentationReport:
    folder = Path(folder)
    docs = {p.name: read_document(p) for p in sorted(folder.iterdir()) if p.suffix.lower() in {".txt", ".pdf"}}
    return process_presentation(docs, extractor, presentation_id=folder.name)
