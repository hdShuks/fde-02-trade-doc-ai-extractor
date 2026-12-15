from fastapi.testclient import TestClient

from tradedoc.app import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok", "extractor": "rules"}


def test_presentation_endpoint(discrepant_docs):
    body = {"documents": [{"doc_id": k, "text": v} for k, v in discrepant_docs.items()]}
    r = client.post("/presentations", json=body)
    assert r.status_code == 200
    assert r.json()["status"] == "discrepant"


def test_upload_endpoint(clean_docs):
    files = [("files", (k, v.encode(), "text/plain")) for k, v in clean_docs.items()]
    r = client.post("/presentations/upload", files=files)
    assert r.status_code == 200 and r.json()["status"] == "clean_first_pass"


def test_upload_rejects_non_text():
    r = client.post("/presentations/upload", files=[("files", ("a.exe", b"x", "application/octet-stream"))])
    assert r.status_code == 415


def test_index_page():
    assert "Trade Document Checker" in client.get("/").text
