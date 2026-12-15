"""FastAPI service: upload a presentation, get extraction plus first-pass checks."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from . import __version__
from .extractors import get_extractor
from .pipeline import extract_document, process_presentation
from .schemas import ExtractionResult, PresentationReport

app = FastAPI(title="Larkspur Trade Document Checker (demo)", version=__version__)
MAX_BYTES = 2_000_000


class TextDoc(BaseModel):
    doc_id: str
    text: str


class PresentationIn(BaseModel):
    presentation_id: str | None = None
    documents: list[TextDoc]


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "extractor": get_extractor().name}


@app.post("/extract", response_model=ExtractionResult)
def extract(doc: TextDoc) -> ExtractionResult:
    return extract_document(doc.doc_id, doc.text)


@app.post("/presentations", response_model=PresentationReport)
def check(p: PresentationIn) -> PresentationReport:
    if not p.documents:
        raise HTTPException(422, "at least one document is required")
    return process_presentation({d.doc_id: d.text for d in p.documents}, presentation_id=p.presentation_id)


@app.post("/presentations/upload", response_model=PresentationReport)
async def upload(files: list[UploadFile] = File(...)) -> PresentationReport:
    docs = {}
    for f in files:
        data = await f.read()
        if len(data) > MAX_BYTES:
            raise HTTPException(413, f"{f.filename} is larger than {MAX_BYTES} bytes")
        if not (f.filename or "").lower().endswith(".txt"):
            raise HTTPException(415, "this demo accepts .txt uploads; use the CLI for PDFs")
        docs[f.filename] = data.decode("utf-8", errors="replace")
    return process_presentation(docs)


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (Path(__file__).parent / "static" / "index.html").read_text()
