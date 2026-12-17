"""Monid endpoints Explore knows work, with the input each one takes.

`find_tools` ranks by meaning over thousands of endpoints and often puts something unrelated
first (a backlink checker for "wikipedia summary"). Every entry here was run live against Monid
with exactly this input and returned usable sources; the model gets the list in its prompt, so it
can run these at once and keeps `find_tools` for what the list does not cover.

An entry's `input` is the composite `{body, queryParams, pathParams}` object `run_tool` takes.
Times are measured medians for one call (Monid scrapes some sources live); prices come from
`inspect`. Re-check an entry with `scripts/bench_monid.py` before changing its input.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Entry:
    provider: str
    endpoint: str
    use: str
    input: dict[str, Any]
    seconds: int
    usd: float


PLAYBOOK: tuple[Entry, ...] = (
    Entry(
        "exa",
        "/search",
        "recent web pages, articles and papers; add category 'research paper' or 'news' to narrow",
        {"body": {"query": "<what to find>", "type": "lite", "numResults": 5}},
        4,
        0.004,
    ),
    Entry(
        "parallel",
        "/image-search",
        "real photos and diagrams, each with its source page",
        {"body": {"search_queries": ["<what to show>"], "mode": "fast"}},
        3,
        0.001,
    ),
    Entry(
        "litescrape",
        "/wikipedia/article",
        "the full text of one article, to ground facts and figures (title must match the article)",
        {"queryParams": {"title": "<Article title>"}},
        7,
        0.00015,
    ),
    Entry(
        "litescrape",
        "/wikipedia/search",
        "find the right article title first when unsure",
        {"queryParams": {"q": "<what to find>", "limit": 5}},
        4,
        0.00015,
    ),
    Entry(
        "crawl4ai",
        "/arxiv/search",
        "preprints with authors and abstracts",
        {"body": {"query": "<what to find>", "limit": 5}},
        5,
        0.00013,
    ),
    Entry(
        "litescrape",
        "/google/scholar",
        "papers with citation counts (slow)",
        {"queryParams": {"q": "<what to find>", "limit": 5}},
        11,
        0.00015,
    ),
    Entry(
        "litescrape",
        "/youtube/search",
        "videos that explain the topic",
        {"queryParams": {"q": "<what to find>", "type": "video"}},
        4,
        0.00015,
    ),
    Entry(
        "litescrape",
        "/google/images",
        "openly licensed images when parallel has none",
        {"queryParams": {"q": "<what to show>", "num": 5, "license": "creative_commons"}},
        6,
        0.00015,
    ),
    Entry(
        "litescrape",
        "/yahoo/finance-history",
        "a real price series for a market symbol: the one fit for a chart of numbers",
        {"queryParams": {"symbol": "AAPL", "interval": "1mo", "range": "5y"}},
        6,
        0.00015,
    ),
)


def known(provider: str, endpoint: str) -> bool:
    """Whether an endpoint is on the list (comparison ignores case and a leading slash)."""
    wanted = (provider.strip().lower(), endpoint.strip().lstrip("/").lower())
    return any(
        (entry.provider, entry.endpoint.lstrip("/").lower()) == wanted for entry in PLAYBOOK
    )


def prompt_text() -> str:
    """The list as the lines the orchestrator prompt carries."""
    lines = []
    for entry in PLAYBOOK:
        lines.append(
            f"- {entry.provider} {entry.endpoint}: {entry.use}. "
            f"run_tool input {json.dumps(entry.input, ensure_ascii=False)} "
            f"(~{entry.seconds} s, ${entry.usd:g})"
        )
    return "\n".join(lines)
