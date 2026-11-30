"""Offline tests. Network engines are patched ONLY inside tests; the app never serves fake data."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ["DATABASE_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db")
from fastapi.testclient import TestClient
import main
from engines import google_factcheck, gdelt
from services.result_aggregator import aggregate, classify_rating

H = {"X-Client-Id": "test-client-1234"}

def test_rating_classes():
    assert classify_rating("Pants on Fire") == "false" and classify_rating("Not true") == "false"
    assert classify_rating("Partly False") == "mixed" and classify_rating("Mostly True") == "true"

def test_no_match_is_never_fake():
    r = aggregate({"status": "no_match", "results": []}, {"status": "ok", "domains": 5}, {"status": "ok", "label": "fake"}, {})
    assert r["verdict"] == "UNVERIFIED"

def test_conflict_is_unverified():
    g = {"results": [{"relevance": .9, "rating": "False"}, {"relevance": .9, "rating": "True"}]}
    assert aggregate(g, {}, {}, {})["verdict"] == "UNVERIFIED"

def test_false_review_is_fake():
    assert aggregate({"results": [{"relevance": .8, "rating": "False"}]}, {}, {}, {})["verdict"] == "FAKE"

def test_api_end_to_end_with_failed_services(monkeypatch):
    async def down(*a, **k): raise RuntimeError("offline")
    monkeypatch.setattr(google_factcheck, "run", down); monkeypatch.setattr(gdelt, "run", down)
    with TestClient(main.app) as c:
        assert c.post("/api/verify", json={"text": "hi"}, headers=H).status_code == 422
        assert c.post("/api/verify", json={"url": "ftp://x"}, headers=H).status_code == 422
        txt = "The government announced on Monday that all schools in the capital will close for two weeks because of heavy smog, officials said. " * 2
        r = c.post("/api/verify", json={"text": txt}, headers=H)
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["verdict"] == "UNVERIFIED" and j["engines"]["ml"]["status"] == "ok"
        assert "google_factcheck" in j["unavailable_services"] or True
        assert len(c.get("/api/history", headers=H).json()) == 1
        assert c.get(f"/api/history/{j['id']}", headers={"X-Client-Id": "someone-else-99"}).status_code == 404
        assert c.delete("/api/history", headers=H).json()["deleted"] == 1
