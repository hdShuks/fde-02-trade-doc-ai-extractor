# Trade Document AI Extractor and LC Checker

> FDE portfolio project 2 of 7. Rapid prototyping: take a client brief and ship a working AI document-processing app in days, not quarters.

**Client (fictional):** Larkspur Bank, Trade Finance Operations. Read the [client brief](docs/client-brief.md).

**The problem:** checkers re-key 20 to 30 fields from every letter of credit (LC) presentation and compare them by eye. A first check takes 35 to 50 minutes and discrepancies are often found late, which costs fees and turns into payment disputes downstream.

**What this prototype does:** upload an LC, a commercial invoice and a bill of lading. The app classifies each document, extracts the key fields with a confidence score and the source text, and runs a first-pass check against the LC terms (amount and tolerance, currency, LC reference, beneficiary and applicant names, ports, latest shipment date, presentation deadline, goods description). Low-confidence fields and missing documents go to a human. The tool never approves a presentation by itself.

All companies, documents and figures are fictional.

## Demo

```bash
pip install -r requirements.txt
python -m tradedoc.cli samples/discrepant
```

```
Presentation discrepant: discrepant
Findings:
  [discrepancy] amount_exceeds_credit: Invoice total 268,000.00 exceeds LC amount 250,000.00 (+5% tolerance)
  [discrepancy] port_of_discharge: B/L port of discharge 'Port of Baltimore, USA' differs from LC 'Port Newark, USA'
  [discrepancy] late_shipment: Shipped on board 2026-12-03 is after latest shipment date 2026-11-30
  [warning] presentation_deadline: Documents must be presented by 2026-12-24 (21 days after shipment, not later than expiry)
First-pass check only. A trade checker must confirm before any decision.
```

Web UI and API:

```bash
uvicorn tradedoc.app:app --reload
# open http://localhost:8000, upload the three files from samples/clean or samples/discrepant
```

| Endpoint | Purpose |
|---|---|
| `POST /extract` | Extract fields from one document (JSON text) |
| `POST /presentations` | Extract and check a full presentation (JSON) |
| `POST /presentations/upload` | Same, as multipart file upload (used by the UI) |
| `GET /health` | Reports which extractor is active |

## Architecture

```mermaid
flowchart LR
    U[Upload: LC, invoice, B/L] --> C[Classifier]
    C --> X{Extractor}
    X -->|default| R[Rule extractor: labelled fields, offline]
    X -->|if ANTHROPIC_API_KEY and ANTHROPIC_MODEL set| L[LLM extractor: tool-use JSON schema]
    L -->|any error| R
    L -.->|redact account numbers first| L
    R --> V[UCP 600-style checks]
    L --> V
    V --> S{Status}
    S --> S1[clean_first_pass]
    S --> S2[discrepant]
    S --> S3[needs_human_review]
```

**Design choices an FDE would defend in the client meeting**
- **Runs with no external model.** The brief says data may not leave the bank without approval, so the rule extractor is the default and the LLM path is opt-in through environment variables.
- **Redaction before any model call.** Account numbers, IBANs, card-like numbers and emails are masked first (`tradedoc/redact.py`).
- **Structured output, not free text.** The LLM path forces a JSON tool schema generated from the same field spec the rules use, so both extractors are swappable and testable.
- **Every field is explainable.** Value, confidence and the source snippet are returned so a checker can confirm in seconds.
- **Humans decide.** Status is at best `clean_first_pass`, never "approved".

## Project layout

```
tradedoc/
  classify.py        keyword document classifier
  extractors/        rules.py (default), llm.py (opt-in), base.py (selection + fallback)
  checks.py          first-pass LC discrepancy rules
  pipeline.py        classify -> extract -> check -> status
  redact.py          PII and account-number masking
  app.py, static/    FastAPI service and single-page UI
samples/             clean and discrepant fictional presentations
tests/               18 tests, including a mocked LLM and an LLM-failure fallback
```

## Tests

```bash
pytest -q
```

## Using a model

```bash
export ANTHROPIC_API_KEY=...      # your key, never commit it
export ANTHROPIC_MODEL=...        # the model id your organization has approved
```

The extractor calls the Messages API over HTTP with a forced tool call. If the call fails or returns something unusable, the rule extractor takes over and the result says which extractor produced it.

## What I would do next with the client
1. Label 200 real presentations with checkers and measure field-level accuracy per extractor (see Project 6, the eval harness).
2. Add packing list and insurance certificate types.
3. Feed confirmed discrepancies into the payment exceptions workflow (Project 5).

## Part of a 7-project FDE portfolio
Discovery (1) found that trade-finance evidence is a cause of payment breaks. This prototype addresses that. See the portfolio table in Project 1.
