"""python -m tradedoc.cli samples/discrepant"""
from __future__ import annotations

import sys

from .pipeline import process_folder


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: python -m tradedoc.cli <presentation-folder>")
        return 2
    report = process_folder(argv[0])
    print(f"Presentation {report.presentation_id}: {report.status.value}")
    for d in report.documents:
        print(f"  {d.doc_id}: {d.doc_type.value} via {d.extractor}")
    print("Findings:")
    for f in report.findings:
        print(f"  [{f.severity.value}] {f.rule}: {f.message}")
    if report.low_confidence_fields:
        print("Low-confidence fields (send to checker):", report.low_confidence_fields)
    print(report.note)
    return 1 if report.status.value == "discrepant" else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
