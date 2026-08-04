#!/usr/bin/env python3
"""
Uploads just the built React frontend to a Hugging Face **Static** Space
-- this is the free half of the "split hosting" setup (the other half is
the FastAPI backend on Render; see render.yaml and the "Free split
hosting" section in README.md).

Static Spaces are free for everyone on Hugging Face (no PRO subscription
required, unlike Gradio/Docker Spaces on some accounts) -- they just serve
a folder of static files, which is exactly what `frontend/dist` is after
`npm run build`.

Run it from the project root, AFTER your backend is already deployed on
Render (you need its URL for this step):

    python deploy_frontend_to_space.py

You'll be prompted for:
  * A Hugging Face token with WRITE access (create one at
    https://huggingface.co/settings/tokens/new?tokenType=write -- this is
    different from the inference token in your backend's .env).
  * The Space id to create/update, e.g. "yourusername/multi-agent-ai-frontend".
  * Your Render backend's public URL, e.g.
    "https://multi-agent-ai-system-backend.onrender.com" (no trailing
    slash). This gets baked into the frontend build as VITE_API_BASE, so
    the deployed UI knows where to send API requests.

This script always rebuilds the frontend fresh (deleting any stale
frontend/dist first) so a new backend URL is never silently skipped by a
stale build baked with the old one.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

try:
    from huggingface_hub import HfApi
except ImportError:
    print("huggingface_hub isn't installed. Run: pip install -r requirements.txt")
    sys.exit(1)

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT / "frontend"
FRONTEND_DIST = FRONTEND / "dist"

STATIC_SPACE_README = """---
title: Multi-Agent AI System (Frontend)
emoji: \U0001F916
colorFrom: purple
colorTo: indigo
sdk: static
pinned: false
---

# Multi-Agent AI System -- Frontend

Static React UI for the Multi-Agent AI System. Talks to a separately
hosted FastAPI backend (see the main project README for the full setup).
"""


def build_frontend(api_base: str) -> bool:
    if FRONTEND_DIST.exists():
        print("Removing old frontend/dist so the new backend URL isn't stale...")
        shutil.rmtree(FRONTEND_DIST)

    print(f"Building the frontend with VITE_API_BASE={api_base} ...")
    env = os.environ.copy()
    env["VITE_API_BASE"] = api_base
    try:
        subprocess.run(
            "npm run build",
            shell=True,
            cwd=str(FRONTEND),
            check=True,
            env=env,
        )
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        print(f"\nCould not build the frontend automatically ({exc}).")
        print("Run these commands yourself (with VITE_API_BASE set), then re-run this script:")
        print(f"  cd frontend")
        if os.name == "nt":
            print(f'  set VITE_API_BASE={api_base}')
            print(f"  npm run build")
        else:
            print(f"  VITE_API_BASE={api_base} npm run build")
        return False

    return (FRONTEND_DIST / "index.html").exists()


def main() -> int:
    backend_url = input(
        "Your Render backend's public URL (e.g. https://your-service.onrender.com): "
    ).strip().rstrip("/")
    if not backend_url or not backend_url.startswith("http"):
        print("That doesn't look like a URL, aborting.")
        return 1

    if not build_frontend(backend_url):
        return 1

    token = os.environ.get("HUGGINGFACEHUB_API_TOKEN") or input(
        "Paste a Hugging Face WRITE token (from https://huggingface.co/settings/tokens): "
    ).strip()
    if not token:
        print("No token provided, aborting.")
        return 1

    space_id = input(
        "Frontend Space id to create/update, e.g. yourusername/multi-agent-ai-frontend: "
    ).strip()
    if not space_id or "/" not in space_id:
        print("Space id must look like <username>/<space-name>. Aborting.")
        return 1

    api = HfApi(token=token)

    print(f"Creating (or reusing) Static Space {space_id} (free tier)...")
    api.create_repo(repo_id=space_id, repo_type="space", space_sdk="static", exist_ok=True)

    print("Uploading the built frontend (this can take a minute)...")
    api.upload_folder(
        folder_path=str(FRONTEND_DIST),
        repo_id=space_id,
        repo_type="space",
        commit_message="Deploy frontend",
    )
    api.upload_file(
        path_or_fileobj=STATIC_SPACE_README.encode("utf-8"),
        path_in_repo="README.md",
        repo_id=space_id,
        repo_type="space",
        commit_message="Set Space SDK to static",
    )

    owner, name = space_id.split("/", 1)
    direct_url = (
        "https://"
        + f"{owner}-{name}".lower().replace("_", "-").replace(" ", "-")
        + ".hf.space"
    )

    print()
    print("Done. Your frontend Space page is at:")
    print(f"  https://huggingface.co/spaces/{space_id}")
    print()
    print("But that page just embeds an <iframe> pointing at the Space's own")
    print("direct URL -- and it's the DIRECT URL your browser actually runs on,")
    print("so it's the one the backend's CORS must allow:")
    print(f"  {direct_url}")
    print()
    print("IMPORTANT -- one manual step left: on your Render backend's dashboard,")
    print(f"set the FRONTEND_ORIGIN environment variable to exactly:")
    print(f"  {direct_url}")
    print("(no trailing slash), then let it redeploy. You can open the app at")
    print("either URL above -- both work once CORS is set correctly.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
