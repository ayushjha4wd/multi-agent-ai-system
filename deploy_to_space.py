#!/usr/bin/env python3
"""
Uploads this project to a Hugging Face Space (free Gradio SDK -- Docker
Spaces require a paid plan on many accounts, so this avoids that using
the same trick as Hugging Face's own official template:
huggingface.co/spaces/templates/fastapi-uvicorn. See start.py for how.)
Run it from the project root:

    python deploy_to_space.py

You'll be prompted for:
  * A Hugging Face token with WRITE access (different from the inference
    token in your .env -- create one at
    https://huggingface.co/settings/tokens with the "Write" type, or a
    fine-grained token with "Manage repositories" permission).
  * The Space id to create/update, e.g. "yourusername/multi-agent-ai-system".

Because the free Gradio-SDK environment only runs `pip install`, not
`npm install`/`npm run build`, this script builds the React frontend
locally first (if needed) and uploads the already-built frontend/dist
folder -- backend/main.py serves it as static files at runtime.

It never uploads your .env file or any local secrets -- only the same
files the .gitignore already keeps out of version control. After
uploading, add your HUGGINGFACEHUB_API_TOKEN as a *Secret* (not a plain
Variable) in the Space's Settings -> Variables and secrets page -- this
script does not and cannot do that part for you.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

try:
    from huggingface_hub import HfApi
except ImportError:
    print("huggingface_hub isn't installed. Run: pip install -r requirements.txt")
    sys.exit(1)

ROOT = Path(__file__).resolve().parent
FRONTEND_DIST = ROOT / "frontend" / "dist"

IGNORE_PATTERNS = [
    "frontend/node_modules/*",
    "frontend/node_modules",
    ".venv/*",
    ".venv",
    "**/__pycache__/*",
    "**/__pycache__",
    "*.pyc",
    ".pytest_cache/*",
    ".pytest_cache",
    "memory/sessions.db",
    ".env",
    ".git/*",
    ".git",
    "screenshots/*",
]


def ensure_frontend_built() -> bool:
    if (FRONTEND_DIST / "index.html").exists():
        print("frontend/dist already built, using it as-is.")
        print("  (delete the frontend/dist folder first if you want a fresh build)")
        return True

    print("frontend/dist not found -- building it now with `npm run build`...")
    try:
        subprocess.run(
            "npm run build",
            shell=True,
            cwd=str(ROOT / "frontend"),
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        print(f"\nCould not build the frontend automatically ({exc}).")
        print("Run these two commands yourself, then re-run this script:")
        print("  cd frontend")
        print("  npm run build")
        return False

    return (FRONTEND_DIST / "index.html").exists()


def main() -> int:
    if not ensure_frontend_built():
        return 1

    token = os.environ.get("HUGGINGFACEHUB_API_TOKEN") or input(
        "Paste a Hugging Face WRITE token (from https://huggingface.co/settings/tokens): "
    ).strip()
    if not token:
        print("No token provided, aborting.")
        return 1

    space_id = input(
        "Space id to create/update, e.g. yourusername/multi-agent-ai-system: "
    ).strip()
    if not space_id or "/" not in space_id:
        print("Space id must look like <username>/<space-name>. Aborting.")
        return 1

    api = HfApi(token=token)

    print(f"Creating (or reusing) Space {space_id} with the Gradio SDK (free tier)...")
    api.create_repo(repo_id=space_id, repo_type="space", space_sdk="gradio", exist_ok=True)

    print("Uploading project files, including the built frontend (this can take a minute)...")
    api.upload_folder(
        folder_path=str(ROOT),
        repo_id=space_id,
        repo_type="space",
        ignore_patterns=IGNORE_PATTERNS,
        commit_message="Deploy Multi-Agent AI System",
    )

    print()
    print("Done. Your Space is building now:")
    print(f"  https://huggingface.co/spaces/{space_id}")
    print()
    print("IMPORTANT -- one manual step left: open that Space's Settings ->")
    print("Variables and secrets, and add HUGGINGFACEHUB_API_TOKEN as a Secret")
    print("(this script deliberately never uploads your .env file).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
