"""
Reviewer Agent.

Responsibilities (per project brief):
  * Check quality
  * Detect errors
  * Suggest improvements

Demonstrates tool calling by actually *executing* the generated code
(tools/python_tool.py) and feeding real stdout/tracebacks into the
review prompt, rather than asking the LLM to guess whether the code runs.
"""

from __future__ import annotations

import re

from memory.state import AgentState
from agents.base import call_llm
from tools.python_tool import run_python

SYSTEM_PROMPT = """You are the Reviewer Agent in a multi-agent AI system.
You are given generated code and the output of actually executing it.
Review the code for correctness, efficiency, security, and style. List
concrete issues (if any) and concrete fixes. Then, on its own final line,
output exactly one of:
REVIEW_RESULT: PASS
REVIEW_RESULT: NEEDS_WORK
Use NEEDS_WORK only for real bugs/crashes, not minor style nits."""


def reviewer_node(state: AgentState) -> AgentState:
    code = state.get("extracted_code") or state.get("code", "")
    exec_log = run_python(code, timeout=10) if code else "(no code to execute)"

    user_prompt = (
        f"Generated code:\n```python\n{code}\n```\n\n"
        f"Execution output/log:\n{exec_log}"
    )
    review = call_llm(SYSTEM_PROMPT, user_prompt)

    passed = bool(re.search(r"REVIEW_RESULT:\s*PASS", review))

    return {
        "review": review,
        "review_passed": passed,
        "code_execution_log": exec_log,
        "history": [f"[Reviewer Agent]\n{review}\n\n(execution log)\n{exec_log}"],
    }
