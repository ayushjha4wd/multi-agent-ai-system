"""
GitHub repository analysis tool (Mini Challenge #5).

If the user's request references a GitHub repo URL, the Research Agent
calls this to pull real metadata + README content via the public GitHub
REST API (no auth token required for low-volume, unauthenticated use;
set GITHUB_TOKEN in the environment to raise the rate limit).
"""

from __future__ import annotations

import os
import re
from typing import Any, Dict, Optional

import requests

REPO_URL_RE = re.compile(r"github\.com/([\w.-]+)/([\w.-]+)")


def extract_repo(text: str) -> Optional[str]:
    m = REPO_URL_RE.search(text)
    if not m:
        return None
    owner, repo = m.group(1), m.group(2).removesuffix(".git")
    return f"{owner}/{repo}"


def _headers() -> Dict[str, str]:
    token = os.environ.get("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def analyze_repo(owner_repo: str, timeout: int = 10) -> Dict[str, Any]:
    """Return basic repo metadata + a trimmed README, or an error message."""
    base = f"https://api.github.com/repos/{owner_repo}"
    try:
        meta = requests.get(base, headers=_headers(), timeout=timeout)
        if meta.status_code != 200:
            return {"error": f"GitHub API returned {meta.status_code} for {owner_repo}"}
        meta_json = meta.json()

        readme_text = ""
        readme = requests.get(
            f"{base}/readme",
            headers={**_headers(), "Accept": "application/vnd.github.raw+json"},
            timeout=timeout,
        )
        if readme.status_code == 200:
            readme_text = readme.text[:4000]

        return {
            "full_name": meta_json.get("full_name"),
            "description": meta_json.get("description"),
            "language": meta_json.get("language"),
            "stars": meta_json.get("stargazers_count"),
            "forks": meta_json.get("forks_count"),
            "open_issues": meta_json.get("open_issues_count"),
            "topics": meta_json.get("topics", []),
            "readme_excerpt": readme_text,
        }
    except requests.RequestException as exc:
        return {"error": str(exc)}
