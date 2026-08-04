"""
LangGraph orchestration for the Multi-Agent AI System.

Pipeline (matches the architecture diagram in the project brief):

    User Request
        v
    Planner Agent
        v
    Research Agent
        v
    Coding Agent
        v
    Human Approval  <-- interrupts the graph; a human must approve
        v              the plan/code before the Reviewer/Report run
        v              (Mini Challenge #1: "Human approval before
        v               critical actions")
    Reviewer Agent
        v
    Report Generator
        v
    Final Response

The human-approval node uses LangGraph's `interrupt()` primitive with a
checkpointer, which pauses execution and returns control to the caller
(app.py / cli.py). The caller resumes the same run later with
`Command(resume=...)` -- no state is lost across the pause because the
checkpointer persists it against a `thread_id`.
"""

from __future__ import annotations

from typing import Optional

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.memory import MemorySaver

from memory.state import AgentState
from agents.planner import planner_node
from agents.researcher import research_node
from agents.coder import coder_node
from agents.reviewer import reviewer_node
from agents.reporter import report_node


def human_approval_node(state: AgentState) -> AgentState:
    """Pause the graph and hand the plan + generated code to a human.

    Whatever the caller passes to `Command(resume=...)` becomes the
    return value of `interrupt(...)` here.
    """
    decision = interrupt(
        {
            "type": "approval_request",
            "message": "Review the plan and generated code before the Reviewer/Report agents run.",
            "plan": state.get("plan", ""),
            "code": state.get("code", ""),
        }
    )

    if isinstance(decision, dict):
        approved = bool(decision.get("approved", False))
        feedback = decision.get("feedback", "")
    else:
        approved = bool(decision)
        feedback = ""

    return {
        "approval_status": "approved" if approved else "rejected",
        "approval_feedback": feedback,
        "history": [f"[Human Approval] {'approved' if approved else 'rejected'}: {feedback}"],
    }


def route_after_approval(state: AgentState) -> str:
    return "reviewer" if state.get("approval_status") == "approved" else END


def build_graph(require_approval: bool = True):
    """Compile the workflow graph.

    Set `require_approval=False` to run everything end-to-end without a
    pause (useful for the CLI / automated tests / autonomous scheduling --
    Mini Challenge #8).
    """
    graph = StateGraph(AgentState)

    graph.add_node("planner", planner_node)
    graph.add_node("researcher", research_node)
    graph.add_node("coder", coder_node)
    graph.add_node("reviewer", reviewer_node)
    graph.add_node("reporter", report_node)

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "researcher")
    graph.add_edge("researcher", "coder")

    if require_approval:
        graph.add_node("human_approval", human_approval_node)
        graph.add_edge("coder", "human_approval")
        graph.add_conditional_edges(
            "human_approval", route_after_approval, {"reviewer": "reviewer", END: END}
        )
    else:
        graph.add_edge("coder", "reviewer")

    graph.add_edge("reviewer", "reporter")
    graph.add_edge("reporter", END)

    checkpointer = MemorySaver()
    return graph.compile(checkpointer=checkpointer)


def run_sync(
    user_request: str,
    thread_id: str,
    require_approval: bool = False,
    approved: bool = True,
    approval_feedback: str = "",
):
    """Convenience helper for the CLI: run the whole graph in one call.

    If `require_approval` is True, auto-resumes with `approved` as the
    decision (useful for scripted/autonomous runs -- Mini Challenge #8).
    For an interactive human-in-the-loop flow, use `build_graph()` +
    `.invoke()` / `Command(resume=...)` directly, as app.py does.
    """
    app = build_graph(require_approval=require_approval)
    config = {"configurable": {"thread_id": thread_id}}
    result = app.invoke({"user_request": user_request, "thread_id": thread_id}, config=config)

    if require_approval and "__interrupt__" in result:
        result = app.invoke(
            Command(resume={"approved": approved, "feedback": approval_feedback}),
            config=config,
        )
    return result
