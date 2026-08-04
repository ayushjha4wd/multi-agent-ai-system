"""
Shared state schema passed between every node in the LangGraph workflow.

This is the "shared memory" referenced in Step 6 of the project brief:
instead of each agent working in isolation, every agent reads the fields
it needs from this dict and writes its own output back into it, so
downstream agents (e.g. the Coding Agent) can see what upstream agents
(e.g. the Research Agent) already found.
"""

from __future__ import annotations

from typing import Annotated, Any, List, Literal, Optional, TypedDict
import operator


class AgentState(TypedDict, total=False):
    # --- input -------------------------------------------------------
    user_request: str
    thread_id: str

    # --- planner output ------------------------------------------------
    plan: str
    subtasks: List[str]

    # --- research agent output -----------------------------------------
    research_notes: str
    sources: List[str]

    # --- coding agent output ---------------------------------------------
    code: str
    # `code` holds the full LLM response (prose + fenced ```python block);
    # `extracted_code` is just the code inside the fence, ready to execute.
    # This must be declared here -- LangGraph only carries schema fields
    # between nodes, so an ad-hoc/undeclared key would silently vanish.
    extracted_code: str
    code_execution_log: str

    # --- human approval gate -------------------------------------------
    approval_status: Literal["pending", "approved", "rejected"]
    approval_feedback: str

    # --- reviewer agent output -------------------------------------------
    review: str
    review_passed: bool

    # --- report agent output ----------------------------------------------
    report: str

    # --- shared / cross-cutting -------------------------------------------
    # `operator.add` lets every node append to the same running transcript
    # instead of overwriting it -- this is the "agents share context"
    # behaviour from Step 6 of the brief.
    history: Annotated[List[str], operator.add]
    error: Optional[str]
