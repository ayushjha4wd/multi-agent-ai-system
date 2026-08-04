"""
Exercises the FastAPI backend (backend/main.py) end to end -- start a run,
hit the human-approval interrupt, approve it, and download the report --
using the same fake deterministic LLM as tests/test_workflow.py so no
Hugging Face token or network access is required.
"""

from __future__ import annotations

import pytest
from starlette.testclient import TestClient

import agents.planner as planner_mod
import agents.researcher as researcher_mod
import agents.coder as coder_mod
import agents.reviewer as reviewer_mod
import agents.reporter as reporter_mod

FAKE_CODE = (
    "```python\n"
    "def add(a, b):\n"
    "    return a + b\n\n"
    "print(add(2, 3))\n"
    "```\n"
    "Run it with `python solution.py`."
)


def fake_call_llm(system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
    if "Planner Agent" in system_prompt:
        return "1. Understand requirements\n2. Implement solution"
    if "Research Agent" in system_prompt:
        return "Findings: keep it simple."
    if "Coding Agent" in system_prompt:
        return FAKE_CODE
    if "Reviewer Agent" in system_prompt:
        return "Looks correct.\nREVIEW_RESULT: PASS"
    if "Report Agent" in system_prompt:
        return "# Summary\nMocked end-to-end report.\n## Next Steps\nShip it."
    return "(unhandled)"


@pytest.fixture(autouse=True)
def patch_llm(monkeypatch):
    for mod in (planner_mod, researcher_mod, coder_mod, reviewer_mod, reporter_mod):
        monkeypatch.setattr(mod, "call_llm", fake_call_llm)


@pytest.fixture()
def client():
    import backend.main as backend_main

    return TestClient(backend_main.app)


def test_run_lifecycle_via_api(client):
    r = client.post("/api/runs", json={"user_request": "Build a spam email detector"})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "awaiting_approval"
    assert "def add" in body["code"]
    thread_id = body["thread_id"]

    r2 = client.post(f"/api/runs/{thread_id}/approve", json={"approved": True, "feedback": "go"})
    assert r2.status_code == 200
    body2 = r2.json()
    assert body2["status"] == "completed"
    assert body2["review_passed"] is True
    assert "Summary" in body2["report"]

    r3 = client.get("/api/history")
    assert r3.status_code == 200
    assert any(s["user_request"] == "Build a spam email detector" for s in r3.json())

    r4 = client.get(f"/api/runs/{thread_id}/report.md")
    assert r4.status_code == 200
    assert "Summary" in r4.text

    r5 = client.get(f"/api/runs/{thread_id}/report.pdf")
    assert r5.status_code == 200
    assert r5.headers["content-type"] == "application/pdf"


def test_rejecting_a_run_stops_before_reviewer(client):
    r = client.post("/api/runs", json={"user_request": "Build a to-do app"})
    thread_id = r.json()["thread_id"]

    r2 = client.post(f"/api/runs/{thread_id}/approve", json={"approved": False, "feedback": "no"})
    assert r2.status_code == 200
    body = r2.json()
    assert body["status"] == "rejected"
    assert not body["report"]


def test_unknown_thread_returns_404(client):
    r = client.get("/api/runs/does-not-exist")
    assert r.status_code == 404
