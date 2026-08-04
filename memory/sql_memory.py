"""
Long-term / persistent memory for the multi-agent system, backed by SQLite.

Every completed run of the workflow is logged here so that:
  * the Streamlit sidebar can show a history of past requests,
  * the Report Agent (or a user) can query past sessions with SQL
    (Mini Challenge #3: "SQL database querying"),
  * a lightweight form of "long-term memory for user preferences"
    (Mini Challenge #7) can be layered on top by tagging sessions
    with a user_id and re-reading their history before planning.

This intentionally uses plain sqlite3 (no ORM) so the project has zero
extra infra to stand up -- the DB file is created next to this module
the first time it's used.
"""

from __future__ import annotations

import json
import os
import sqlite3
import time
import uuid
from contextlib import contextmanager
from typing import Any, Dict, List, Optional

DB_PATH = os.environ.get(
    "MULTI_AGENT_DB_PATH",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "sessions.db"),
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id              TEXT PRIMARY KEY,
    thread_id       TEXT,
    user_id         TEXT,
    created_at      REAL,
    user_request    TEXT,
    plan            TEXT,
    research_notes  TEXT,
    code            TEXT,
    review          TEXT,
    report          TEXT,
    approval_status TEXT,
    metadata_json   TEXT
);

CREATE TABLE IF NOT EXISTS user_preferences (
    user_id     TEXT PRIMARY KEY,
    preferences_json TEXT,
    updated_at  REAL
);
"""


@contextmanager
def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(_SCHEMA)
        yield conn
        conn.commit()
    finally:
        conn.close()


def save_session(state: Dict[str, Any], user_id: str = "default") -> str:
    """Persist a finished (or in-progress) run. Returns the session id."""
    session_id = state.get("_session_id") or str(uuid.uuid4())
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO sessions
                (id, thread_id, user_id, created_at, user_request, plan,
                 research_notes, code, review, report, approval_status, metadata_json)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET
                plan=excluded.plan,
                research_notes=excluded.research_notes,
                code=excluded.code,
                review=excluded.review,
                report=excluded.report,
                approval_status=excluded.approval_status,
                metadata_json=excluded.metadata_json
            """,
            (
                session_id,
                state.get("thread_id", ""),
                user_id,
                time.time(),
                state.get("user_request", ""),
                state.get("plan", ""),
                state.get("research_notes", ""),
                state.get("code", ""),
                state.get("review", ""),
                state.get("report", ""),
                state.get("approval_status", "pending"),
                json.dumps({"sources": state.get("sources", [])}),
            ),
        )
    return session_id


def list_sessions(user_id: Optional[str] = None, limit: int = 25) -> List[Dict[str, Any]]:
    with _connect() as conn:
        if user_id:
            rows = conn.execute(
                "SELECT * FROM sessions WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM sessions ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(row) for row in rows]


def get_session(session_id: str) -> Optional[Dict[str, Any]]:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        return dict(row) if row else None


def run_sql(query: str) -> List[Dict[str, Any]]:
    """Read-only ad-hoc SQL querying tool over the sessions table.

    Only SELECT statements are allowed -- this is exposed to the agents /
    UI as a tool, so we refuse anything that could mutate the database.
    """
    stripped = query.strip().lower()
    if not stripped.startswith("select"):
        raise ValueError("Only SELECT queries are allowed via run_sql().")
    with _connect() as conn:
        rows = conn.execute(query).fetchall()
        return [dict(row) for row in rows]


def save_user_preferences(user_id: str, preferences: Dict[str, Any]) -> None:
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO user_preferences (user_id, preferences_json, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                preferences_json = excluded.preferences_json,
                updated_at = excluded.updated_at
            """,
            (user_id, json.dumps(preferences), time.time()),
        )


def load_user_preferences(user_id: str) -> Dict[str, Any]:
    with _connect() as conn:
        row = conn.execute(
            "SELECT preferences_json FROM user_preferences WHERE user_id = ?", (user_id,)
        ).fetchone()
        return json.loads(row["preferences_json"]) if row else {}
