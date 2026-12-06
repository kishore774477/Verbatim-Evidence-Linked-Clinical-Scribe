from fastapi.testclient import TestClient
from verbatim.server import create_app


def make_client():
    return TestClient(create_app(precompute=False))


def test_meta_lists_all_cases():
    client = make_client()
    r = client.get("/api/meta")
    assert r.status_code == 200
    body = r.json()
    assert len(body["cases"]) == 5
    assert body["default_threshold"] == 0.1


def test_case_endpoint_returns_transcript_and_note():
    client = make_client()
    r = client.get("/api/case/flu")
    assert r.status_code == 200
    body = r.json()
    assert len(body["utterances"]) > 0
    assert len(body["note"]) > 0
    assert all(s["supported"] for s in body["note"])


def test_case_endpoint_with_hallucinations_flags_them():
    client = make_client()
    r = client.get("/api/case/flu?n_hallucinations=3&seed=2")
    body = r.json()
    unsupported = [s for s in body["note"] if not s["supported"]]
    assert len(unsupported) == 3


def test_unknown_case_is_404():
    client = make_client()
    r = client.get("/api/case/doesnotexist")
    assert r.status_code == 404


def test_sweep_endpoint():
    client = make_client()
    r = client.get("/api/sweep")
    assert r.status_code == 200
    assert "best_threshold" in r.json()
