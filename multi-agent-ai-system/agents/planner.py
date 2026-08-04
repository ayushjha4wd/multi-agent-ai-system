"""
Planner Agent.

Responsibilities (per project brief):
  * Understand the user's goal
  * Break the task into subtasks
  * Assign work to the other agents

It is the entry point of the graph -- everything downstream reads
`state["plan"]` / `state["subtasks"]` to stay grounded in the same
breakdown of the work.
"""

from __future__ import annotations

from memory.state import AgentState
from agents.base import call_llm

SYSTEM_PROMPT = """You are the Planner Agent in a multi-agent AI system.
Break the user's request into a short, concrete plan of 3-6 numbered
subtasks that a Research Agent, a Coding Agent, and a Reviewer Agent can
execute in sequence. Be specific about what each subtask should produce.
Keep it under 150 words. Output plain text, numbered list only -- no
preamble."""


def planner_node(state: AgentState) -> AgentState:
    plan = call_llm(SYSTEM_PROMPT, state["user_request"])
    subtasks = [
        line.strip() for line in plan.splitlines() if line.strip() and line.strip()[0].isdigit()
    ]
    return {
        "plan": plan,
        "subtasks": subtasks,
        "approval_status": "pending",
        "history": [f"[Planner]\n{plan}"],
    }
