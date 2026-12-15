from pathlib import Path

import pytest

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


@pytest.fixture(autouse=True)
def _no_llm(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)


@pytest.fixture
def clean_docs():
    return {p.name: p.read_text() for p in sorted((SAMPLES / "clean").glob("*.txt"))}


@pytest.fixture
def discrepant_docs():
    return {p.name: p.read_text() for p in sorted((SAMPLES / "discrepant").glob("*.txt"))}
