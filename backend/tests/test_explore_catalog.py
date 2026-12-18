"""Monid's public catalogue in Explore: the parsed index and pages, the discovery filters, and the
research pass with `EXPLORE_MONID_CATALOG` on (and off, where nothing changes)."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from app.config import get_settings
from app.explore import agent, catalog, monid
from tests.test_chat_tools import _Client

INDEX_MD = """\
# Monid tools catalog

## Groups

- [Finance](https://monid.ai/tools/finance.md) (298 endpoints)

## Categories

- [Academic Search](https://monid.ai/tools/academic-search.md) (5 endpoints): Search scholarly papers, authors and citations.
- [Stocks & Funds](https://monid.ai/tools/equities.md) (70 endpoints): Stock quotes, fundamentals, earnings and screeners.
- [1688](https://monid.ai/tools/1688.md) (1 endpoint): Wholesale listings, offers and prices from 1688.

## Providers

- [Exa](https://monid.ai/tools/exa.md) (4 endpoints): AI-powered web search.
"""

PAGE_MD = """\
# Academic Search API

## Endpoints

| Endpoint | What it does | Price |
| --- | --- | --- |
| `litescrape /google/scholar` Search Google Scholar | Search scholarly articles with citation counts. | $0.00015 per call |
| `serpapi /google/scholar-author` Get Researcher Profile | Get a Google Scholar author profile. | $0.0150 per call |

Prices are the listed price for one unit.
"""


@pytest.fixture(autouse=True)
def _catalog(monkeypatch):
    fetched: list[str] = []

    def fake_get(path: str) -> str | None:
        fetched.append(path)
        if path == "/tools.md":
            return INDEX_MD
        if path == "/tools/academic-search.md":
            return PAGE_MD
        return None

    catalog.clear_cache()
    monkeypatch.setattr(catalog, "_get", fake_get)
    monkeypatch.setattr(get_settings(), "explore_monid_catalog", False)
    agent.clear_find_cache()
    yield fetched
    catalog.clear_cache()


def test_the_index_lists_only_the_categories():
    found = catalog.index()
    assert [c.id for c in found] == ["academic-search", "equities", "1688"]
    assert found[1].name == "Stocks & Funds" and found[1].endpoints == 70
    assert found[2].endpoints == 1
    assert "equities | Stocks & Funds (70): Stock quotes" in catalog.index_text()


def test_a_page_lists_its_endpoints_and_unknown_ids_are_never_fetched(_catalog):
    rows = catalog.page("academic-search")
    assert [(r.provider, r.endpoint) for r in rows] == [
        ("litescrape", "/google/scholar"),
        ("serpapi", "/google/scholar-author"),
    ]
    assert rows[0].price == "$0.00015 per call" and rows[0].name == "Search Google Scholar"
    text = catalog.page_text("academic-search")
    assert text.splitlines()[0].startswith("litescrape /google/scholar | Search Google Scholar:")
    assert catalog.page("../etc/passwd") == []
    assert catalog.page("not-a-category") == []
    assert "/tools/not-a-category.md" not in _catalog


def test_a_catalogue_that_cannot_be_reached_is_empty(monkeypatch):
    catalog.clear_cache()
    monkeypatch.setattr(catalog, "_get", lambda path: None)
    assert catalog.index() == [] and catalog.index_text() == "" and catalog.page("equities") == []


def _client(seen: list[dict[str, Any]]) -> monid.MonidClient:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append({"path": request.url.path, "json": json.loads(request.content or b"{}")})
        return httpx.Response(200, json={"items": [], "total": 0})

    return monid.MonidClient("key", transport=httpx.MockTransport(handler))


def test_discover_sends_the_filters_only_when_asked():
    seen: list[dict[str, Any]] = []
    client = _client(seen)
    client.discover("search news")
    client.discover("search news", 3, category="news-search", min_score=0.7, readonly=True)
    client.discover_categories("search news", min_score=5)
    assert seen[0]["json"] == {"q": "search news", "limit": 5}
    assert seen[1]["json"] == {
        "q": "search news", "limit": 3, "category": "news-search", "minScore": 0.7, "readonly": True,
    }
    assert seen[2]["path"] == "/v1/discover/categories"
    assert seen[2]["json"] == {"q": "search news", "minScore": 2.0}


class RecordingMonid:
    def __init__(self) -> None:
        self.discoveries: list[tuple[str, str | None]] = []

    def discover(self, query: str, limit: int = 5, *, category: str | None = None, **_: Any):
        self.discoveries.append((query, category))
        return {"items": [{"provider": "serpapi", "endpoint": "/google/scholar"}], "total": 1}


def _tools(client) -> agent.MonidTools:
    store = agent.ExploreStore(_Client(), "u1")
    session_id = store.create_session(topic="finance")["id"]
    return agent.MonidTools(
        client, max_cost=0.05, budget_left=1.0, store=store, session_id=session_id, statuses=[]
    )


def test_with_the_flag_off_nothing_changes():
    tools = _tools(RecordingMonid())
    names = [t["function"]["name"] for t in tools.schemas()]
    assert names == ["find_tools", "tool_input", "run_tool"]
    assert "category" not in agent.FIND_TOOLS_TOOL["function"]["parameters"]["properties"]
    assert agent.research_system() == agent.ORCHESTRATOR_SYSTEM
    assert "no such tool" in tools("browse_category", {"category": "academic-search"})
    # A category the model sends anyway is not passed on.
    client = RecordingMonid()
    _tools(client)("find_tools", {"query": "papers", "category": "academic-search"})
    assert client.discoveries == [("papers", None)]


def test_with_the_flag_on_the_model_gets_the_index_and_the_category_tools(monkeypatch):
    monkeypatch.setattr(get_settings(), "explore_monid_catalog", True)
    client = RecordingMonid()
    tools = _tools(client)
    schemas = tools.schemas()
    assert [t["function"]["name"] for t in schemas] == [
        "find_tools", "browse_category", "tool_input", "run_tool",
    ]
    assert "category" in schemas[0]["function"]["parameters"]["properties"]
    # The shared tool definition is not edited.
    assert "category" not in agent.FIND_TOOLS_TOOL["function"]["parameters"]["properties"]

    system = agent.research_system()
    assert "equities | Stocks & Funds (70)" in system
    assert "Use find_tools and tool_input only when nothing above fits" not in system
    assert system.index("browse_category") < system.index("Cite real sources only")

    tools("find_tools", {"query": "scholarly papers", "category": "academic-search"})
    tools("find_tools", {"query": "scholarly papers", "category": "made-up"})
    tools("find_tools", {"query": "scholarly papers"})
    # The same query inside a category and outside it are two lookups, not one cached answer.
    assert client.discoveries == [
        ("scholarly papers", "academic-search"),
        ("scholarly papers", None),
    ]

    page = tools("browse_category", {"category": "Academic-Search"})
    assert "litescrape /google/scholar | Search Google Scholar:" in page
    assert "not a category id" in tools("browse_category", {"category": "nope"})


def test_the_status_names_the_category_not_an_endpoint():
    assert agent._monid_status("browse_category", {"category": "equities"}) == "Browsing Stocks & Funds · Monid"
    assert agent._monid_status("browse_category", {"category": "x"}) == "Browsing tools · Monid"


def test_without_an_index_the_prompt_stays_as_it_was(monkeypatch):
    monkeypatch.setattr(get_settings(), "explore_monid_catalog", True)
    catalog.clear_cache()
    monkeypatch.setattr(catalog, "_get", lambda path: None)
    assert agent.research_system() == agent.ORCHESTRATOR_SYSTEM
    assert [t["function"]["name"] for t in _tools(RecordingMonid()).schemas()] == [
        "find_tools", "tool_input", "run_tool",
    ]
