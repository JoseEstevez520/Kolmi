"""Regression tests for the Explore correctness hardening: sanitizing, ownership, atomic budget,
stream cleanup and cancellation, prefetch bounds/timeout and failed-start cleanup."""

from __future__ import annotations

import json
import threading
import time
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi import HTTPException

from app.actions import get_action, invoke
from app.actions.explore import ExploreStreamParams, stream_explore
from app.agents import openui
from app.explore import agent, monid, prefetch
from app.explore import stream as explore_stream_module
from app.explore.monid import MonidClient, MonidError
from app.explore.store import ExploreStore
from tests.fakes import FakeLLM
from tests.test_chat_tools import _Client, _ctx
from tests.test_explore import (
    ASK,
    DEEPER_PLAN,
    REWRITE_PLAN,
    SOURCE,
    SOURCE2,
    START_PLAN,
    _orch,
    _parse,
    _start,
    _ui,
    _wire,
)

GHOST_PLAN = {
    **DEEPER_PLAN,
    "title": "Dopamine",
    "ghosts": [],
    "related": [],
}


@pytest.fixture(autouse=True)
def _clear_caches():
    prefetch.clear()
    agent.clear_find_cache()
    yield
    prefetch.wait_idle(2.0)
    prefetch.clear()
    agent.clear_find_cache()


# -- finding 1: sanitize HTML, links, Card href and sources -------------------------------------


def test_finalize_source_strips_html_dangerous_links_hrefs_and_sources():
    raw = (
        'root = Page([t, call, cards, table])\n'
        't = Text("<b>Bold</b> <img src=x onerror=alert(1)> <!-- comment --> '
        '[safe](https://example.com/x) [bad](javascript:alert(1)) '
        '![img](data:image/png;base64,abc)")\n'
        'call = Callout("note", "<script>alert(1)</script>Tip text")\n'
        'cards = Cards([c1, c2, c3])\n'
        'c1 = Card("Good", "Line", "https://example.com/go")\n'
        'c2 = Card("Bad JS", "Line", "javascript:alert(1)")\n'
        'c3 = Card("Bad Data", "Line", "data:text/html,<script>x</script>")\n'
        'table = Table(["A"], [["<b>Cell</b> [x](javascript:alert(1))"]], "<i>Cap</i>")'
    )
    cleaned = agent.finalize_source(raw)
    assert "<img" not in cleaned and "<script" not in cleaned and "<!--" not in cleaned
    assert "javascript:" not in cleaned and "data:" not in cleaned
    statements = dict(openui.statements(cleaned))
    text = statements["t"].args[0]
    assert "Bold" in text and "comment" not in text
    assert "[safe](https://example.com/x)" in text
    assert "[bad](" not in text and "bad" in text
    assert "data:" not in text
    call = statements["call"].args[1]
    assert "<script" not in call and "Tip text" in call
    cards = {name: statements[name] for name in ("c1", "c2", "c3")}
    assert cards["c1"].args[2] == "https://example.com/go"
    assert len(cards["c2"].args) <= 2
    assert len(cards["c3"].args) <= 2
    table = statements["table"]
    assert "<b>" not in table.args[1][0][0] and "Cell" in table.args[1][0][0]
    assert "javascript:" not in table.args[1][0][0]
    assert table.args[2] == "Cap"

    normalized = agent._normalize_sources(
        [
            {"title": "<b>Good</b>", "url": "https://example.com/a"},
            {"title": "JS", "url": "javascript:alert(1)"},
            {"title": "Data", "url": "data:text/html,<script>x</script>"},
        ]
    )
    assert len(normalized) == 1
    assert normalized[0]["title"] == "Good"
    assert normalized[0]["url"] == "https://example.com/a"

    assert agent._sources_from_output(
        {"url": "javascript:alert(1)"}, provider="p", endpoint="/e"
    ) == []
    assert agent._sources_from_output(
        {"url": "data:text/html,x"}, provider="p", endpoint="/e"
    ) == []


def test_saved_and_streamed_views_do_not_leak_raw_html_or_unsafe_links(monkeypatch):
    client = _Client()
    raw = (
        'root = Page([t])\n'
        't = Text("<img onerror=alert(1)> hi [x](javascript:alert(1))")'
    )
    orchestrator = _orch({**START_PLAN, "sources": []})
    ui = _ui(tokens=[
        'root = Page([t])\n',
        't = Text("<img onerror=alert(1)> hi [x](java',
        'script:alert(1))")',
    ])
    _wire(monkeypatch, orchestrator, ui)
    events = _parse(
        list(
            stream_explore(
                _ctx(client),
                ExploreStreamParams(gesture="start", topic="neuroscience"),
            )
        )
    )
    done = next(event for event in events if event["type"] == "done")["view"]
    tokens = "".join(event["text"] for event in events if event["type"] == "token")
    assert tokens == done["source"]
    assert "<img" not in tokens and "javascript:" not in tokens
    assert "hi x" in done["source"]
    assert client.rows("explore_views")[0]["source"] == done["source"]

    # A single-statement replacement is sanitized too, and its streamed tokens match.
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    view_id = started["view"]["id"]
    _wire(
        monkeypatch,
        _orch(REWRITE_PLAN),
        _ui(tokens=['s = Text("', '<img onerror=alert(1)> New [bad](data:text/html,x)")']),
    )
    events = _parse(
        list(
            stream_explore(
                _ctx(client),
                ExploreStreamParams(
                    session_id=session_id,
                    from_view_id=view_id,
                    gesture="rewrite",
                    piece={"kind": "block", "ref": "s", "text": "Old idea."},
                    text="Change it.",
                ),
            )
        )
    )
    done = next(event for event in events if event["type"] == "done")["view"]
    tokens = "".join(event["text"] for event in events if event["type"] == "token")
    assert "<img" not in tokens and "data:" not in tokens
    assert "<img" not in done["source"] and "data:" not in done["source"]
    assert "New bad" in done["source"]


def test_sanitize_strips_nested_and_reference_images_and_never_rebuilds_html():
    from app.explore.sanitize import sanitize_markdown, strip_html

    allowed = {"https://ok.example/a.png"}
    assert (
        sanitize_markdown("[![x](https://evil.example/p.png)](https://safe.example)", allowed_images=allowed)
        == "[x](https://safe.example)"
    )
    assert (
        sanitize_markdown("[![ok](https://ok.example/a.png)](https://safe.example)", allowed_images=allowed)
        == "[![ok](https://ok.example/a.png)](https://safe.example)"
    )
    for text in (
        "![x][r]\n\n[r]: https://evil.example/p.png",
        "![x][]\n\n[x]: https://evil.example/p.png",
        "![x]\n\n[x]: https://evil.example/p.png",
    ):
        cleaned = sanitize_markdown(text, allowed_images=allowed)
        assert "![" not in cleaned and "x" in cleaned

    assert strip_html("<scr<script>ipt>alert(1)</scr</script>ipt>") == "alert(1)"
    assert strip_html("<img src=x onerror=alert(1)") == ""
    assert strip_html("a <b and c").strip() == "a"
    assert strip_html("<<script>script>alert(1)") == "alert(1)"
    cleaned = agent.finalize_source(
        'root = Page([t])\n'
        't = Text("<scr<script>ipt>x</scr</script>ipt> [![a](https://evil/p.png)](https://safe) '
        '![r][ref]\\n\\n[ref]: https://evil/q.png")'
    )
    assert "<script" not in cleaned and "<scr" not in cleaned
    assert "evil/p.png" not in cleaned and "![r][ref]" not in cleaned
    assert "[a](https://safe)" in cleaned


def test_card_href_is_checked_on_save(monkeypatch):
    client = _Client()
    raw = (
        'root = Page([cards])\n'
        'cards = Cards([good, bad])\n'
        'good = Card("Good", "t", "https://example.com/ok")\n'
        'bad = Card("Bad", "t", "javascript:alert(1)")'
    )
    _wire(monkeypatch, _orch({**START_PLAN, "sources": []}), _ui(raw))
    result = invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})
    statements = dict(openui.statements(result["view"]["source"]))
    assert statements["good"].args[2] == "https://example.com/ok"
    assert len(statements["bad"].args) <= 2
    assert "javascript:" not in result["view"]["source"]


# -- finding 3: ghost anchors and session ownership of incoming view ids -----------------------


def test_ghosts_are_anchored_and_foreign_view_ids_rejected_or_ignored(monkeypatch):
    client = _Client()
    other_user = _Client()
    first = _start(client, monkeypatch, user_id="u1")
    other_session = _start(client, monkeypatch, user_id="u1")
    foreign_session = _start(other_user, monkeypatch, user_id="u2")
    session_id = first["session"]["id"]
    view_id = first["view"]["id"]
    other_view_id = other_session["view"]["id"]
    foreign_view_id = foreign_session["view"]["id"]

    # A model-supplied ghost.from is never stored as given; it is anchored to the new view.
    malicious_plan = {
        **START_PLAN,
        "ghosts": [{**START_PLAN["ghosts"][0], "from": other_view_id}],
    }
    _wire(monkeypatch, _orch(malicious_plan), _ui(SOURCE))
    fresh = invoke(get_action("explore_start"), _ctx(client), {"topic": "fresh topic"})
    fresh_view = fresh["view"]
    assert fresh_view["parent_id"] is None
    assert fresh_view["ghosts"][0]["from"] == fresh_view["id"]

    # from_view_id and compare_with must belong to the caller's session, else 404.
    with pytest.raises(HTTPException) as exc:
        invoke(
            get_action("explore_step"),
            _ctx(client),
            {"session_id": session_id, "from_view_id": other_view_id, "gesture": "deeper"},
        )
    assert exc.value.status_code == 404
    with pytest.raises(HTTPException) as exc:
        invoke(
            get_action("explore_step"),
            _ctx(client),
            {
                "session_id": session_id,
                "from_view_id": view_id,
                "gesture": "compare",
                "compare_with": other_view_id,
            },
        )
    assert exc.value.status_code == 404
    with pytest.raises(HTTPException) as exc:
        invoke(
            get_action("explore_step"),
            _ctx(client),
            {
                "session_id": session_id,
                "from_view_id": view_id,
                "gesture": "compare",
                "compare_with": foreign_view_id,
            },
        )
    assert exc.value.status_code == 404

    # Incoming ghost.from from another session (or another user) is ignored, not stored.
    _wire(monkeypatch, _orch(GHOST_PLAN), _ui(SOURCE2))
    result = invoke(
        get_action("explore_step"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": view_id,
            "gesture": "ghost",
            "ghost": {
                "title": "Dopamine",
                "icon": "flask",
                "region": "cells",
                "relation": "related",
                "from": other_view_id,
            },
        },
    )
    assert result["view"]["parent_id"] == view_id

    _wire(monkeypatch, _orch(GHOST_PLAN), _ui(SOURCE2))
    result = invoke(
        get_action("explore_step"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": view_id,
            "gesture": "ghost",
            "ghost": {
                "title": "Dopamine 2",
                "icon": "flask",
                "region": "cells",
                "relation": "related",
                "from": foreign_view_id,
            },
        },
    )
    assert result["view"]["parent_id"] == view_id


def test_in_place_plan_ghosts_anchor_to_the_current_view(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    view_id = started["view"]["id"]
    plan = {
        **DEEPER_PLAN,
        "in_place": True,
        "ghosts": [
            {"title": "Nearby", "icon": "flask", "region": "cells", "relation": "related", "from": "elsewhere"}
        ],
    }
    _wire(monkeypatch, _orch(plan), _ui(SOURCE))
    result = invoke(
        get_action("explore_step"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": view_id,
            "gesture": "asked",
            "text": "add a nearby topic",
        },
    )
    assert result["view"]["ghosts"][0]["from"] == view_id


# -- findings 4 and 5: atomic budget and per-run maxCost ---------------------------------------


def test_store_reserve_cost_is_atomic_under_concurrency():
    client = _Client()
    store = ExploreStore(client, "u1")
    session_id = store.create_session(topic="t")["id"]
    barrier = threading.Barrier(2)
    answers: list[bool] = []
    lock = threading.Lock()

    def reserve():
        barrier.wait(1)
        answer = store.reserve_cost(session_id, 0.05, 0.06)
        with lock:
            answers.append(answer)

    threads = [threading.Thread(target=reserve) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(2)
    assert sorted(answers) == [False, True]
    assert float(client.rows("explore_sessions")[0]["cost_usd"]) == pytest.approx(0.05)


def test_two_concurrent_runs_cannot_exceed_the_session_budget():
    client = _Client()
    base_store = ExploreStore(client, "u1")
    session_id = base_store.create_session(topic="t")["id"]
    base_store.update_session(session_id, {"cost_usd": 0.94})

    release = threading.Event()
    started = threading.Event()
    runs: list[tuple] = []

    class RacingClient:
        def run(self, provider, endpoint, input, max_cost=None):
            runs.append(max_cost)
            started.set()
            release.wait(2.0)
            return {"status": "COMPLETED", "output": {}, "cost": 0.01, "httpStatus": 200, "runId": "r"}

    class RacingStore(ExploreStore):
        def __init__(self, client, user_id):
            super().__init__(client, user_id)
            self._read_lock = threading.Lock()
            self._reads = 0
            self._barrier = threading.Barrier(2)

        def get_session(self, session_id):
            row = super().get_session(session_id)
            wait = False
            with self._read_lock:
                if self._reads < 2:
                    self._reads += 1
                    wait = True
            if wait:
                try:
                    self._barrier.wait(1.0)
                except threading.BrokenBarrierError:
                    pass
            return row

    racing_client = RacingClient()
    racing_store = RacingStore(client, "u1")
    tools_one = agent.MonidTools(
        racing_client,
        max_cost=0.05,
        store=racing_store,
        session_id=session_id,
        statuses=[],
    )
    tools_two = agent.MonidTools(
        racing_client,
        max_cost=0.05,
        store=racing_store,
        session_id=session_id,
        statuses=[],
    )
    replies: list[str] = []
    lock = threading.Lock()

    def call(tools):
        reply = tools("run_tool", {"provider": "p", "endpoint": "/e", "input": {}})
        with lock:
            replies.append(reply)

    threads = [threading.Thread(target=call, args=(tools_one,)), threading.Thread(target=call, args=(tools_two,))]
    for thread in threads:
        thread.start()
    assert started.wait(1.5)
    time.sleep(0.05)
    release.set()
    for thread in threads:
        thread.join(2.0)
    assert len(runs) == 1
    assert sum("budget" in reply.lower() for reply in replies) == 1
    cost = float(client.rows("explore_sessions")[0]["cost_usd"])
    assert cost <= 1.0 + 1e-9
    assert cost == pytest.approx(0.95)


def test_monid_run_reserves_min_of_cap_and_remaining_and_reconciles():
    client = _Client()
    store = ExploreStore(client, "u1")
    session_id = store.create_session(topic="t")["id"]
    store.update_session(session_id, {"cost_usd": 0.98})
    seen: list[float | None] = []

    class RecordClient:
        def run(self, provider, endpoint, input, max_cost=None):
            seen.append(max_cost)
            return {"status": "COMPLETED", "output": {}, "cost": 0.01, "httpStatus": 200, "runId": "r"}

    tools = agent.MonidTools(
        RecordClient(),
        max_cost=0.05,
        store=store,
        session_id=session_id,
        statuses=[],
    )
    tools("run_tool", {"provider": "p", "endpoint": "/e", "input": {}})
    assert seen == [pytest.approx(0.02)]
    assert float(client.rows("explore_sessions")[0]["cost_usd"]) == pytest.approx(0.99)


def test_monid_failure_billing_and_timeouts_are_charged_correctly():
    client = _Client()
    store = ExploreStore(client, "u1")
    session_id = store.create_session(topic="t")["id"]

    def handler_for(status: str, billing: dict[str, Any] | None = None):
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/v1/run":
                body: dict[str, Any] = {"runId": "r1", "status": status}
                if billing is not None:
                    body["billing"] = billing
                return httpx.Response(200, json=body)
            return httpx.Response(404, json={})

        return handler

    api = MonidClient(
        "k",
        "https://api.monid.ai",
        transport=httpx.MockTransport(
            handler_for("FAILED", {"reportedCost": {"value": 0.02, "unit": "DOLLAR"}})
        ),
    )
    tools = agent.MonidTools(api, max_cost=0.05, store=store, session_id=session_id, statuses=[])
    reply = tools("run_tool", {"provider": "p", "endpoint": "/e", "input": {}})
    assert "failed" in reply.lower()
    assert float(client.rows("explore_sessions")[0]["cost_usd"]) == pytest.approx(0.02)

    # A failure without billing refunds the reservation.
    store.update_session(session_id, {"cost_usd": 0.0})
    api = MonidClient(
        "k",
        "https://api.monid.ai",
        transport=httpx.MockTransport(handler_for("FAILED")),
    )
    tools = agent.MonidTools(api, max_cost=0.05, store=store, session_id=session_id, statuses=[])
    tools("run_tool", {"provider": "p", "endpoint": "/e", "input": {}})
    assert float(client.rows("explore_sessions")[0]["cost_usd"]) == pytest.approx(0.0)

    # A poll timeout with reported billing reconciles to the reported cost.
    store.update_session(session_id, {"cost_usd": 0.0})

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/run":
            return httpx.Response(
                202,
                json={
                    "runId": "r2",
                    "status": "READY",
                    "billing": {"reportedCost": {"value": 0.01, "unit": "DOLLAR"}},
                },
            )
        return httpx.Response(200, json={"runId": "r2", "status": "RUNNING"})

    api = MonidClient(
        "k",
        "https://api.monid.ai",
        transport=httpx.MockTransport(timeout_handler),
        poll_interval=0,
        poll_timeout=0,
    )
    with pytest.raises(MonidError) as exc:
        api.run("p", "/e", {}, max_cost=0.05)
    assert exc.value.cost == pytest.approx(0.01) and exc.value.timed_out
    tools = agent.MonidTools(api, max_cost=0.05, store=store, session_id=session_id, statuses=[])
    reply = tools("run_tool", {"provider": "p", "endpoint": "/e", "input": {}})
    assert "still running" in reply.lower()
    assert float(client.rows("explore_sessions")[0]["cost_usd"]) == pytest.approx(0.01)

    # A worker timeout keeps the reservation (the run may be billed).
    store.update_session(session_id, {"cost_usd": 0.0})

    class SlowClient:
        def run(self, provider, endpoint, input, max_cost=None):
            time.sleep(0.2)
            return {"status": "COMPLETED", "output": {}, "cost": 0.01, "httpStatus": 200, "runId": "r"}

    tools = agent.MonidTools(
        SlowClient(),
        max_cost=0.05,
        store=store,
        session_id=session_id,
        statuses=[],
        call_timeout=0.02,
    )
    reply = tools("run_tool", {"provider": "p", "endpoint": "/e", "input": {}})
    assert "took too long" in reply.lower()
    assert float(client.rows("explore_sessions")[0]["cost_usd"]) == pytest.approx(0.05)


# -- finding 6: stream cleanup and planner cancellation ----------------------------------------


def test_close_after_first_event_reverts_the_trail_and_signals_cancel(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    view_id = started["view"]["id"]
    orchestrator = _orch(DEEPER_PLAN)
    _wire(monkeypatch, orchestrator, _ui(SOURCE2))

    run = explore_stream_module._prepare(
        _ctx(client),
        ExploreStreamParams(session_id=session_id, from_view_id=view_id, gesture="deeper", text="more"),
    )
    generator = explore_stream_module.events(run)
    first = json.loads(next(generator)[6:].strip())
    assert first["type"] == "plan"
    assert client.rows("explore_sessions")[0]["trail"] == [view_id, first["view"]["id"]]
    generator.close()
    assert client.rows("explore_sessions")[0]["trail"] == [view_id]
    assert client.rows("explore_views") == [r for r in client.rows("explore_views") if r["id"] == view_id]
    assert run.cancel.is_set()


def test_closing_a_start_stream_deletes_the_empty_session(monkeypatch):
    client = _Client()
    _wire(monkeypatch, _orch(START_PLAN), _ui(SOURCE))
    run = explore_stream_module._prepare(
        _ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience")
    )
    generator = explore_stream_module.events(run)
    first = json.loads(next(generator)[6:].strip())
    assert first["type"] == "session"
    assert client.rows("explore_sessions")
    generator.close()
    assert client.rows("explore_sessions") == []
    assert client.rows("explore_views") == []


def test_a_disconnect_through_the_heartbeat_cleans_up_while_the_planner_is_still_slow(monkeypatch):
    client = _Client()
    started = threading.Event()
    release = threading.Event()

    class SlowPlanner(FakeLLM):
        def complete_json(self, system, user):
            self.calls.append(("json", system, user))
            started.set()
            release.wait(2.0)
            return self.json_response

        def complete_with_tools(self, system, user, tools, run_tool):
            self.calls.append(("tools", system, user))
            started.set()
            release.wait(2.0)
            return self.json_response

    monkeypatch.setattr(agent, "get_explore_llm", lambda: SlowPlanner(json_response=START_PLAN))
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    generator = stream_explore(
        _ctx(client),
        ExploreStreamParams(gesture="start", topic="slow"),
    )
    try:
        first = json.loads(next(generator)[6:].strip())
        second = json.loads(next(generator)[6:].strip())
        assert first["type"] == "session" and second["type"] == "plan"
        assert started.wait(1.0)
        generator.close()
        deadline = time.monotonic() + 1.5
        while client.rows("explore_sessions") and time.monotonic() < deadline:
            time.sleep(0.02)
        assert client.rows("explore_sessions") == []
    finally:
        release.set()


def test_planner_cancel_prevents_further_monid_calls(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    view_id = started["view"]["id"]

    discover_started = threading.Event()
    release = threading.Event()
    finished = threading.Event()
    run_calls: list[str] = []

    class BlockingMonid:
        def discover(self, query: str, limit: int = 5):
            discover_started.set()
            release.wait(2.0)
            return {"items": [], "total": 0}

        def inspect(self, provider: str, endpoint: str):
            return {}

        def run(self, provider, endpoint, input, max_cost=None):
            run_calls.append(endpoint)
            return {"status": "COMPLETED", "output": {}, "cost": 0.01}

    class TwoCallsLLM(FakeLLM):
        def complete_with_tools(self, system, user, tools, run_tool):
            try:
                run_tool("find_tools", {"query": "slow"})
                run_tool("run_tool", {"provider": "p", "endpoint": "/e", "input": {}})
                return self.json_response
            finally:
                finished.set()

    monkeypatch.setattr(monid, "get_monid", lambda: BlockingMonid())
    monkeypatch.setattr(agent, "get_explore_llm", lambda: TwoCallsLLM(json_response=DEEPER_PLAN))
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: _ui(SOURCE2))

    run = explore_stream_module._prepare(
        _ctx(client),
        ExploreStreamParams(session_id=session_id, from_view_id=view_id, gesture="deeper", text="more"),
    )
    generator = explore_stream_module.events(run)
    first = json.loads(next(generator)[6:].strip())
    assert first["type"] == "plan"
    second = json.loads(next(generator)[6:].strip())
    assert second["type"] == "status"
    assert discover_started.wait(1.0)
    generator.close()
    assert run.cancel.is_set()
    release.set()
    assert finished.wait(1.5)
    assert run_calls == []


# -- finding 12: retries never concatenate two attempts' tokens --------------------------------


def test_stream_full_source_resets_before_retry_and_skips_unusable_tokens(monkeypatch):
    client = _Client()

    class StrictRetryLLM(FakeLLM):
        def __init__(self) -> None:
            super().__init__(text_response="")
            self.stream_attempts = [
                ['root = Page([t])\n', 't = Text(5)'],
                ['root = Page([t])\n', 't = Text("Recovered.")'],
            ]

        def stream_with_tools(self, system, user, tools, run_tool, max_rounds=50):
            self.calls.append(("stream", system, user))
            self.offered_tools.append([t["function"]["name"] for t in tools])
            tokens = self.stream_attempts.pop(0) if self.stream_attempts else []
            for token in tokens:
                yield {"type": "token", "text": token}

    orchestrator = _orch(START_PLAN)
    ui = StrictRetryLLM()
    _wire(monkeypatch, orchestrator, ui)
    events = _parse(
        list(stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience")))
    )
    assert "error" not in [event["type"] for event in events]
    done = next(event for event in events if event["type"] == "done")["view"]
    assert done["source"] == 'root = Page([t])\nt = Text("Recovered.")'
    assert "reset" in [event["type"] for event in events]
    reset_at = next(i for i, event in enumerate(events) if event["type"] == "reset")
    assert events[reset_at + 1]["type"] == "token"
    after_reset = "".join(
        event["text"] for event in events[reset_at + 1 :] if event["type"] == "token"
    )
    assert after_reset == done["source"]
    before_reset = "".join(
        event["text"] for event in events[:reset_at] if event["type"] == "token"
    )
    assert "Text(5)" not in before_reset


# -- finding 13 and 14: bounded caches, session purge, prefetch wait timeout ------------------


def test_find_tools_cache_bounded_by_size_and_ttl(monkeypatch):
    monkeypatch.setattr(agent, "MAX_FIND_CACHE_ENTRIES", 2)
    agent._find_cache_put("a", "1")
    agent._find_cache_put("b", "2")
    agent._find_cache_put("c", "3")
    assert set(agent._find_cache) == {"b", "c"}
    assert agent._find_cache_get("a") is None

    monkeypatch.setattr(agent, "FIND_TOOLS_TTL", 0.01)
    agent._find_cache_put("d", "4")
    time.sleep(0.03)
    assert agent._find_cache_get("c") is None
    assert agent._find_cache_get("d") is None


def test_prefetch_caches_are_bounded_and_purged_on_delete(monkeypatch):
    client = _Client()
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(agent, "run_plan", lambda run: DEEPER_PLAN)
    store = ExploreStore(client, "u1")
    session_id = store.create_session(topic="t")["id"]
    views = [
        store.create_view(session_id, edge="asked", title=f"View {index}")
        for index in range(3)
    ]
    monkeypatch.setattr(prefetch, "MAX_CACHE_ENTRIES", 2)
    monkeypatch.setattr(prefetch, "MAX_VIEW_COUNTS", 2)
    keys: list[str] = []
    for view in views:
        answer = invoke(
            get_action("explore_prefetch"),
            _ctx(client),
            {
                "session_id": session_id,
                "from_view_id": view["id"],
                "gesture": "deeper",
                "piece": {"kind": "related", "ref": "Glia", "text": "Glia"},
            },
        )
        assert answer["ok"] is True
        keys.append(answer["key"])
        assert prefetch.wait_idle(2.0)
        time.sleep(0.002)
    assert len(prefetch._cache) <= 2
    assert keys[0] not in {prefetch.key_text(entry.key) for entry in prefetch._cache.values()}
    assert len(prefetch._view_counts) <= 2
    assert (session_id, views[0]["id"]) not in prefetch._view_counts

    # TTL also expires per-view counters.
    prefetch.clear()
    monkeypatch.setattr(prefetch, "PREFETCH_TTL", 0.01)
    monkeypatch.setattr(prefetch, "VIEW_COUNTS_TTL", 0.01)
    answer = invoke(
        get_action("explore_prefetch"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": views[2]["id"],
            "gesture": "deeper",
            "piece": {"kind": "related", "ref": "Glia", "text": "Glia"},
        },
    )
    assert answer["ok"] is True
    assert prefetch.wait_idle(2.0)
    time.sleep(0.03)
    answer = invoke(
        get_action("explore_prefetch"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": views[2]["id"],
            "gesture": "deeper",
            "piece": {"kind": "related", "ref": "Glia", "text": "Glia"},
        },
    )
    assert answer["ok"] is True
    assert prefetch.wait_idle(2.0)
    assert prefetch._view_counts[(session_id, views[2]["id"])][1] == 1

    # Deleting a session drops its cached entries and per-view counters.
    prefetch.clear()
    answer = invoke(
        get_action("explore_prefetch"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": views[0]["id"],
            "gesture": "deeper",
            "piece": {"kind": "related", "ref": "Glia", "text": "Glia"},
        },
    )
    assert answer["ok"] is True
    assert prefetch.wait_idle(2.0)
    assert prefetch._cache and (session_id, views[0]["id"]) in prefetch._view_counts
    invoke(get_action("explore_delete"), _ctx(client), {"session_id": session_id})
    assert all(entry.session_id != session_id for entry in prefetch._cache.values())
    assert all(key[0] != session_id for key in prefetch._view_counts)


def test_prefetch_take_times_out_and_falls_back_to_normal_run(monkeypatch, caplog):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    view_id = started["view"]["id"]
    release = threading.Event()

    class GatedLLM(FakeLLM):
        def __init__(self) -> None:
            super().__init__(json_response=DEEPER_PLAN)
            self.started = threading.Event()

        def complete_json(self, system, user):
            self.calls.append(("json", system, user))
            self.started.set()
            release.wait(3.0)
            return self.json_response

        def complete_with_tools(self, system, user, tools, run_tool):
            self.calls.append(("tools", system, user))
            self.started.set()
            release.wait(3.0)
            return self.json_response

    gated = GatedLLM()
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: gated)
    monkeypatch.setattr(prefetch, "PREFETCH_WAIT_TIMEOUT", 0.02)
    try:
        answer = invoke(
            get_action("explore_prefetch"),
            _ctx(client),
            {
                "session_id": session_id,
                "from_view_id": view_id,
                "gesture": "deeper",
                "piece": {"kind": "related", "ref": "Glia", "text": "Glia"},
            },
        )
        assert answer["ok"] is True
        assert gated.started.wait(1.0)
        fallback = FakeLLM(json_response=DEEPER_PLAN)
        monkeypatch.setattr(agent, "get_explore_llm", lambda: fallback)
        monkeypatch.setattr(
            agent,
            "get_explore_web_llm",
            lambda: _ui(tokens=['root = Page([t])\n', 't = Text("A stronger view of the synapse.")']),
        )
        with caplog.at_level("INFO", logger="app.explore.prefetch"):
            events = _parse(
                list(
                    stream_explore(
                        _ctx(client),
                        ExploreStreamParams(
                            session_id=session_id,
                            from_view_id=view_id,
                            gesture="deeper",
                            piece={"kind": "related", "ref": "Glia", "text": "Glia"},
                        ),
                    )
                )
            )
        assert len(fallback.calls) == 1
        assert [event["type"] for event in events][-1] == "done"
        assert "result=miss reason=timeout" in caplog.text
    finally:
        release.set()
        prefetch.wait_idle(2.0)


# -- finding 15: failed starts leave no empty session ------------------------------------------


def test_failed_non_streaming_start_deletes_the_session_and_empty_sessions_hide(monkeypatch):
    client = _Client()
    orchestrator = _orch(START_PLAN)
    ui = _ui(['root = Text("not a page")', 'root = Text("still not a page")'])
    _wire(monkeypatch, orchestrator, ui)
    with pytest.raises(ValueError):
        invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})
    assert client.rows("explore_sessions") == []
    assert client.rows("explore_views") == []

    store = ExploreStore(client, "u1")
    empty = store.create_session(topic="empty")
    assert invoke(get_action("explore_sessions"), _ctx(client), {}) == []
    view = store.create_view(empty["id"], edge="start", title="Only view")
    assert [row["id"] for row in invoke(get_action("explore_sessions"), _ctx(client), {})] == [empty["id"]]
    assert view["id"]
