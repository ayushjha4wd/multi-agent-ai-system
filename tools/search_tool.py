"""
Web search tool used by the Research Agent (Mini Challenge #2: "Web search
integration for live information").

Uses the `duckduckgo-search` package because it needs no API key, which
keeps the project runnable with nothing but an LLM key configured. If the
package or network access isn't available, it degrades gracefully to an
empty result set rather than crashing the whole graph.
"""

from __future__ import annotations

from typing import Any, Dict, List


def web_search(query: str, max_results: int = 5) -> List[Dict[str, str]]:
    """Return a list of {title, href, body} search results for `query`."""
    try:
        from ddgs import DDGS  # modern package name
    except ImportError:
        try:
            from duckduckgo_search import DDGS  # legacy package name
        except ImportError:
            return []

    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        return [
            {
                "title": r.get("title", ""),
                "href": r.get("href", r.get("link", "")),
                "body": r.get("body", r.get("snippet", "")),
            }
            for r in results
        ]
    except Exception as exc:  # network errors, rate limits, etc.
        return [{"title": "search_unavailable", "href": "", "body": str(exc)}]


def format_search_results(results: List[Dict[str, str]]) -> str:
    if not results:
        return "(no live search results available)"
    lines = []
    for i, r in enumerate(results, start=1):
        lines.append(f"{i}. {r['title']}\n   {r['href']}\n   {r['body']}")
    return "\n".join(lines)
