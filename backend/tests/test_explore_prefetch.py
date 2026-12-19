"""Explore intent prefetch: cache hits, in-flight joins, limits, expiry, budget and isolation."""

from __future__ import annotations

import threading
import time
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException

from app.actions import get_action, invoke
from app.actions.explore import ExploreStreamParams, stream_explore
from app.explore import agent, monid, prefetch
from app.explore.store import ExploreStore
from tests.fakes import FakeLLM
from tests.test_chat_tools import _Client, _ctx
from tests.test_explore import ASK, DEEPER_PLAN, SOURCE, START_PLAN, _orch, _parse, _start, _ui

PREFETCH_PLAN = {
    **DEEPER_PLAN,
    "sources": [
        {
            "title": "A real paper",
            "url": "https://example.com/paper",
            "kind": "paper",
            "via": "monid/exa/search",
            "provider": "exa",
        }
    ],
}


@pytest.fixture(autouse=True)
def _clear_prefetch_cache():
    prefetch.clear()
    agent.clear_find_cache()
    yield
    prefetch.wait_idle(2.0)
    prefetch.clear()
    agent.clear_find_cache()


class FakeMonid:
    def __init__(self, cost: float = 0.02) -> None:
        self.cost = cost

    def discover(self, query: str, limit: int = 5) -> dict[str, Any]:
        return {"items": [], "total": 0}

    def inspect(self, provider: str, endpoint: str) -> dict[str, Any]:
        return {"provider": provider, "endpoint": endpoint}

    def run(self, provider: str, endpoint: str, input: dict[str, Any], max_cost=None):
        return {
            "status": "COMPLETED",
            "output": {
                "results": [
                    {"title": "A real paper", "url": "https://example.com/paper"}
                ]
            },
            "cost": self.cost,
            "httpStatus": 200,
            "runId": "r1",
        }


class GatedLLM(FakeLLM):
    """Blocks the orchestrator until released, to hold a prefetch in flight."""

    def __init__(self, plan: dict[str, Any], *, need: int = 1, release: threading.Event) -> None:
        super().__init__(json_response=plan)
        self.release = release
        self.need = need
        self.started = threading.Event()

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        self.calls.append(("json", system, user))
        if len(self.calls) >= self.need:
            self.started.set()
        self.release.wait(3.0)
        return self.json_response

    def complete_with_tools(self, system, user, tools, run_tool):
        self.calls.append(("tools", system, user))
        if len(self.calls) >= self.need:
            self.started.set()
        self.release.wait(3.0)
        return self.json_response


def _wait_until(predicate, timeout: float = 2.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.005)
    return False


def _prefetch_params(session_id: str, view_id: str, ref: str = "Glia", gesture: str = "deeper"):
    return {
        "session_id": session_id,
        "from_view_id": view_id,
        "gesture": gesture,
        "piece": {"kind": "related", "ref": ref, "text": ref},
    }


def _started(monkeypatch) -> tuple[_Client, str, str]:
    client = _Client()
    started = _start(client, monkeypatch)
    return client, started["session"]["id"], started["view"]["id"]


def test_what_if_fallback_uses_shared_cache_and_cost_checkpoint(monkeypatch):
    client, session_id, view_id = _started(monkeypatch)
    control = {"ref": "s", "label": "Links", "values": ["One-way", "Two-way"]}
    model = _orch(control)
    monkeypatch.setattr(agent, "get_what_if_llm", lambda: model)
    params = {
        "session_id": session_id, "from_view_id": view_id, "gesture": "what_if",
        "piece": {"kind": "block", "ref": "s"},
    }

    first = invoke(get_action("explore_prefetch"), _ctx(client), params)
    again = invoke(get_action("explore_prefetch"), _ctx(client), params)
    assert first == again
    assert first["what_if"] == control
    assert len(model.calls) == 1
    assert model.calls[0][0] == "json"
    assert 's = Text("Old idea.")' in model.calls[0][2]
    assert not client.rows("explore_views")[0]["what_ifs"]
    assert not client.rows("explore_sessions")[0]["cost_usd"]

    monkeypatch.setattr(prefetch, "MAX_PER_VIEW", 1)
    other = invoke(get_action("explore_prefetch"), _ctx(client), {
        **params, "piece": {"kind": "block", "ref": "t"},
    })
    assert other["ok"] is False
    assert len(model.calls) == 1


def test_what_if_fallback_caches_empty_and_retries_for_changed_statement(monkeypatch):
    client, session_id, view_id = _started(monkeypatch)
    model = _orch({"ref": "t", "label": "Links", "values": ["One-way", "Two-way"]})
    monkeypatch.setattr(agent, "get_what_if_llm", lambda: model)
    params = {
        "session_id": session_id, "from_view_id": view_id, "gesture": "what_if",
        "piece": {"kind": "block", "ref": "s"},
    }

    assert invoke(get_action("explore_prefetch"), _ctx(client), params)["what_if"] is None
    assert invoke(get_action("explore_prefetch"), _ctx(client), params)["what_if"] is None
    assert len(model.calls) == 1
    ExploreStore(client, "u1").update_view(view_id, {"source": SOURCE.replace("Old idea.", "Changed block.")})
    model.json_response = {**model.json_response, "ref": "s"}
    assert invoke(get_action("explore_prefetch"), _ctx(client), params)["what_if"] == model.json_response
    assert len(model.calls) == 2


def test_prefetch_hit_replays_plan_statuses_sources_and_skips_orchestrator(monkeypatch, caplog):
    client, session_id, view_id = _started(monkeypatch)
    prefetch_orch = _orch(
        PREFETCH_PLAN,
        rounds=[
            [
                (
                    "run_tool",
                    {"provider": "exa", "endpoint": "/search", "input": {"body": {"query": "synapse"}}},
                )
            ]
        ],
    )
    monkeypatch.setattr(agent, "get_explore_llm", lambda: prefetch_orch)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: _ui(SOURCE))
    monkeypatch.setattr(monid, "get_monid", lambda: FakeMonid())

    with caplog.at_level("INFO", logger="app.explore.prefetch"):
        answer = invoke(get_action("explore_prefetch"), _ctx(client), _prefetch_params(session_id, view_id))
    assert answer["ok"] is True and answer["key"]
    assert prefetch.wait_idle(2.0)
    assert len(prefetch_orch.calls) == 1
    assert float(client.rows("explore_sessions")[0]["cost_usd"]) == pytest.approx(0.02)

    # Same target again while cached: no new orchestrator call.
    again = invoke(get_action("explore_prefetch"), _ctx(client), _prefetch_params(session_id, view_id))
    assert again["ok"] is True
    assert prefetch.wait_idle(2.0)
    assert len(prefetch_orch.calls) == 1

    unused_orch = FakeLLM(json_response={**DEEPER_PLAN, "title": "should not run"})
    ui = _ui(tokens=['root = Page([t])\n', 't = Text("A stronger view of the synapse.")'])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: unused_orch)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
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

    assert unused_orch.calls == []
    types = [event["type"] for event in events]
    assert types[0] == "plan" and events[0]["view"]["provisional"] is True
    final_plan = next(event["view"] for event in events if event["type"] == "plan" and not event["view"]["provisional"])
    assert final_plan["title"] == "Inside the synapse"
    assert "status" in types and "source" in types
    assert types.index("status") < types.index("plan", 1)
    assert types.index("source") < types.index("plan", 1)
    source_events = [event for event in events if event["type"] == "source"]
    assert len(source_events) == 1
    assert source_events[0]["source"]["url"] == "https://example.com/paper"
    assert types[-1] == "done"
    assert events[-1]["view"]["title"] == "Inside the synapse"
    assert "result=hit" in caplog.text


def test_prefetch_in_flight_is_waited_for_not_started_again(monkeypatch, caplog):
    client, session_id, view_id = _started(monkeypatch)
    release = threading.Event()
    gated = GatedLLM(DEEPER_PLAN, release=release)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: gated)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: _ui(SOURCE))
    try:
        first = invoke(get_action("explore_prefetch"), _ctx(client), _prefetch_params(session_id, view_id))
        assert first["ok"] is True
        assert gated.started.wait(1.0)
        duplicate = invoke(get_action("explore_prefetch"), _ctx(client), _prefetch_params(session_id, view_id))
        assert duplicate["ok"] is True
        assert len(gated.calls) == 1

        unused_orch = FakeLLM(json_response=DEEPER_PLAN)
        ui = _ui(tokens=['root = Page([t])\n', 't = Text("A stronger view of the synapse.")'])
        monkeypatch.setattr(agent, "get_explore_llm", lambda: unused_orch)
        monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
        timer = threading.Timer(0.05, release.set)
        timer.start()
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
        timer.cancel()
        assert unused_orch.calls == []
        assert [event["type"] for event in events][-1] == "done"
        assert events[-1]["view"]["title"] == "Inside the synapse"
        assert "result=hit" in caplog.text
    finally:
        release.set()
        prefetch.wait_idle(2.0)


def test_third_concurrent_prefetch_in_a_session_is_refused(monkeypatch):
    client, session_id, view_id = _started(monkeypatch)
    release = threading.Event()
    gated = GatedLLM(DEEPER_PLAN, need=2, release=release)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: gated)
    try:
        first = invoke(get_action("explore_prefetch"), _ctx(client), _prefetch_params(session_id, view_id, "Glia"))
        second = invoke(get_action("explore_prefetch"), _ctx(client), _prefetch_params(session_id, view_id, "Receptors"))
        assert first["ok"] is True and second["ok"] is True
        assert gated.started.wait(1.0)
        third = invoke(get_action("explore_prefetch"), _ctx(client), _prefetch_params(session_id, view_id, "Dopamine"))
        assert third["ok"] is False
        assert len(gated.calls) == 2
    finally:
        release.set()
        prefetch.wait_idle(2.0)
    # Once both finished, another prefetch is allowed.
    quiet = _orch(DEEPER_PLAN)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: quiet)
    after = invoke(get_action("explore_prefetch"), _ctx(client), _prefetch_params(session_id, view_id, "Dopamine"))
    assert after["ok"] is True
    assert prefetch.wait_idle(2.0)


def test_six_prefetches_per_view_then_refused(monkeypatch):
    client, session_id, view_id = _started(monkeypatch)
    orch = _orch(DEEPER_PLAN)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orch)
    for index in range(6):
        result = invoke(
            get_action("explore_prefetch"),
            _ctx(client),
            _prefetch_params(session_id, view_id, f"Topic {index}"),
        )
        assert result["ok"] is True, index
        assert prefetch.wait_idle(2.0)
        assert len(orch.calls) == index + 1
    refused = invoke(
        get_action("explore_prefetch"),
        _ctx(client),
        _prefetch_params(session_id, view_id, "Topic 6"),
    )
    assert refused["ok"] is False
    assert prefetch.wait_idle(2.0)
    assert len(orch.calls) == 6


def test_prefetch_expires_after_ttl(monkeypatch, caplog):
    client, session_id, view_id = _started(monkeypatch)
    first_orch = _orch(DEEPER_PLAN)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: first_orch)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: _ui(SOURCE))
    invoke(get_action("explore_prefetch"), _ctx(client), _prefetch_params(session_id, view_id))
    assert prefetch.wait_idle(2.0)
    assert len(first_orch.calls) == 1

    monkeypatch.setattr(prefetch, "PREFETCH_TTL", 0.02)
    time.sleep(0.05)
    second_orch = _orch(DEEPER_PLAN)
    ui = _ui(tokens=['root = Page([t])\n', 't = Text("A stronger view of the synapse.")'])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: second_orch)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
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
    assert len(second_orch.calls) == 1
    assert [event["type"] for event in events][-1] == "done"
    assert "result=miss" in caplog.text


def test_prefetch_disabled_setting_does_not_start_orchestrator(monkeypatch, caplog):
    client, session_id, view_id = _started(monkeypatch)
    disabled = SimpleNamespace(explore_prefetch=False)
    monkeypatch.setattr(prefetch, "get_settings", lambda: disabled)
    prefetch_orch = _orch(DEEPER_PLAN)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: prefetch_orch)
    with caplog.at_level("INFO", logger="app.explore.prefetch"):
        answer = invoke(get_action("explore_prefetch"), _ctx(client), _prefetch_params(session_id, view_id))
    assert answer["ok"] is False
    assert prefetch.wait_idle(2.0)
    assert prefetch_orch.calls == []
    assert "reason=disabled" in caplog.text

    # The real step still generates normally when prefetch is off.
    step_orch = _orch(DEEPER_PLAN)
    ui = _ui(tokens=['root = Page([t])\n', 't = Text("A stronger view of the synapse.")'])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: step_orch)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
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
    assert len(step_orch.calls) == 1
    assert [event["type"] for event in events][-1] == "done"


def test_prefetch_cache_is_isolated_by_user(monkeypatch):
    client, session_id, view_id = _started(monkeypatch)
    orch = _orch(DEEPER_PLAN)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orch)
    answer = invoke(get_action("explore_prefetch"), _ctx(client, user_id="u1"), _prefetch_params(session_id, view_id))
    assert answer["ok"] is True
    assert prefetch.wait_idle(2.0)
    assert len(orch.calls) == 1

    store = ExploreStore(client, "u1")
    session = store.get_session(session_id)
    view = store.get_view(view_id)
    base = {
        "session": session,
        "current_view": view,
        "piece": {"kind": "related", "ref": "Glia", "text": "Glia"},
        "ghost": None,
        "gesture": "deeper",
        "text": "",
        "topic": session["topic"],
        "compare_view": None,
        "view_id": "other-view",
    }
    u1_run = SimpleNamespace(ctx=SimpleNamespace(user_id="u1"), **base)
    u2_run = SimpleNamespace(ctx=SimpleNamespace(user_id="u2"), **base)
    assert prefetch.cache_key(u1_run) != prefetch.cache_key(u2_run)
    assert prefetch.take(u2_run) is None
    assert prefetch.take(u1_run) is not None

    with pytest.raises(HTTPException) as exc:
        invoke(get_action("explore_prefetch"), _ctx(client, user_id="u2"), _prefetch_params(session_id, view_id))
    assert exc.value.status_code == 404
    assert len(orch.calls) == 1


def test_prefetch_ghost_matches_the_ghost_stream(monkeypatch):
    client, session_id, view_id = _started(monkeypatch)
    ghost = {
        "title": "Dopamine",
        "icon": "flask",
        "region": "cells",
        "relation": "related",
        "from": view_id,
    }
    ghost_plan = {
        "title": "Dopamine",
        "icon": "flask",
        "region": "cells",
        "summary": "Reward and movement.",
        "brief": "Show the pathways.",
        "sources": [],
        "related": [],
        "ghosts": [],
    }
    prefetch_orch = _orch(ghost_plan)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: prefetch_orch)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: _ui(SOURCE))
    answer = invoke(
        get_action("explore_prefetch"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": view_id,
            "gesture": "ghost",
            "ghost": ghost,
        },
    )
    assert answer["ok"] is True
    assert prefetch.wait_idle(2.0)
    assert len(prefetch_orch.calls) == 1

    unused_orch = FakeLLM(json_response=ghost_plan)
    ui = _ui(tokens=['root = Page([t])\n', 't = Text("A stronger view of the synapse.")'])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: unused_orch)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    events = _parse(
        list(
            stream_explore(
                _ctx(client),
                ExploreStreamParams(
                    session_id=session_id,
                    from_view_id=view_id,
                    gesture="ghost",
                    ghost=ghost,
                ),
            )
        )
    )
    assert unused_orch.calls == []
    assert [event["type"] for event in events][-1] == "done"
    assert events[-1]["view"]["title"] == "Dopamine"


def test_prefetch_on_hover_beside_serves_deeper_click_with_its_edge(monkeypatch, caplog):
    client, session_id, view_id = _started(monkeypatch)
    prefetch_orch = _orch(PREFETCH_PLAN)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: prefetch_orch)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: _ui(SOURCE))
    answer = invoke(
        get_action("explore_prefetch"),
        _ctx(client),
        _prefetch_params(session_id, view_id, "Glia", gesture="beside"),
    )
    assert answer["ok"] is True
    assert prefetch.wait_idle(2.0)
    assert len(prefetch_orch.calls) == 1

    unused_orch = FakeLLM(json_response={**DEEPER_PLAN, "title": "should not run"})
    ui = _ui(tokens=['root = Page([t])\n', 't = Text("A stronger view of the synapse.")'])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: unused_orch)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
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
    assert unused_orch.calls == []
    assert "result=hit" in caplog.text
    assert [event["type"] for event in events][-1] == "done"
    saved = events[-1]["view"]
    assert saved["title"] == "Inside the synapse"
    assert saved["edge"] == "deeper"
    assert saved["parent_id"] == view_id
    row = next(row for row in client.rows("explore_views") if row["id"] == saved["id"])
    assert row["edge"] == "deeper"
    assert row["parent_id"] == view_id

def test_prefetched_plan_still_passes_the_ask_guard_before_saving(monkeypatch):
    client, session_id, view_id = _started(monkeypatch)
    plan = {**PREFETCH_PLAN, "ask": ASK}
    prefetch_orch = _orch(plan)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: prefetch_orch)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: _ui(SOURCE))
    answer = invoke(
        get_action("explore_prefetch"),
        _ctx(client),
        _prefetch_params(session_id, view_id, "Glia", gesture="beside"),
    )
    assert answer["ok"] is True
    assert prefetch.wait_idle(2.0)
    ExploreStore(client, "u1").update_session(
        session_id, {"asks": {"asks_shown": 2, "asks_answered": 0}}
    )

    unused_orch = FakeLLM(json_response=plan)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: unused_orch)
    monkeypatch.setattr(
        agent,
        "get_explore_web_llm",
        lambda: _ui(
            tokens=[
                'root = Page([t, s])\n',
                't = Text("**Fast.** Neurons signal fast.")\n',
                's = Text("Old idea.")',
            ]
        ),
    )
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
    assert unused_orch.calls == []
    assert events[-1]["type"] == "done"
    assert events[-1]["view"]["ask"] is None
    assert client.rows("explore_sessions")[0]["asks"] == {"asks_shown": 2, "asks_answered": 0}
