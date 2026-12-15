"""Shared value parsers used by every extractor."""
from __future__ import annotations

import re
from datetime import date, datetime

_DATE_FORMATS = ["%Y-%m-%d", "%d %B %Y", "%d %b %Y", "%B %d, %Y", "%b %d, %Y", "%d/%m/%Y", "%d.%m.%Y", "%y%m%d"]


def parse_date(raw: str | None) -> date | None:
    if not raw:
        return None
    raw = raw.strip().rstrip(".")
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def parse_amount(raw: str | None) -> float | None:
    if raw is None:
        return None
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(raw))
    if not m:
        return None
    return float(m.group(0).replace(",", ""))


def normalize_name(name: str | None) -> str:
    if not name:
        return ""
    s = re.sub(r"[^a-z0-9 ]", " ", name.lower())
    for suffix in [" limited", " ltd", " llc", " inc", " co", " corporation", " corp", " pte", " pvt", " private", " gmbh", " plc"]:
        s = s.replace(suffix, " ")
    return " ".join(s.split())


def token_similarity(a: str | None, b: str | None) -> float:
    ta, tb = set(normalize_name(a).split()), set(normalize_name(b).split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)
