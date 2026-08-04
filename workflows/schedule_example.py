"""
Example of autonomous scheduling of recurring tasks (Mini Challenge #8).

This is intentionally simple: it runs the full graph on a fixed interval
with the human-approval gate turned off (`require_approval=False`), since
nobody is around to click "Approve" on a schedule. Point it at a fixed
task, or extend it to pull the next task from a queue/table.

Run it with:  python workflows/schedule_example.py
Stop with Ctrl+C.

For production use, prefer your platform's own scheduler (cron, a
Kubernetes CronJob, Render/Railway cron jobs) invoking `cli.py --no-approval`
directly, rather than keeping a long-lived Python process alive.
"""

from __future__ import annotations

import time
import uuid

from dotenv import load_dotenv

load_dotenv()

from workflows.graph import run_sync
from memory.sql_memory import save_session

RECURRING_TASK = "Summarize the latest best practices for securing a FastAPI backend."
INTERVAL_SECONDS = 60 * 60 * 24  # once a day


def run_once() -> None:
    thread_id = str(uuid.uuid4())
    result = run_sync(RECURRING_TASK, thread_id=thread_id, require_approval=False)
    session_id = save_session({**result, "thread_id": thread_id})
    print(f"[scheduled run] saved session {session_id}")


if __name__ == "__main__":
    print(f"Autonomous scheduler started -- running every {INTERVAL_SECONDS}s. Ctrl+C to stop.")
    while True:
        run_once()
        time.sleep(INTERVAL_SECONDS)
