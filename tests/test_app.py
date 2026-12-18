"""Core behaviour: memory must make the agent answer differently (before/after)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi.testclient import TestClient
from app.main import app
from app.memory import LocalMemory

client = TestClient(app)


def test_local_recall_ranks_relevant_fact_first():
    m = LocalMemory()
    m.retain("deal-1", "Priya Sharma objected that price is too high compared to LegacySuite")
    m.retain("deal-1", "The office has 40 desks and serves free coffee")
    hits = m.recall("deal-1", "What was Priya's pricing objection?")
    assert hits and "LegacySuite" in hits[0]["text"]


def test_compare_shows_memory_makes_difference():
    r = client.post("/api/deals/acme-retail/compare", json={"question": "What is this deal's biggest pricing objection?"})
    assert r.status_code == 200, r.text
    data = r.json()
    assert "LegacySuite" in data["with_memory"]["answer"] or any("LegacySuite" in h["text"] for h in data["with_memory"]["recalled"])
    assert "LegacySuite" not in data["without_memory"]["answer"]


def test_retain_new_interaction_then_recall_it():
    r = client.post("/api/deals/acme-retail/interactions", json={
        "kind": "Call notes", "when_label": "Today",
        "text": "CFO Marc approved budget after security review passed SOC2 check."})
    assert r.status_code == 200, r.text
    ask = client.post("/api/deals/acme-retail/ask", json={"question": "Did the CFO approve budget?", "use_memory": True})
    assert "CFO" in ask.json()["answer"] or any("CFO" in h["text"] for h in ask.json()["recalled"])


def test_brief_uses_remembered_stakeholders_and_objections():
    r = client.post("/api/deals/acme-retail/brief", json={})
    assert r.status_code == 200, r.text
    brief = r.json()["brief"].lower()
    assert "priya" in brief and "legacy" in brief


def test_health_reports_mode():
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"
