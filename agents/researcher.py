"""
Research Agent.

Responsibilities (per project brief):
  * Collect information
  * Search documentation / the live web
  * Summarize findings

Demonstrates tool calling: it uses tools/search_tool.py for live web
results, and tools/github_tool.py when the request references a GitHub
repo (Mini Challenge #2 and #5).
"""

from __future__ import annotations

from memory.state import AgentState
from agents.base import call_llm
from tools.search_tool import web_search, format_search_results
from tools.github_tool import extract_repo, analyze_repo

SYSTEM_PROMPT = """You are the Research Agent in a multi-agent AI system.
Given the user's request, the plan produced by the Planner, and a set of
live web search results, write a concise research summary (bullet-free
prose, or short lines) covering: relevant approaches/algorithms/libraries,
data or resources needed, and evaluation/success criteria. Cite the
sources you actually used by URL. Keep it under 250 words."""


def research_node(state: AgentState) -> AgentState:
    query = state["user_request"]
    results = web_search(query, max_results=5)
    search_context = format_search_results(results)

    repo = extract_repo(query)
    repo_context = ""
    if repo:
        repo_info = analyze_repo(repo)
        if "error" not in repo_info:
            repo_context = (
                f"\n\nGitHub repo analysis for {repo}:\n"
                f"- description: {repo_info.get('description')}\n"
                f"- language: {repo_info.get('language')}\n"
                f"- stars: {repo_info.get('stars')}\n"
                f"- README excerpt: {repo_info.get('readme_excerpt', '')[:800]}"
            )

    user_prompt = (
        f"User request: {query}\n\n"
        f"Plan from Planner Agent:\n{state.get('plan', '')}\n\n"
        f"Live web search results:\n{search_context}"
        f"{repo_context}"
    )
    notes = call_llm(SYSTEM_PROMPT, user_prompt)
    sources = [r["href"] for r in results if r.get("href")]

    return {
        "research_notes": notes,
        "sources": sources,
        "history": [f"[Research Agent]\n{notes}"],
    }
