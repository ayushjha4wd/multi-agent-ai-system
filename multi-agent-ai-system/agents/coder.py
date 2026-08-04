"""
Coding Agent.

Responsibilities (per project brief):
  * Generate code
  * Improve code
  * Debug code

Reads the Planner's plan and the Research Agent's notes from shared state
so the code it writes matches what was actually researched (Step 6:
shared memory).
"""

from __future__ import annotations

from memory.state import AgentState
from agents.base import call_llm

SYSTEM_PROMPT = """You are the Coding Agent in a multi-agent AI system.
Using the plan and research notes provided, write production-ready Python
code with comments that fulfils the user's request. Output a single
fenced ```python code block, followed (outside the fence) by 1-2 sentences
explaining how to run it. Prefer the standard library plus widely-used
packages (numpy, pandas, scikit-learn, fastapi, etc.) over obscure ones."""


def coder_node(state: AgentState) -> AgentState:
    user_prompt = (
        f"User request: {state['user_request']}\n\n"
        f"Plan:\n{state.get('plan', '')}\n\n"
        f"Research notes:\n{state.get('research_notes', '')}"
    )
    raw = call_llm(SYSTEM_PROMPT, user_prompt, temperature=0.1)
    code = _extract_code(raw)

    return {
        "code": raw,
        "history": [f"[Coding Agent]\n{raw}"],
        "extracted_code": code,
    }


def _extract_code(text: str) -> str:
    if "```python" in text:
        return text.split("```python", 1)[1].split("```", 1)[0].strip()
    if "```" in text:
        parts = text.split("```")
        if len(parts) >= 2:
            return parts[1].strip()
    return text.strip()
