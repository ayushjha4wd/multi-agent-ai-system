"""
Exercises the full LangGraph workflow -- including the human-approval
interrupt/resume cycle -- with a fake, deterministic LLM so the tests
need no HUGGINGFACEHUB_API_TOKEN, no local model weights, and no
network access.

Each agent module does `from agents.base import call_llm`, which binds
the name into that module's own globals. So we monkeypatch `call_llm` on
each *agent* module (not on `agents.base`) to make sure every node picks
up the fake.
"""

from __future__ import annotations

import uuid

import pytest

import agents.planner as planner_mod
import agents.researcher as researcher_mod
import agents.coder as coder_mod
import agents.reviewer as reviewer_mod
import agents.reporter as reporter_mod

from workflows.graph import build_graph
from langgraph.types import Command

FAKE_CODE = (
    "```python\n"
    "def add(a, b):\n"
    "    \"\"\"Return the sum of two numbers.\"\"\"\n"
    "    return a + b\n\n"
    "if __name__ == '__main__':\n"
    "    print(add(2, 3))\n"
    "```\n"
    "Run it with `python solution.py`."
)


def fake_call_llm(system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
    if "Planner Agent" in system_prompt:
        return "1. Understand requirements\n2. Research approach\n3. Implement solution"
    if "Research Agent" in system_prompt:
        return "Key findings: use a simple function; no external deps needed. Source: (mocked)"
    if "Coding Agent" in system_prompt:
        return FAKE_CODE
    if "Reviewer Agent" in system_prompt:
        return "The code is correct and runs without errors.\nREVIEW_RESULT: PASS"
    if "Report Agent" in system_prompt:
        return "# Summary\nMocked end-to-end report.\n## Next Steps\nShip it."
    return "(unhandled fake prompt)"


@pytest.fixture(autouse=True)
def patch_llm(monkeypatch):
    for mod in (planner_mod, researcher_mod, coder_mod, reviewer_mod, reporter_mod):
        monkeypatch.setattr(mod, "call_llm", fake_call_llm)


def test_graph_pauses_for_approval_then_resumes_on_approve():
    app = build_graph(require_approval=True)
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    result = app.invoke({"user_request": "Build a spam email detector", "thread_id": thread_id}, config=config)

    assert "__interrupt__" in result, "graph should pause at the human_approval node"
    assert result["plan"].startswith("1.")
    assert "def add" in result["code"]

    final = app.invoke(Command(resume={"approved": True, "feedback": "looks good"}), config=config)

    assert final["approval_status"] == "approved"
    assert final["review_passed"] is True
    assert "Summary" in final["report"]


def test_graph_stops_when_rejected():
    app = build_graph(require_approval=True)
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    app.invoke({"user_request": "Build a spam email detector", "thread_id": thread_id}, config=config)
    final = app.invoke(Command(resume={"approved": False, "feedback": "not yet"}), config=config)

    assert final["approval_status"] == "rejected"
    assert "report" not in final or not final.get("report")


def test_graph_runs_end_to_end_without_approval_gate():
    app = build_graph(require_approval=False)
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    result = app.invoke({"user_request": "Build a spam email detector", "thread_id": thread_id}, config=config)

    assert "__interrupt__" not in result
    assert result["review_passed"] is True
    assert "Summary" in result["report"]
    assert "def add" in result["code_execution_log"] or "5" in result["code_execution_log"]
