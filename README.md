---
title: Multi-Agent AI System
emoji: 🤖
colorFrom: purple
colorTo: indigo
sdk: gradio
sdk_version: 4.36.0
app_file: start.py
pinned: false
---

# Multi-Agent AI System

A working Multi-Agent AI System where five specialized agents collaborate,
via [LangGraph](https://langchain-ai.github.io/langgraph/), to take a task
from a plain-English request all the way to a reviewed final report —
served by a **FastAPI** backend and a **React** frontend, powered by an
**open-source Hugging Face model** (no OpenAI key required):

```
User Request
    │
    ▼
Planner Agent        -- breaks the request into subtasks
    │
    ▼
Research Agent        -- live web search + optional GitHub repo analysis
    │
    ▼
Coding Agent           -- writes the solution
    │
    ▼
Human Approval          -- graph pauses; a person approves/rejects
    │
    ▼
Reviewer Agent          -- runs the code, reviews it, flags bugs
    │
    ▼
Report Generator       -- combines everything into one Markdown report
    │
    ▼
Final Response
```

Every agent reads and writes a single shared `AgentState` dict
(`memory/state.py`), so the Coding Agent sees what the Research Agent
found, the Reviewer sees the actual code, and the Report Agent sees
everything — this is the "shared memory" pattern from the project brief.

## Stack

- **LLM**: an open-source instruct model served through Hugging Face
  (`agents/base.py`) — either the free hosted Inference API or a fully
  local `transformers` pipeline. No OpenAI account needed.
- **Orchestration**: LangGraph `StateGraph` with a real pause/resume
  human-approval step (`workflows/graph.py`).
- **Backend**: FastAPI REST API (`backend/main.py`).
- **Frontend**: React + Vite single-page app (`frontend/`).
- **Memory**: SQLite session history + query tool (`memory/sql_memory.py`).

## Project structure

```
multi-agent-ai-system/
├── agents/
│   ├── base.py           # Hugging Face LLM factory (get_llm / call_llm)
│   ├── planner.py
│   ├── researcher.py
│   ├── coder.py
│   ├── reviewer.py
│   └── reporter.py
├── tools/
│   ├── search_tool.py     # live web search (ddgs, no API key needed)
│   ├── python_tool.py     # sandboxed code execution for the Reviewer
│   ├── pdf_tool.py        # Markdown report -> PDF
│   ├── github_tool.py     # GitHub repo metadata + README analysis
│   └── notify.py          # Slack / email notification stubs
├── memory/
│   ├── state.py           # shared AgentState schema (TypedDict)
│   └── sql_memory.py      # SQLite session history + query + preferences
├── workflows/
│   ├── graph.py           # LangGraph StateGraph + human-approval interrupt
│   └── schedule_example.py # recurring/autonomous run example
├── backend/
│   └── main.py            # FastAPI REST API wrapping the graph
├── frontend/               # React + Vite single-page app
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api.js          # fetch client for the FastAPI backend
│   │   └── components/     # AgentPanel, ApprovalPanel, ReportPanel, HistorySidebar
│   └── package.json
├── tests/
│   ├── test_workflow.py    # graph wiring tests with a stubbed LLM
│   └── test_backend.py     # FastAPI endpoint tests with a stubbed LLM
├── cli.py                  # terminal entry point (no frontend needed)
├── requirements.txt
├── requirements-local.txt  # extra deps for fully offline HF_BACKEND=local
├── .env.example
└── screenshots/
```

## Setup

**1. Backend**

First `cd` into the folder that actually contains `requirements.txt` --
if you extracted the zip with Windows' built-in "Extract All", you often
end up one level too shallow (e.g. `...\multi-agent-ai-system_2\multi-agent-ai-system\requirements.txt`).
Run `dir` (Windows) / `ls` (macOS/Linux) and `cd` into the inner folder
if you see another `multi-agent-ai-system` folder inside.

macOS / Linux:

```bash
python -m venv .venv && source .venv/bin/activate   # optional but recommended
pip install -r requirements.txt
cp .env.example .env
```

Windows (PowerShell -- the default integrated terminal in VS Code):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Windows (cmd.exe):

```bat
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
copy .env.example .env
```

If `python` isn't recognized (Windows opens the Microsoft Store instead
of running it), Python isn't actually installed yet -- the `python.exe`
on your PATH is just a Store shortcut stub. Install the real thing from
https://python.org/downloads (3.11 or 3.12), and tick **"Add python.exe
to PATH"** during setup. Then close and reopen your terminal / VS Code
before trying again.

Edit `.env` and set `HUGGINGFACEHUB_API_TOKEN` — a free token from
https://huggingface.co/settings/tokens (default backend calls HF's hosted
Inference API with `Qwen/Qwen2.5-7B-Instruct`, an open-source, ungated
model). To run fully offline instead with no token at all:

```bash
pip install -r requirements-local.txt   # adds transformers + torch
# in .env: HF_BACKEND=local  (defaults to the small Qwen2.5-1.5B-Instruct)
```

**2. Frontend**

```bash
cd frontend
npm install
```

## Run

**Backend** (from the project root):

```bash
uvicorn backend.main:app --reload --port 8000
```

**Frontend** (in a second terminal):

```bash
cd frontend
npm run dev
```

Open http://localhost:5173 — the Vite dev server proxies `/api/*` to the
FastAPI backend on port 8000, so no CORS setup is needed for local dev.

**Terminal, without any UI**:

```bash
python cli.py "Build a spam email detector"
# or skip the approval prompt entirely:
python cli.py "Build a spam email detector" --no-approval
```

**Recurring/autonomous run** (Mini Challenge #8):

```bash
python workflows/schedule_example.py
```

## How the pieces fit together

- **LLM backend** — `agents/base.py` builds a LangChain chat model from
  an open-source Hugging Face model. `HF_BACKEND=inference_api` (default)
  calls HF's hosted, pay-nothing Inference API; `HF_BACKEND=local` runs a
  small instruct model directly on your machine via `transformers`, with
  no token and no network call at inference time. Swap `HF_MODEL` for any
  other ungated instruct model on the Hub.
- **Orchestration** — `workflows/graph.py` builds a LangGraph `StateGraph`
  with one node per agent and a `MemorySaver` checkpointer. The
  `human_approval` node calls `interrupt(...)`, which pauses the graph
  and returns the plan + generated code to the caller; the caller resumes
  the same run later with `Command(resume={"approved": True/False})`. This
  is a real pause/resume, not a fake progress bar — state is checkpointed
  against a `thread_id`, so the same run can be resumed from any client
  (the React app, `curl`, another tab) as long as it knows the thread id.
- **Backend** — `backend/main.py` exposes that graph as REST:
  `POST /api/runs` starts a run and returns once it hits the approval
  interrupt (or finishes, if run without the gate); `POST
  /api/runs/{id}/approve` resumes it; `GET /api/runs/{id}` polls the
  current state; `GET /api/runs/{id}/report.md` / `.pdf` stream the final
  report; `GET /api/history` lists past sessions from SQLite.
- **Frontend** — `frontend/src/App.jsx` drives the whole lifecycle: submit
  a task, show the Planner/Research/Coding panels as soon as they come
  back, render the approval gate when `status === "awaiting_approval"`,
  then show the Reviewer output, execution log, and final report (with
  Markdown rendering and download buttons) once approved.
- **Tool calling** — the Research Agent calls a live DuckDuckGo search
  tool and, when the request mentions a `github.com/...` URL, a GitHub
  API tool. The Reviewer Agent actually *executes* the generated code in
  a subprocess and reviews the real output/traceback instead of guessing.
- **Memory** — `memory/state.py` is the short-term shared memory that
  flows through the graph in a single run. `memory/sql_memory.py` is
  long-term memory: every finished run is logged to SQLite, browsable
  from the sidebar and queryable with `run_sql("SELECT ...")`.
- **Human-in-the-loop** — the approval gate sits after the Coding Agent
  and before the Reviewer/Report agents, so a person signs off on the
  plan and the actual generated code before it's treated as final.

## Mini Challenge coverage

| # | Feature | Status |
|---|---|---|
| 1 | Human approval before critical actions | ✅ `workflows/graph.py` — `interrupt()`/`Command(resume=...)` gate before Reviewer/Report, surfaced in the React approval panel |
| 2 | Web search integration for live information | ✅ `tools/search_tool.py`, used by the Research Agent |
| 3 | SQL database querying | ✅ `memory/sql_memory.py` — `run_sql()` over the SQLite session log |
| 4 | PDF generation for reports | ✅ `tools/pdf_tool.py`, download button in the frontend / `GET .../report.pdf` |
| 5 | GitHub repository analysis | ✅ `tools/github_tool.py`, auto-triggered when a request contains a repo URL |
| 6 | Slack or email notifications | ✅ `tools/notify.py` — wired into the Report Agent, no-op until you set the env vars |
| 7 | Long-term memory for user preferences | ⚙️ `memory/sql_memory.save_user_preferences` / `load_user_preferences` exist; wire them into `planner.py` to personalize future plans per `user_id` |
| 8 | Autonomous scheduling of recurring tasks | ✅ `workflows/schedule_example.py`, or point cron / a platform scheduler at `cli.py --no-approval` |

Items marked ⚙️ have their storage/plumbing built but aren't fully wired
into the agent prompts — a good next step if you want to extend the
project further.

## Testing

```bash
pytest
```

`tests/test_workflow.py` and `tests/test_backend.py` monkeypatch each
agent module's `call_llm` with a fake, deterministic model, so the whole
graph — including the approval interrupt/resume cycle, and the FastAPI
endpoints on top of it — can be exercised without a real
`HUGGINGFACEHUB_API_TOKEN`, local model weights, or network access.

## Deployment

### Free hosting on Render (recommended)

Both halves of the app run on Render's free tier, deployed from one
`render.yaml` "Blueprint" — a Python web service for the FastAPI backend,
and a static site for the built React frontend. The two services'
public URLs are wired to each other automatically inside `render.yaml`
(`FRONTEND_ORIGIN` and `VITE_API_BASE` each use Render's `fromService`
env var linking), so there's no manual copy-pasting of URLs between
dashboards. Full walkthrough:

1. **Push this project to a GitHub repo** (Render deploys from git). If
   you don't have a GitHub account yet, sign up free at
   https://github.com/signup, then create a new repo and push this
   project to it:
   ```
   git init
   git add .
   git commit -m "Multi-agent AI system"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPO.git
   git push -u origin main
   ```
2. **Sign up free at** https://render.com/register (no card needed).
3. Click **New +** → **Blueprint**, connect your GitHub account, and pick
   the repo you just pushed. Render reads `render.yaml` and creates
   *both* services — `multi-agent-ai-system-backend` and
   `multi-agent-ai-system-frontend` — in one go. Click **Apply** to kick
   off the first deploy.
4. Once the backend service exists, open it → **Environment** tab → add
   `HUGGINGFACEHUB_API_TOKEN` with your HF inference token (mark it
   Secret), then save — this triggers a redeploy with the token in place.
   (`FRONTEND_ORIGIN` is already filled in automatically; leave it as-is.)
5. Wait for both services to finish deploying (Render's dashboard shows
   build logs live for each). Open the **frontend** service's URL from
   its dashboard page, e.g. `https://multi-agent-ai-system-frontend.onrender.com`
   — that's your live app.

Render's free tier spins the backend down after 15 minutes idle (about a
1-minute cold start on the next request), and session history (SQLite)
resets on redeploy — both fine for a demo. Whenever you push new commits
to `main`, both services redeploy automatically — no separate build/upload
step needed for the frontend.

### Hugging Face Spaces, single container (needs HF PRO)

If you'd rather pay $9/mo for HF PRO than split hosting, this project
also supports one Space running everything, using the same trick as
Hugging Face's own official template
(`huggingface.co/spaces/templates/fastapi-uvicorn`): the Space is
declared with `sdk: gradio` and `app_file: start.py`, but `start.py`
never touches Gradio's UI — it just launches our real FastAPI app with
uvicorn on the port Spaces expects (`backend/main.py`, which serves both
the API and the pre-built React frontend from `frontend/dist`).

1. Create a Space at https://huggingface.co/new-space (any SDK — it'll
   switch to Gradio automatically once you upload this README's config).
2. Get a **Write**-scoped token from
   https://huggingface.co/settings/tokens/new?tokenType=write (different
   from the inference token in your `.env`).
3. From the project root, run `python deploy_to_space.py` — it builds
   the frontend with `npm run build` if needed, then uploads everything
   with `huggingface_hub` (prompts for the write token and your Space id).
4. In the Space's **Settings → Variables and secrets**, add
   `HUGGINGFACEHUB_API_TOKEN` as a **Secret** (never commit it to the repo).
   Optionally add `HF_MODEL` / `HF_BACKEND` as plain **Variables** to
   override the defaults.
5. The Space rebuilds automatically and serves the app at
   `https://huggingface.co/spaces/<you>/<space-name>` — frontend and API
   on the same origin, so no CORS or `VITE_API_BASE` configuration needed.

Session history (SQLite) resets whenever the Space rebuilds/restarts,
since free Spaces don't include persistent storage — fine for a demo.

### Docker SDK (also needs a paid HF plan)

The `Dockerfile` at the repo root does the same thing in a single
container (builds the frontend at image-build time instead of ahead of
upload). Switch the README frontmatter to `sdk: docker` +
`app_port: 7860`, remove `start.py`'s relevance, and either run
`python deploy_to_space.py` (after changing `space_sdk="gradio"` to
`space_sdk="docker"` inside it) or push with `git` the usual Hugging
Face way.

### Alternate frontend host: Hugging Face Static Space instead of Render

If you'd rather keep the frontend on Hugging Face instead of Render's
static site (e.g. you already have an HF presence you want it under),
`deploy_frontend_to_space.py` still works standalone: get a
**Write**-scoped token from
https://huggingface.co/settings/tokens/new?tokenType=write, then run
`python deploy_frontend_to_space.py` — it'll ask for your Render
backend's URL, build the frontend with it baked in as `VITE_API_BASE`,
and upload to a free `sdk: static` Space. It prints the exact
`https://<you>-<space>.hf.space` URL to set as `FRONTEND_ORIGIN` on the
backend (in Render's Environment tab, overriding the auto-linked value).

### Other hosts

- **Backend**: any host that runs a long-lived Python process (Render,
  Railway, Fly.io, a plain VM) — start command
  `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`, with
  `HUGGINGFACEHUB_API_TOKEN` (or `HF_BACKEND=local` + enough RAM/GPU) and
  `FRONTEND_ORIGIN` set to your deployed frontend's URL.
- **Frontend**: any static host (Vercel, Netlify, Render static sites) —
  build with `npm run build` inside `frontend/`, setting `VITE_API_BASE`
  to the backend's public URL, then serve the `frontend/dist/` folder.

## Resume bullet

> **Multi-Agent AI System** — Developed a Multi-Agent AI System with a
> FastAPI backend and React frontend, using Python, LangGraph, LangChain,
> and an open-source Hugging Face LLM. Designed specialized AI agents for
> planning, research, code generation, review, and reporting, coordinated
> through an orchestrated workflow with shared memory, human-in-the-loop
> approval, and tool integrations (live web search, sandboxed code
> execution, GitHub analysis, SQL-backed session history) to automate
> complex problem-solving end to end.
