"""Explore's Monid source extraction and tool hints, checked against real live outputs."""

from __future__ import annotations

import json
from pathlib import Path

from app.explore import agent
from tests.test_chat_tools import _Client

FIXTURES = Path(__file__).parent / "fixtures" / "monid_live"


def _run(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_live_exa_sources_keep_url_and_title():
    run = _run("exa_search.json")
    results = run["output"]["results"]
    assert results and results[0]["publishedDate"]
    sources = agent._sources_from_output(
        run["output"], provider=run["provider"], endpoint=run["endpoint"]
    )
    assert len(sources) == len(results)
    first = sources[0]
    assert first["provider"] == "exa"
    assert first["via"] == "monid/exa/search"
    assert first["url"] == results[0]["url"]
    assert first["title"] == results[0]["title"]
    assert first["kind"] == "web"


def test_live_parallel_image_search_extracts_image_from_image_url():
    run = _run("parallel_image_search.json")
    results = run["output"]["results"]
    sources = agent._sources_from_output(
        run["output"], provider=run["provider"], endpoint=run["endpoint"]
    )
    assert sources
    first = sources[0]
    assert first["url"] == results[0]["source_page_url"]
    assert first["title"] == results[0]["title"]
    assert first["image"] == results[0]["image_url"]
    assert first["kind"] == "image"
    assert first["via"] == "monid/parallel/image-search"
    assert all(source["image"].startswith("https://") for source in sources)


def test_live_scholar_sources_use_link_and_snippet():
    run = _run("litescrape_google_scholar.json")
    articles = run["output"]["articles"]
    sources = agent._sources_from_output(
        run["output"], provider=run["provider"], endpoint=run["endpoint"]
    )
    assert len(sources) == len(articles)
    first = sources[0]
    assert first["url"] == articles[0]["link"]
    assert first["title"] == articles[0]["title"]
    assert first["kind"] == "paper"
    assert first["snippet"]
    assert len(first["snippet"]) <= 200
    assert first["snippet"].startswith("4 days ago")


def test_live_wikipedia_source_snippet_and_compact_keeps_text_head():
    run = _run("litescrape_wikipedia_article.json")
    article = run["output"]["article"]
    sources = agent._sources_from_output(
        run["output"], provider=run["provider"], endpoint=run["endpoint"]
    )
    assert len(sources) == 1
    source = sources[0]
    assert source["url"] == article["link"]
    assert source["title"] == article["title"]
    assert source["snippet"] == " ".join(article["text"].split())[:200]

    compact = agent._compact(run["output"])
    assert len(compact) <= agent.TOOL_RESULT_CHARS
    parsed = json.loads(compact)
    assert parsed["article"]["title"] == article["title"]
    assert parsed["article"]["link"] == article["link"]
    assert parsed["article"]["text"].startswith(article["text"][:200])


def test_source_extraction_handles_separator_variants_links_fallbacks_and_https_only():
    output = {
        "results": [
            {
                "title": "snake image",
                "source_page_url": "https://example.com/a",
                "image_url": "https://cdn.example.com/a.jpg",
            },
            {
                "title": "camel thumbnail",
                "link": "https://example.com/b",
                "thumbnailUrl": "https://cdn.example.com/b.jpg",
            },
            {
                "title": "og image",
                "id": "https://example.com/c",
                "og:image": "https://cdn.example.com/c.jpg",
                "publication_info": "Journal, 2026",
            },
            {
                "title": "images list",
                "url": "https://example.com/d",
                "images[0]": "https://cdn.example.com/d.jpg",
            },
            {
                "title": "plain page",
                "url": "https://example.com/e",
                "thumbnail_url": "http://cdn.example.com/e.jpg",
                "text": "Summary text " + "x" * 300,
            },
        ]
    }
    sources = agent._sources_from_output(output, provider="p", endpoint="/search")
    assert [source["url"] for source in sources] == [
        "https://example.com/a",
        "https://example.com/b",
        "https://example.com/c",
        "https://example.com/d",
        "https://example.com/e",
    ]
    assert sources[0]["image"] == "https://cdn.example.com/a.jpg"
    assert sources[1]["image"] == "https://cdn.example.com/b.jpg"
    assert sources[2]["image"] == "https://cdn.example.com/c.jpg"
    assert sources[3]["image"] == "https://cdn.example.com/d.jpg"
    assert "image" not in sources[4]
    assert len(sources[4]["snippet"]) == 200


def test_find_tools_cards_show_status_p50_and_price(monkeypatch):
    client = _Client()
    store = agent.ExploreStore(client, "u1")
    session_id = store.create_session(topic="neuroscience")["id"]

    class DiscoverClient:
        def discover(self, query: str, limit: int = 5):
            return {
                "items": [
                    {
                        "provider": "exa",
                        "endpoint": "/search",
                        "displayName": "Web search",
                        "price": {"type": "PER_CALL", "amount": {"value": 0.004, "currency": "USD"}},
                        "metrics": {
                            "status": "healthy",
                            "runTimeMs": {"p50": 2200, "p99": 9000},
                            "calls": 123,
                        },
                    }
                ],
                "total": 1,
            }

    tools = agent.MonidTools(
        DiscoverClient(),
        max_cost=0.05,
        store=store,
        session_id=session_id,
        statuses=[],
    )
    reply = json.loads(tools("find_tools", {"query": "recent web"}))
    card = reply["items"][0]
    assert card["metrics"] == {"status": "healthy", "runTimeMs": {"p50": 2200}}
    assert card["price"]["amount"]["value"] == 0.004


def test_orchestrator_prompt_prefers_fast_cheap_healthy_endpoints_and_timeout_cap():
    system = agent.ORCHESTRATOR_SYSTEM
    assert "healthy/stable" in system
    assert "runTimeMs.p50" in system
    # The checked endpoints are listed with a small, fast input each.
    assert '"type": "lite"' in system and '"numResults": 5' in system
    assert '"mode": "fast"' in system
    assert "exa /search" in system
    assert "parallel /image-search" in system
    assert "litescrape /google/scholar" in system
    assert "litescrape /wikipedia/article" in system
    assert "without find_tools or tool_input" in system and "starting point, not a rule" in system
    assert "timeout parameter" in system and "10 seconds or less" in system


def test_run_tool_clamps_endpoint_timeout_to_ten_seconds():
    client = _Client()
    store = agent.ExploreStore(client, "u1")
    session_id = store.create_session(topic="neuroscience")["id"]
    seen: list[dict] = []

    class RunClient:
        def run(self, provider, endpoint, input, max_cost=None):
            seen.append(input)
            return {"status": "COMPLETED", "output": {}, "cost": 0.0, "runId": "r"}

    tools = agent.MonidTools(
        RunClient(),
        max_cost=0.05,
        store=store,
        session_id=session_id,
        statuses=[],
    )
    tools(
        "run_tool",
        {
            "provider": "litescrape",
            "endpoint": "/google/scholar",
            "input": {"body": {"q": "x", "timeout": 30}, "queryParams": {"timeout": 45}},
        },
    )
    assert seen[0]["body"]["timeout"] == 10
    assert seen[0]["queryParams"]["timeout"] == 10
