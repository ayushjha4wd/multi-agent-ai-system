#!/usr/bin/env python3
"""
Terminal entry point -- run the full multi-agent workflow without
Streamlit. Handy for quick testing / CI / autonomous scheduling
(Mini Challenge #8: pair this with cron or the included
workflows/schedule_example.py).

Usage:
    python cli.py "Build a spam email detector"
    python cli.py "Build a spam email detector" --no-approval
"""

from __future__ import annotations

import argparse
import sys
import uuid

from dotenv import load_dotenv

load_dotenv()

from workflows.graph import build_graph
from langgraph.types import Command
from memory.sql_memory import save_session


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the multi-agent workflow from the terminal.")
    parser.add_argument("request", help="The task/request to hand to the agent team.")
    parser.add_argument(
        "--no-approval",
        action="store_true",
        help="Skip the human-approval gate and run start to finish automatically.",
    )
    args = parser.parse_args()

    require_approval = not args.no_approval
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    app = build_graph(require_approval=require_approval)

    print(f"\n=== Running multi-agent workflow (thread {thread_id[:8]}) ===\n")
    result = app.invoke({"user_request": args.request, "thread_id": thread_id}, config=config)

    if require_approval and "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        print("--- PLAN ---\n" + payload["plan"])
        print("\n--- GENERATED CODE ---\n" + payload["code"])
        answer = input("\nApprove and continue? [y/N] ").strip().lower()
        result = app.invoke(
            Command(resume={"approved": answer == "y", "feedback": ""}), config=config
        )

    if result.get("approval_status") == "rejected":
        print("\nRun stopped: plan/code was not approved.")
        return 1

    print("\n=== FINAL REPORT ===\n")
    print(result.get("report", "(no report produced)"))

    session_id = save_session({**result, "thread_id": thread_id})
    print(f"\n(session saved to memory/sessions.db as {session_id})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
