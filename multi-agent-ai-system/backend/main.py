"""
FastAPI backend for the Multi-Agent AI System.

Exposes the LangGraph workflow (agents + human-approval interrupt) as a
small REST API that the React frontend (see ../frontend) talks to.

Run with:
    uvicorn backend.main:app --reload --port 8000
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

load_dotenv()

# Allow `uvicorn backend.main:app` to be run from the project root while
# still resolving the sibling agents/tools/memory/workflows packages.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from langgraph.types import Command
from workflows.graph import build_graph
from agents.base import LLMNotConfiguredError
from memory.sql_memory import save_session, list_sessions
from tools.pdf_tool import report_to_pdf

app = FastAPI(title="Multi-Agent AI System API")

_origins = [
    o.strip()
    for o in os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173").split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# One compiled graph, shared across requests. LangGraph's MemorySaver
# checkpointer keeps each run's state keyed by thread_id, so concurrent
# runs from different browser tabs don't collide.
GRAPH_APP = build_graph(require_approval=True)


class RunRequest(BaseModel):
    user_request: str


class ApprovalRequest(BaseModel):
    approved: bool
    feedback: str = ""


class RunStateResponse(BaseModel):
    thread_id: str
    status: str  # "awaiting_approval" | "rejected" | "completed"
    user_request: str = ""
    plan: str = ""
    research_notes: str = ""
    code: str = ""
    approval_status: str = ""
    review: str = ""
    review_passed: Optional[bool] = None
    code_execution_log: str = ""
    report: str = ""


def _to_response(thread_id: str, state: Dict[str, Any]) -> RunStateResponse:
    if "__interrupt__" in state:
        status = "awaiting_approval"
    elif state.get("approval_status") == "rejected":
        status = "rejected"
    elif state.get("report"):
        status = "completed"
    else:
        status = "running"

    return RunStateResponse(
        thread_id=thread_id,
        status=status,
        user_request=state.get("user_request", ""),
        plan=state.get("plan", ""),
        research_notes=state.get("research_notes", ""),
        code=state.get("code", ""),
        approval_status=state.get("approval_status", "pending"),
        review=state.get("review", ""),
        review_passed=state.get("review_passed"),
        code_execution_log=state.get("code_execution_log", ""),
        report=state.get("report", ""),
    )


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/api/runs", response_model=RunStateResponse)
def start_run(payload: RunRequest) -> RunStateResponse:
    import uuid

    if not payload.user_request.strip():
        raise HTTPException(400, "user_request must not be empty")

    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    try:
        result = GRAPH_APP.invoke(
            {"user_request": payload.user_request, "thread_id": thread_id}, config=config
        )
    except LLMNotConfiguredError as exc:
        raise HTTPException(500, str(exc)) from exc

    response = _to_response(thread_id, result)
    if response.status == "completed":
        save_session({**result, "thread_id": thread_id})
    return response


@app.post("/api/runs/{thread_id}/approve", response_model=RunStateResponse)
def approve_run(thread_id: str, payload: ApprovalRequest) -> RunStateResponse:
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = GRAPH_APP.get_state(config)
    if not snapshot.values:
        raise HTTPException(404, f"No run found for thread_id {thread_id}")

    try:
        result = GRAPH_APP.invoke(
            Command(resume={"approved": payload.approved, "feedback": payload.feedback}),
            config=config,
        )
    except LLMNotConfiguredError as exc:
        raise HTTPException(500, str(exc)) from exc

    response = _to_response(thread_id, result)
    save_session({**result, "thread_id": thread_id})
    return response


@app.get("/api/runs/{thread_id}", response_model=RunStateResponse)
def get_run(thread_id: str) -> RunStateResponse:
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = GRAPH_APP.get_state(config)
    if not snapshot.values:
        raise HTTPException(404, f"No run found for thread_id {thread_id}")
    return _to_response(thread_id, snapshot.values)


@app.get("/api/history")
def history(limit: int = 20) -> List[Dict[str, Any]]:
    return list_sessions(limit=limit)


@app.get("/api/runs/{thread_id}/report.md")
def download_report_md(thread_id: str) -> PlainTextResponse:
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = GRAPH_APP.get_state(config)
    report = (snapshot.values or {}).get("report")
    if not report:
        raise HTTPException(404, "No report available for this thread_id yet")
    return PlainTextResponse(
        report,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="report-{thread_id[:8]}.md"'},
    )


@app.get("/api/runs/{thread_id}/report.pdf")
def download_report_pdf(thread_id: str) -> FileResponse:
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = GRAPH_APP.get_state(config)
    report = (snapshot.values or {}).get("report")
    if not report:
        raise HTTPException(404, "No report available for this thread_id yet")

    pdf_path = os.path.join(tempfile.gettempdir(), f"report-{thread_id}.pdf")
    report_to_pdf("Multi-Agent AI System Report", report, pdf_path)
    return FileResponse(
        pdf_path, media_type="application/pdf", filename=f"report-{thread_id[:8]}.pdf"
    )


# Serve the built React app (frontend/dist) from the SAME process, so a
# single container/port can host both the UI and the API -- this is what
# lets the whole thing run as one Hugging Face Space (Docker SDK exposes
# exactly one port). Mounted last so it never shadows the /api/* routes
# above. Only takes effect if `npm run build` has produced frontend/dist
# (i.e. in the Docker image / production build) -- local dev keeps using
# the separate Vite dev server on :5173 untouched, since dist won't exist.
_frontend_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if _frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(_frontend_dist), html=True), name="frontend")
