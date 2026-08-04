"""
Report Agent.

Responsibilities (per project brief):
  * Combine outputs
  * Create final report
  * Generate summary

This is the last node before the graph ends -- it produces the
"Final Response" from the architecture diagram, and (optionally)
fires Slack/email notifications (Mini Challenge #6).
"""

from __future__ import annotations

from memory.state import AgentState
from agents.base import call_llm
from tools.notify import notify_slack, notify_email

SYSTEM_PROMPT = """You are the Report Agent in a multi-agent AI system.
Combine the plan, research notes, generated code, and review into a
single polished Markdown report with these sections:
# Summary
## Plan
## Research Findings
## Solution (Code)
## Review Notes
## Next Steps
Keep code fenced in ```python blocks. Be concise but complete."""


def report_node(state: AgentState) -> AgentState:
    user_prompt = (
        f"User request: {state['user_request']}\n\n"
        f"Plan:\n{state.get('plan', '')}\n\n"
        f"Research notes:\n{state.get('research_notes', '')}\n\n"
        f"Generated code:\n{state.get('code', '')}\n\n"
        f"Review:\n{state.get('review', '')}"
    )
    report = call_llm(SYSTEM_PROMPT, user_prompt)

    import os

    notify_log = []
    if os.environ.get("SLACK_WEBHOOK_URL"):
        notify_log.append(notify_slack(f"Multi-agent run complete: {state['user_request'][:120]}"))
    if os.environ.get("SMTP_HOST"):
        notify_log.append(notify_email("Multi-agent run complete", report))

    return {
        "report": report,
        "history": [f"[Report Agent]\n{report}"] + ([" | ".join(notify_log)] if notify_log else []),
    }
