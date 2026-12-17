"""Explore mode: actions, agents, Monid tools and the SSE stream, all with fakes."""

from __future__ import annotations

import json
import time
from typing import Any

import httpx
import pytest
from fastapi import HTTPException

from app.actions import get_action, invoke
from app.actions.explore import ExploreStreamParams, stream_explore
from app.agents import openui
from app.explore import agent, monid
from app.explore import stream as explore_stream_module
from app.explore.monid import MonidClient
from tests.fakes import FakeLLM
from tests.test_chat_tools import _Client, _ctx

SOURCE = (
    'root = Page([t, s])\n'
    't = Text("**Fast.** Neurons signal fast.")\n'
    's = Text("Old idea.")'
)
SOURCE2 = 'root = Page([t])\nt = Text("A stronger view of the synapse.")'
REWRITTEN = 's = Text("New idea.")'
DIAGRAM_SOURCE = (
    'root = Page([t, d])\n'
    't = Text("**Fast.** Neurons signal fast.")\n'
    'd = Diagram("Synapse", "Draw a synapse.", "caption")'
)
DRAWN_SVG = (
    '<svg viewBox="0 0 640 200">'
    '<rect class="diagram-part" x="10" y="10" width="120" height="40"/>'
    '<text class="diagram-label" x="20" y="35">Synapse</text>'
    '</svg>'
)


@pytest.fixture(autouse=True)
def _clear_explore_find_cache():
    agent.clear_find_cache()
    yield
    agent.clear_find_cache()


class RecordingLLM(FakeLLM):
    """A fake model that logs when it is called, to check the event order against model calls."""

    def __init__(self, log: list[tuple[str, str, float]], label: str, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.log = log
        self.label = label

    def _record(self, kind: str) -> None:
        self.log.append((self.label, kind, time.monotonic()))

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        self._record("json")
        return super().complete_json(system, user)

    def complete_with_tools(self, system, user, tools, run_tool) -> dict[str, Any]:
        self._record("tools")
        return super().complete_with_tools(system, user, tools, run_tool)

    def stream_with_tools(self, system, user, tools, run_tool, max_rounds=50):
        self._record("stream")
        return super().stream_with_tools(system, user, tools, run_tool, max_rounds)

    def complete_text(self, system: str, user: str) -> str:
        self._record("text")
        return super().complete_text(system, user)

REGIONS = [
    {"id": "molecules", "title": "Molecules", "icon": "flask"},
    {"id": "cells", "title": "Cells", "icon": "brain"},
    {"id": "circuits", "title": "Circuits", "icon": "network"},
    {"id": "behaviour", "title": "Behaviour", "icon": "users"},
]

START_PLAN: dict[str, Any] = {
    "title": "How neurons talk",
    "icon": "brain",
    "region": "cells",
    "summary": "Signals cross the synapse.",
    "brief": "Lead with a Figure of a synapse; one bold line on speed.",
    "sources": [
        {
            "title": "A real paper",
            "url": "https://example.com/paper",
            "kind": "paper",
            "via": "monid/exa/search",
            "provider": "exa",
        }
    ],
    "related": [
        {"title": "Glia", "icon": "brain", "relation": "part_of", "blurb": "Support cells that feed and insulate neurons."},
        {"title": "Receptors", "icon": "flask", "relation": "leads_to", "blurb": "Proteins that catch the signal on the other side."},
    ],
    "ghosts": [{"title": "Dopamine", "icon": "flask", "region": "cells", "relation": "related"}],
    "regions": REGIONS,
}

DEEPER_PLAN: dict[str, Any] = {
    "title": "Inside the synapse",
    "icon": "flask",
    "region": "cells",
    "summary": "Vesicles and receptors.",
    "brief": "Show the steps of release and reception.",
    "sources": [],
    "related": [{"title": "Receptors", "icon": "brain", "relation": "part_of", "blurb": "Proteins that catch neurotransmitters."}],
    "ghosts": [],
}

REWRITE_PLAN: dict[str, Any] = {
    "title": "A different title the view keeps",
    "icon": "flask",
    "region": "molecules",
    "summary": "A changed summary.",
    "brief": "Make the sentence punchier and keep the bold heading.",
    "sources": [],
    "related": [],
    "ghosts": [],
}


def _wire(monkeypatch, orchestrator: FakeLLM, ui: FakeLLM) -> None:
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)


def _parse(chunks: list[str]) -> list[dict[str, Any]]:
    events = []
    for chunk in chunks:
        if chunk.startswith(":"):
            continue
        assert chunk.startswith("data: ") and chunk.endswith("\n\n"), chunk
        data = json.loads(chunk[6:].strip())
        assert "type" in data
        events.append(data)
    return events


def _monid_transport(seen: list[dict[str, Any]]):
    state = {"polls": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        seen.append({"path": path, "auth": request.headers.get("authorization")})
        if path == "/v1/discover/endpoints":
            body = json.loads(request.content)
            assert body["q"] == "recent papers on synapses"
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "provider": "exa",
                            "endpoint": "/search",
                            "displayName": "Web search",
                            "price": {"type": "PER_CALL", "amount": {"value": 0.01, "currency": "USD"}},
                        }
                    ],
                    "total": 1,
                },
            )
        if path == "/v1/inspect":
            body = json.loads(request.content)
            assert body == {"provider": "exa", "endpoint": "/search"}
            return httpx.Response(
                200,
                json={
                    "provider": "exa",
                    "endpoint": "/search",
                    "price": {"type": "PER_CALL", "amount": {"value": 0.01, "currency": "USD"}},
                    "input": {"body": {"type": "object"}},
                },
            )
        if path == "/v1/run":
            body = json.loads(request.content)
            assert body["provider"] == "exa"
            assert body["endpoint"] == "/search"
            assert body["input"] == {"body": {"query": "synapse"}}
            assert body["maxCost"] == 0.05
            return httpx.Response(202, json={"runId": "run1", "status": "READY"})
        if path == "/v1/runs/run1":
            state["polls"] += 1
            if state["polls"] == 1:
                return httpx.Response(200, json={"runId": "run1", "status": "RUNNING"})
            return httpx.Response(
                200,
                json={
                    "runId": "run1",
                    "status": "COMPLETED",
                    "output": {"results": [{"title": "A real paper"}]},
                    "cost": {"value": 0.01, "currency": "USD"},
                    "providerResponse": {"httpStatus": 200},
                },
            )
        return httpx.Response(404, json={"code": 404, "message": "nope", "errorCode": "NOT_FOUND"})

    return httpx.MockTransport(handler)


def _orch(plan: dict[str, Any], rounds=None) -> FakeLLM:
    return FakeLLM(json_response=plan, tool_rounds=rounds or [])


def _ui(text: str = SOURCE, tokens: list[str] | None = None) -> FakeLLM:
    llm = FakeLLM(text_response=text)
    if tokens is not None:
        llm.stream_tokens = tokens
    return llm


def _start(client: _Client, monkeypatch, *, api_client: MonidClient | None = None, user_id="u1"):
    """Start a session in the non-streaming path and return (session, view, store rows)."""
    orchestrator = _orch(START_PLAN)
    ui = _ui(SOURCE)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: api_client)
    return invoke(get_action("explore_start"), _ctx(client, user_id=user_id), {"topic": "neuroscience"})


def test_provisional_plan_is_emitted_before_any_llm_call(monkeypatch):
    client = _Client()
    log: list[tuple[str, str, float]] = []
    orchestrator = RecordingLLM(log, "orch", json_response=START_PLAN)
    ui = RecordingLLM(log, "ui", text_response=SOURCE)
    ui.stream_tokens = ['root = Page([t, s])\n', 't = Text("**Fast.** Neurons signal fast.")\n', 's = Text("Old idea.")']
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    run = explore_stream_module._prepare(
        _ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience")
    )
    generator = explore_stream_module.events(run)
    started = time.monotonic()
    first = json.loads(next(generator)[6:].strip())
    second = json.loads(next(generator)[6:].strip())
    provisional_at = time.monotonic()

    assert first["type"] == "session"
    assert second["type"] == "plan"
    assert second["view"]["provisional"] is True
    assert second["view"]["title"] == "neuroscience"
    assert log == []  # no model has been called yet
    assert provisional_at - started < 2.0

    rest = _parse(list(generator))
    model_calls = [entry for entry in log if entry[0] in ("orch", "ui")]
    assert model_calls and model_calls[0][0] == "orch"
    assert provisional_at <= model_calls[0][2]
    assert any(event["type"] == "done" for event in rest)

    # The final plan keeps the provisional id and replaces the title in place.
    final_plan = next(event["view"] for event in rest if event["type"] == "plan")
    assert final_plan["id"] == second["view"]["id"]
    assert final_plan["title"] == "How neurons talk"
    assert final_plan["provisional"] is False


class SlowMonid:
    """A Monid client that takes long enough for statuses to be observed while it works."""

    def __init__(self) -> None:
        self.log: list[tuple[str, float]] = []

    def discover(self, query: str, limit: int = 5) -> dict[str, Any]:
        self.log.append(("discover_start", time.monotonic()))
        time.sleep(0.15)
        self.log.append(("discover_end", time.monotonic()))
        return {
            "items": [{"provider": "exa", "endpoint": "/search", "displayName": "Web search"}],
            "total": 1,
        }

    def inspect(self, provider: str, endpoint: str) -> dict[str, Any]:
        return {"provider": provider, "endpoint": endpoint, "input": {"body": {"type": "object"}}}

    def run(self, provider: str, endpoint: str, input: dict[str, Any], max_cost: float | None = None):
        self.log.append(("run_start", time.monotonic()))
        time.sleep(0.15)
        self.log.append(("run_end", time.monotonic()))
        return {
            "status": "COMPLETED",
            "output": {"results": [{"title": "A real paper", "url": "https://example.com/paper"}]},
            "cost": 0.01,
            "httpStatus": 200,
        }


def test_statuses_and_sources_arrive_live_while_slow_orchestrator_runs(monkeypatch):
    client = _Client()
    slow = SlowMonid()
    orchestrator = _orch(
        START_PLAN,
        rounds=[
            [
                ("find_tools", {"query": "slow discovery query"}),
                ("run_tool", {"provider": "exa", "endpoint": "/search", "input": {"body": {"query": "synapse"}}}),
            ]
        ],
    )
    class SlowTokens(FakeLLM):
        def stream_with_tools(self, system, user, tools, run_tool, max_rounds=50):
            self.calls.append(("stream", system, user))
            self.offered_tools.append([t["function"]["name"] for t in tools])
            for piece in self.stream_tokens:
                time.sleep(0.2)
                yield {"type": "token", "text": piece}

    ui = SlowTokens(text_response=SOURCE)
    ui.stream_tokens = ['root = Page([t, s])\n', 't = Text("**Fast.** Neurons signal fast.")\n', 's = Text("Old idea.")']
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: slow)

    run = explore_stream_module._prepare(
        _ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience")
    )
    received: list[tuple[float, dict[str, Any]]] = []
    for chunk in explore_stream_module.events(run):
        received.append((time.monotonic(), json.loads(chunk[6:].strip())))
    events = [event for _, event in received]
    types = [event["type"] for event in events]

    statuses = [(at, event) for at, event in received if event["type"] == "status"]
    sources = [(at, event) for at, event in received if event["type"] == "source"]
    final_plan_at, final_plan_event = next(
        (at, event) for at, event in received if event["type"] == "plan" and event["view"]["provisional"] is False
    )
    first_token_at = next(at for at, event in received if event["type"] == "token")
    done_at = next(at for at, event in received if event["type"] == "done")
    provisional_plan = next(event["view"] for event in events if event["type"] == "plan" and event["view"]["provisional"])

    marks = dict(slow.log)
    assert len(statuses) == 2
    assert statuses[0][1]["text"] == "Searching slow discovery query · Monid"
    assert statuses[1][1]["text"] == "Reading Web search · Monid"
    assert all("/" not in status[1]["text"] for status in statuses)
    # The fast plan arrives and the view starts streaming before the slow tool loop finishes.
    assert final_plan_at < first_token_at < done_at
    assert final_plan_at < marks["discover_end"]
    # A status reaches the client before the slow call it announces has returned.
    assert statuses[0][0] < marks["discover_end"]
    assert statuses[1][0] < marks["run_end"]
    # The real source comes back live while the view streams, before done.
    assert len(sources) == 1
    assert sources[0][1]["source"]["url"] == "https://example.com/paper"
    assert sources[0][0] < done_at
    assert sources[0][1]["source"] == START_PLAN["sources"][0]
    # The provisional header was replaced with the fast planner's title, same final id.
    assert provisional_plan["title"] == "neuroscience"
    assert final_plan_event["view"]["title"] == "How neurons talk"
    assert final_plan_event["view"]["id"] == provisional_plan["id"]
    assert types[:2] == ["session", "plan"]
    assert types.index("plan", 1) < types.index("token")
    assert "error" not in types


def test_visual_event_after_done_draws_a_diagram_brief(monkeypatch):
    client = _Client()
    orchestrator = _orch(START_PLAN)
    ui = _ui(tokens=['root = Page([t, d])\n', 't = Text("**Fast.** Neurons signal fast.")\n', 'd = Diagram("Synapse", "Draw a synapse.", "caption")'])
    ui.text_response = DRAWN_SVG
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    events = _parse(list(stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience"))))
    types = [event["type"] for event in events]
    assert "error" not in types
    # It is built while the view is written: it arrives with `done`, or in a `visual` after it.
    visual = next(
        event for event in reversed(events) if event["type"] in ("done", "visual")
    )["view"]
    drawing = next(expr for name, expr in openui.statements(visual["source"]) if name == "d")
    assert drawing.args[3] == DRAWN_SVG
    row = client.rows("explore_views")[0]
    assert row["source"] == visual["source"]
    # The drawing model got the diagram's brief.
    assert any("Draw a synapse." in call[2] for call in ui.calls if call[0] == "text")


def test_draw_failure_leaves_the_view_and_still_dones(monkeypatch, caplog):
    client = _Client()
    orchestrator = _orch(START_PLAN)
    ui = _ui(tokens=['root = Page([t, d])\n', 't = Text("**Fast.** Neurons signal fast.")\n', 'd = Diagram("Synapse", "Draw a synapse.", "caption")'])
    ui.text_response = ["not a drawing", "still not a drawing"]
    orchestrator.text_response = ["nope", "still nope"]
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    with caplog.at_level("WARNING"):
        events = _parse(list(stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience"))))
    types = [event["type"] for event in events]
    assert "error" not in types
    assert "visual" not in types
    # A "building the piece" status may still follow `done` while the failed drawing settles.
    assert [kind for kind in types if kind != "status"][-1] == "done"
    done = next(event for event in events if event["type"] == "done")["view"]
    assert done["source"] == DIAGRAM_SOURCE
    assert client.rows("explore_views")[0]["source"] == DIAGRAM_SOURCE
    assert "was not drawn" in caplog.text or "dropped" in caplog.text


def test_provisional_title_for_a_related_item_uses_its_title(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]
    orchestrator = _orch(DEEPER_PLAN)
    ui = _ui(tokens=['root = Page([t])\n', 't = Text("A stronger view of the synapse.")'])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    run = explore_stream_module._prepare(
        _ctx(client),
        ExploreStreamParams(
            session_id=session_id,
            from_view_id=first_id,
            gesture="deeper",
            piece={"kind": "related", "ref": "Glia", "text": "Glia"},
        ),
    )
    events = _parse(list(explore_stream_module.events(run)))
    provisional = events[0]["view"]
    final_plan = events[1]["view"]
    assert provisional["provisional"] is True
    assert provisional["title"] == "Glia"
    assert final_plan["provisional"] is False
    assert final_plan["title"] == "Inside the synapse"
    assert final_plan["id"] == provisional["id"]


def test_monid_call_cap_timeout_and_find_tools_cache(monkeypatch):
    client = _Client()
    store = agent.ExploreStore(client, "u1")
    session_id = store.create_session(topic="neuroscience")["id"]

    class CountingClient:
        def __init__(self) -> None:
            self.discoveries: list[str] = []

        def discover(self, query: str, limit: int = 5) -> dict[str, Any]:
            self.discoveries.append(query)
            return {
                "items": [{"provider": "exa", "endpoint": "/search", "displayName": "Web search"}],
                "total": 1,
            }

    counting = CountingClient()
    tools = agent.MonidTools(
        counting,
        max_cost=0.05,
        budget_left=1.0,
        store=store,
        session_id=session_id,
        statuses=[],
        max_lookups=3,
    )
    first = tools("find_tools", {"query": "recent papers on synapses"})
    second = tools("find_tools", {"query": "recent papers on synapses"})
    assert first == second
    assert counting.discoveries == ["recent papers on synapses"]
    assert tools("find_tools", {"query": "a third query"}).startswith("{")
    # The fourth call is refused before touching Monid.
    refused = tools("find_tools", {"query": "a fourth query"})
    assert "looked for tools enough" in refused
    assert len(counting.discoveries) == 2
    # Looking never uses up the runs: one still goes through to the client's side.
    assert "tool runs" not in tools("run_tool", {})

    class SlowClient:
        def discover(self, query: str, limit: int = 5) -> dict[str, Any]:
            time.sleep(0.3)
            return {"items": [], "total": 0}

        def run(self, *args, **kwargs):
            return {"status": "COMPLETED", "output": {}}

    slow_tools = agent.MonidTools(
        SlowClient(),
        max_cost=0.05,
        budget_left=1.0,
        store=store,
        session_id=session_id,
        statuses=[],
        call_timeout=0.05,
    )
    started = time.monotonic()
    timed_out = slow_tools("find_tools", {"query": "slow query"})
    assert "took too long" in timed_out
    assert time.monotonic() - started < 0.25


def test_explore_profile_reports_saved_prefs_and_defaults(monkeypatch):
    client = _Client()
    action = get_action("explore_profile")
    assert action.method == "GET" and action.read_only
    assert action.min_role == "student" and not action.tool and not action.mcp
    assert invoke(action, _ctx(client), {}) == {"prefs": {}, "has_prefs": False}

    invoke(get_action("explore_prefs"), _ctx(client), {"prefs": {"visual": True, "depth": "deep"}})
    assert invoke(action, _ctx(client), {}) == {
        "prefs": {"visual": True, "depth": "deep"},
        "has_prefs": True,
    }
    assert invoke(action, _ctx(client, user_id="u2"), {}) == {"prefs": {}, "has_prefs": False}
    # A saved empty preference set still counts as having chosen one.
    invoke(get_action("explore_prefs"), _ctx(client, user_id="u2"), {"prefs": {}})
    assert invoke(action, _ctx(client, user_id="u2"), {})["has_prefs"] is True


# -- start, Monid, stream order ----------------------------------------------------------------


def test_stream_start_event_order_with_monid_tools(monkeypatch, caplog):
    client = _Client()
    seen: list[dict[str, Any]] = []
    api = MonidClient("test-key", "https://api.monid.ai", transport=_monid_transport(seen), poll_interval=0)
    orchestrator = _orch(
        START_PLAN,
        rounds=[
            [
                ("find_tools", {"query": "recent papers on synapses"}),
                ("tool_input", {"provider": "exa", "endpoint": "/search"}),
                ("run_tool", {"provider": "exa", "endpoint": "/search", "input": {"body": {"query": "synapse"}}}),
            ]
        ],
    )
    ui = _ui(tokens=['root = Page([t, s])\n', 't = Text("**Fast.** Neurons signal fast.")\n', 's = Text("Old idea.")'])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: api)

    events = _parse(list(stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience"))))
    types = [event["type"] for event in events]

    assert types[0] == "session"
    assert types[1] == "plan"
    final_plan_event = next(
        e for e in events if e["type"] == "plan" and e["view"]["provisional"] is False
    )
    final_plan_index = events.index(final_plan_event)
    assert final_plan_index < types.index("token")
    assert [name for name in types if name == "status"] == ["status"] * 3
    assert "meta" in types and "done" in types
    # Sources arrive live during the stream or as a late update after done.
    assert "source" in types or "update" in types

    first_session = events[0]["session"]
    session = next(e["session"] for e in events if e["type"] == "session" and e["session"]["regions"])
    provisional = events[1]["view"]
    final_plan = final_plan_event["view"]
    assert first_session["topic"] == "neuroscience"
    assert first_session["regions"] == []
    assert first_session["prefs"] == {}
    assert first_session["trail"][-1] == provisional["id"] == final_plan["id"]
    assert provisional["provisional"] is True
    assert provisional["title"] == "neuroscience"
    assert final_plan["provisional"] is False
    assert final_plan["title"] == "How neurons talk"
    assert final_plan["icon"] == "brain" and final_plan["region"] == "cells"
    assert session["topic"] == "neuroscience"
    assert session["prefs"] == {}
    assert len(session["regions"]) == 4
    assert session["trail"][-1] == final_plan["id"]
    assert final_plan["edge"] == "start" and final_plan["parent_id"] is None

    assert orchestrator.offered_tools[0] == ["find_tools", "tool_input", "run_tool"]
    assert ui.offered_tools[0] == []
    assert seen[0]["auth"] == "Bearer test-key"
    assert [s["path"] for s in seen[:3]] == ["/v1/discover/endpoints", "/v1/inspect", "/v1/run"]
    assert seen[-1]["path"] == "/v1/runs/run1"
    assert "Monid tools are available" in orchestrator.calls[0][2]
    assert any("Web search" in result for result in orchestrator.tool_results)

    meta = next(e for e in events if e["type"] == "meta")
    assert meta["summary"] == "Signals cross the synapse."
    assert meta["related"][0]["title"] == "Glia"
    assert meta["ghosts"][0]["from"] == final_plan["id"]

    done_events = [e for e in events if e["type"] == "done"]
    assert len(done_events) == 1
    done = done_events[0]["view"]
    assert done["id"] == final_plan["id"]
    assert done["source"] == SOURCE
    late = [e["view"] for e in events if e["type"] == "update"]
    if late:
        done = late[-1]
    assert done["sources"] == START_PLAN["sources"]
    assert done["edge"] == "start"
    row = client.rows("explore_sessions")[0]
    assert float(row["cost_usd"]) == pytest.approx(0.01)


def test_start_non_streaming_shapes_and_prompt(monkeypatch):
    client = _Client()
    orchestrator = _orch(START_PLAN)
    ui = _ui(SOURCE)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    result = invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience", "prefs": {"visual": True}})
    session, view = result["session"], result["view"]

    assert session["topic"] == "neuroscience"
    assert session["prefs"] == {"visual": True}
    assert [r["id"] for r in session["regions"]] == ["molecules", "cells", "circuits", "behaviour"]
    assert session["trail"] == [view["id"]]
    assert view["session_id"] == session["id"]
    assert view["parent_id"] is None and view["edge"] == "start"
    assert view["title"] == "How neurons talk" and view["icon"] == "brain"
    assert view["region"] == "cells"
    assert view["source"] == SOURCE
    assert view["sources"] == START_PLAN["sources"]
    assert view["related"] == START_PLAN["related"]
    assert view["known"] is False and view["position"] is None

    # The orchestrator prompt is Explore: no tutoring, preferences respected, real sources only.
    system, user = orchestrator.calls[0][1], orchestrator.calls[0][2]
    assert "Exploration, not tutoring" in system
    assert "no quizzes" in system
    assert "visual" in user
    assert "neuroscience" in user
    # The UI prompt uses the catalogue prompt and the Explore view rules.
    ui_system, ui_user = ui.calls[0][1], ui.calls[0][2]
    assert "root = Page" in ui_system and "Component Signatures" in ui_system
    assert "exploration, not tutoring" in ui_system
    assert "Lead with a Figure of a synapse" in ui_user
    assert "https://example.com/paper" in ui_user


def test_no_key_offers_no_monid_tools_and_still_works(monkeypatch):
    client = _Client()
    orchestrator = _orch({**START_PLAN, "sources": []})
    ui = _ui(SOURCE2)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    result = invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})

    assert orchestrator.offered_tools == []
    assert orchestrator.calls[0][0] == "json"
    assert "Monid tools are not available" in orchestrator.calls[0][2]
    assert result["view"]["source"] == SOURCE2
    assert result["view"]["sources"] == []


def test_session_budget_drops_tools_and_logs(monkeypatch, caplog):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    view_id = started["view"]["id"]
    client.table("explore_sessions").update({"cost_usd": 1.0}).eq("id", session_id).execute()

    orchestrator = _orch(DEEPER_PLAN)
    ui = _ui(SOURCE2)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    # Even with a key configured, the budget check must drop the tools.
    api = MonidClient("test-key", "https://api.monid.ai", transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    monkeypatch.setattr(monid, "get_monid", lambda: api)

    with caplog.at_level("WARNING"):
        result = invoke(
            get_action("explore_step"),
            _ctx(client),
            {"session_id": session_id, "from_view_id": view_id, "gesture": "deeper"},
        )

    assert orchestrator.offered_tools == []
    assert orchestrator.calls[0][0] == "json"
    assert "budget" in caplog.text.lower()
    assert result["view"]["edge"] == "deeper"


# -- deeper and replace-one-statement ----------------------------------------------------------


def test_deeper_creates_a_child_view_and_extends_trail(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]

    orchestrator = _orch(DEEPER_PLAN)
    ui = _ui(SOURCE2)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    result = invoke(
        get_action("explore_step"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": first_id,
            "gesture": "deeper",
            "piece": {"kind": "block", "ref": "t", "text": "Neurons signal fast."},
            "text": "Explain the synapse.",
        },
    )
    view = result["view"]
    assert "replaced" not in result
    assert view["id"] != first_id
    assert view["parent_id"] == first_id
    assert view["edge"] == "deeper"
    assert view["title"] == "Inside the synapse"
    assert view["region"] == "cells"
    assert view["source"] == SOURCE2
    assert len(client.rows("explore_views")) == 2
    session = client.rows("explore_sessions")[0]
    assert session["trail"] == [first_id, view["id"]]
    assert "Explain the synapse." in orchestrator.calls[0][2]
    assert "Neurons signal fast." in orchestrator.calls[0][2]


@pytest.mark.parametrize("gesture", ["rewrite", "what_if"])
def test_replace_one_statement_keeps_view_id_and_other_statements(monkeypatch, gesture):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]

    orchestrator = _orch(REWRITE_PLAN)
    ui = _ui(REWRITTEN)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    result = invoke(
        get_action("explore_step"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": first_id,
            "gesture": gesture,
            "piece": {"kind": "block", "ref": "s", "text": "Old idea."},
            "text": "Make it about a new idea.",
        },
    )

    assert result["replaced"] is True
    view = result["view"]
    assert view["id"] == first_id
    assert view["title"] == "How neurons talk"  # metadata stays the same
    assert view["summary"] == "Signals cross the synapse."
    assert view["source"] == (
        'root = Page([t, s])\n'
        't = Text("**Fast.** Neurons signal fast.")\n'
        's = Text("New idea.")'
    )
    assert len(client.rows("explore_views")) == 1
    assert "Statement name to replace: s" in ui.calls[0][2]
    assert 's = Text("Old idea.")' in ui.calls[0][2]


def test_fine_piece_grain_and_locator_reach_both_prompts(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]

    orchestrator = _orch(REWRITE_PLAN)
    ui = _ui(REWRITTEN)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    result = invoke(
        get_action("explore_step"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": first_id,
            "gesture": "rewrite",
            "piece": {
                "kind": "block",
                "ref": "s",
                "text": "Old idea.",
                "grain": "cell",
                "locator": "r0:c1",
                "label": "Old idea.",
            },
            "text": "Change this cell.",
        },
    )
    assert result["replaced"] is True
    assert '"grain": "cell"' in orchestrator.calls[0][2]
    assert '"locator": "r0:c1"' in orchestrator.calls[0][2]
    assert "cell at r0:c1" in ui.calls[0][2]
    assert result["view"]["source"].endswith('s = Text("New idea.")')


def test_text_span_piece_replaces_its_statement_and_titles_deeper_by_its_label(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]

    orchestrator = _orch(REWRITE_PLAN)
    ui = _ui(REWRITTEN)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    result = invoke(
        get_action("explore_step"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": first_id,
            "gesture": "what_if",
            "piece": {
                "kind": "span",
                "ref": "s",
                "text": "Old idea",
                "grain": "text",
                "label": "Old idea",
            },
            "text": "Make it new.",
        },
    )
    assert result["replaced"] is True
    assert result["view"]["source"].endswith('s = Text("New idea.")')

    run = explore_stream_module._prepare(
        _ctx(client),
        ExploreStreamParams(
            session_id=session_id,
            from_view_id=first_id,
            gesture="deeper",
            piece={"kind": "span", "ref": "s", "text": "Old idea", "grain": "text", "label": "Old idea"},
        ),
    )
    assert agent.provisional_target(run).title == "Old idea"


def test_replace_one_statement_streams_only_the_statement(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]

    orchestrator = _orch(REWRITE_PLAN)
    ui = _ui(tokens=['s = Text("New ', 'idea.")'])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    events = _parse(
        list(
            stream_explore(
                _ctx(client),
                ExploreStreamParams(
                    session_id=session_id,
                    from_view_id=first_id,
                    gesture="rewrite",
                    piece={"kind": "block", "ref": "s", "text": "Old idea."},
                    text="Make it about a new idea.",
                ),
            )
        )
    )
    types = [event["type"] for event in events]
    assert "session" not in types
    assert types == ["plan", "plan", "token", "meta", "done"]
    assert events[0]["view"]["provisional"] is True
    assert events[1]["view"]["provisional"] is False
    assert events[-1]["view"]["id"] == first_id
    assert events[-1]["view"]["source"].endswith('s = Text("New idea.")')
    token = next(event for event in events if event["type"] == "token")
    assert token["text"] == 's = Text("New idea.")'



# -- user isolation, prefs, known, delete ------------------------------------------------------


def test_sessions_and_views_are_private_to_their_user(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch, user_id="u1")
    session_id = started["session"]["id"]
    view_id = started["view"]["id"]
    other = _ctx(client, user_id="u2")

    assert invoke(get_action("explore_sessions"), other, {}) == []
    for name, args in [
        ("explore_session", {"session_id": session_id}),
        ("explore_step", {"session_id": session_id, "gesture": "deeper"}),
        ("explore_delete", {"session_id": session_id}),
        ("explore_known", {"view_id": view_id, "known": True}),
    ]:
        with pytest.raises(HTTPException) as exc:
            invoke(get_action(name), other, args)
        assert exc.value.status_code == 404
    with pytest.raises(HTTPException) as exc:
        stream_explore(other, ExploreStreamParams(session_id=session_id, gesture="deeper"))
    assert exc.value.status_code == 404

    # The owner still sees everything.
    listed = invoke(get_action("explore_sessions"), _ctx(client), {})
    assert [(row["id"], row["topic"], row["views"]) for row in listed] == [
        (session_id, "neuroscience", 1)
    ]
    detail = invoke(get_action("explore_session"), _ctx(client), {"session_id": session_id})
    assert detail["session"]["id"] == session_id and detail["views"][0]["id"] == view_id


def test_prefs_merge_and_become_defaults_for_new_sessions(monkeypatch):
    client = _Client()
    _wire(monkeypatch, _orch(START_PLAN), _ui(SOURCE))
    invoke(get_action("explore_prefs"), _ctx(client), {"prefs": {"visual": True, "depth": {"level": "deep"}}})
    merged = invoke(
        get_action("explore_prefs"),
        _ctx(client),
        {"prefs": {"depth": {"pace": "slow"}, "pace": "fast"}},
    )
    assert merged["prefs"] == {"visual": True, "depth": {"level": "deep", "pace": "slow"}, "pace": "fast"}
    assert invoke(get_action("explore_prefs"), _ctx(client, user_id="u2"), {"prefs": {}})["prefs"] == {}

    result = invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})
    assert result["session"]["prefs"] == merged["prefs"]


def test_known_and_delete_session(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    view_id = started["view"]["id"]

    marked = invoke(get_action("explore_known"), _ctx(client), {"view_id": view_id, "known": True})
    assert marked["view"]["known"] is True
    assert invoke(get_action("explore_session"), _ctx(client), {"session_id": session_id})["views"][0]["known"] is True

    assert invoke(get_action("explore_delete"), _ctx(client), {"session_id": session_id}) == {"ok": True}
    assert invoke(get_action("explore_sessions"), _ctx(client), {}) == []
    assert client.rows("explore_views") == []
    with pytest.raises(HTTPException) as exc:
        invoke(get_action("explore_session"), _ctx(client), {"session_id": session_id})
    assert exc.value.status_code == 404


def test_stream_errors_are_short_and_do_not_leak(monkeypatch):
    client = _Client()
    orchestrator = _orch(START_PLAN)
    ui = _ui()
    ui.stream_tokens = ['root = Page([t])\n', 't = Text("oops']
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    events = _parse(list(stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience"))))
    assert events[-1]["type"] == "error"
    assert "ParseError" not in events[-1]["message"]
    assert client.rows("explore_views") == []
    assert client.rows("explore_sessions") == []


def test_monid_errors_become_short_tool_results(monkeypatch):
    client = _Client()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/run":
            return httpx.Response(402, json={"code": 402, "message": "no funds", "errorCode": "WALLET_INSUFFICIENT_FUNDS"})
        return httpx.Response(404, json={"code": 404, "message": "no", "errorCode": "NOT_FOUND"})

    api = MonidClient("k", "https://api.monid.ai", transport=httpx.MockTransport(handler))
    store = agent.ExploreStore(client, "u1")
    session_id = store.create_session(topic="neuroscience")["id"]
    tools = agent.MonidTools(
        api,
        max_cost=0.05,
        budget_left=1.0,
        store=store,
        session_id=session_id,
        statuses=[],
    )
    reply = tools("run_tool", {"provider": "p", "endpoint": "/e", "input": {}})
    assert "wallet" in reply.lower() and "enough funds" in reply.lower()
    assert "HTTP 402" not in reply
    # 429 and MAX_COST have clear messages too.
    assert "rate limited" in api._error(httpx.Response(429, headers={"retry-after": "3"}), 0.05).args[0].lower()
    cost_err = api._error(httpx.Response(400, json={"code": 400, "message": "estimate", "errorCode": "MAX_COST_EXCEEDED"}), 0.05)
    assert "per-run limit" in str(cost_err) and "$0.05" in str(cost_err)


def test_monid_run_asks_for_sliced_output_and_reads_reported_cost():
    seen: list[tuple[str, str, dict[str, str]]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, request.url.path, dict(request.url.params)))
        if request.url.path == "/v1/run":
            return httpx.Response(
                200,
                json={
                    "runId": "r1",
                    "status": "COMPLETED",
                    "output": {"ok": True},
                    "billing": {"reportedCost": {"value": 15000, "unit": "MICRO_DOLLAR"}},
                },
            )
        return httpx.Response(404, json={})

    api = MonidClient("k", "https://api.monid.ai", transport=httpx.MockTransport(handler))
    result = api.run("exa", "/search", {"body": {"q": "x"}}, max_cost=0.05)
    assert result["cost"] == pytest.approx(0.015)
    assert seen == [
        ("POST", "/v1/run", {"output": "slice", "outputMaxBytes": "24000"}),
    ]


def test_monid_poll_also_requests_sliced_output():
    seen: list[tuple[str, dict[str, str]]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.url.path, dict(request.url.params)))
        if request.url.path == "/v1/run":
            return httpx.Response(202, json={"runId": "r2", "status": "READY"})
        if request.url.path == "/v1/runs/r2":
            return httpx.Response(
                200,
                json={
                    "runId": "r2",
                    "status": "COMPLETED",
                    "output": {"ok": True},
                    "cost": {"value": 0.01, "currency": "USD"},
                },
            )
        return httpx.Response(404, json={})

    api = MonidClient(
        "k",
        "https://api.monid.ai",
        transport=httpx.MockTransport(handler),
        poll_interval=0,
    )
    result = api.run("exa", "/search", {}, max_cost=0.05)
    assert result["cost"] == pytest.approx(0.01)
    assert seen == [
        ("/v1/run", {"output": "slice", "outputMaxBytes": "24000"}),
        ("/v1/runs/r2", {"output": "slice", "outputMaxBytes": "24000"}),
    ]


def test_sources_v3_fields_are_extracted_and_normalized():
    output = {
        "results": [
            {
                "title": "An image",
                "url": "https://example.com/page",
                "description": "x" * 300,
                "imageUrl": "https://cdn.example.com/a.jpg",
                "kind": "image",
            },
            {
                "title": "Thumbnail fallback",
                "url": "https://example.com/two",
                "og:image": "http://insecure.example/x.jpg",
                "thumbnail": "https://cdn.example.com/b.png",
                "snippet": "  short   snippet ",
            },
            {
                "title": "Images list",
                "url": "https://example.com/three",
                "images": ["http://bad.example/x.jpg", "https://cdn.example.com/c.webp"],
            },
            {
                "title": "Plain page",
                "url": "https://example.com/four",
                "image": "http://bad.example/y.jpg",
                "snippet": "hi there",
            },
        ]
    }
    sources = agent._sources_from_output(output, provider="exa", endpoint="/search")
    assert len(sources) == 4
    assert all(source["provider"] == "exa" for source in sources)
    assert all(source["via"] == "monid/exa/search" for source in sources)
    assert sources[0]["image"] == "https://cdn.example.com/a.jpg"
    assert len(sources[0]["snippet"]) == 200
    assert sources[1]["image"] == "https://cdn.example.com/b.png"
    assert sources[1]["snippet"] == "short snippet"
    assert sources[2]["image"] == "https://cdn.example.com/c.webp"
    assert "image" not in sources[3]
    assert "snippet" in sources[3] and sources[3]["snippet"] == "hi there"

    normalized = agent._normalize_sources(
        [
            {
                "title": "Paper",
                "url": "https://example.com/p",
                "kind": "paper",
                "via": "monid/exa/search",
                "image": "http://evil.example/x.jpg",
                "snippet": "y" * 250,
            },
            {
                "title": "Picture",
                "url": "https://example.com/i.jpg",
                "kind": "image",
                "via": "monid/img/fetch",
            },
            {
                "title": "Good",
                "url": "https://example.com/ok",
                "kind": "web",
                "via": "monid/exa/search",
                "provider": "exa",
                "image": "https://cdn.example.com/ok.png",
                "snippet": " fine ",
            },
        ]
    )
    assert normalized[0]["provider"] == "exa"
    assert "image" not in normalized[0]
    assert len(normalized[0]["snippet"]) == 200
    assert normalized[1]["provider"] == "img"
    assert normalized[1]["image"] == "https://example.com/i.jpg"
    assert normalized[2]["image"] == "https://cdn.example.com/ok.png"
    assert normalized[2]["snippet"] == "fine"


def test_human_monid_statuses_use_display_names_and_image_label():
    client = _Client()
    store = agent.ExploreStore(client, "u1")

    class ImageClient:
        def discover(self, query: str, limit: int = 5) -> dict[str, Any]:
            return {
                "items": [
                    {
                        "provider": "img",
                        "endpoint": "/fetch",
                        "displayName": "Image search",
                        "categories": ["images"],
                    }
                ],
                "total": 1,
            }

        def inspect(self, provider: str, endpoint: str) -> dict[str, Any]:
            return {"provider": provider, "endpoint": endpoint, "displayName": "Image search"}

        def run(self, provider: str, endpoint: str, input: dict[str, Any], max_cost=None):
            return {
                "status": "COMPLETED",
                "output": {
                    "url": "https://example.com/x",
                    "imageUrl": "https://cdn.example.com/x.jpg",
                },
                "cost": 0.0,
                "httpStatus": 200,
                "runId": "r",
            }

    statuses: list[str] = []
    session_id = store.create_session(topic="neuroscience")["id"]
    tools = agent.MonidTools(
        ImageClient(),
        max_cost=0.05,
        budget_left=1.0,
        store=store,
        session_id=session_id,
        statuses=statuses,
    )
    tools("find_tools", {"query": "synapse images"})
    tools("tool_input", {"provider": "img", "endpoint": "/fetch"})
    tools("run_tool", {"provider": "img", "endpoint": "/fetch", "input": {}})
    assert statuses == [
        "Searching synapse images · Monid",
        "Checking Image search · Monid",
        "Fetching an image · Monid",
    ]
    assert all("/" not in status for status in statuses)


def test_monid_run_cost_is_logged_with_session_total(monkeypatch, caplog):
    client = _Client()
    seen: list[dict[str, Any]] = []
    api = MonidClient("test-key", "https://api.monid.ai", transport=_monid_transport(seen), poll_interval=0)
    plan = {**START_PLAN, "sources": []}
    orchestrator = _orch(
        plan,
        rounds=[
            [
                (
                    "run_tool",
                    {"provider": "exa", "endpoint": "/search", "input": {"body": {"query": "synapse"}}},
                )
            ]
        ],
    )
    ui = _ui(SOURCE2)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: api)

    with caplog.at_level("INFO", logger="app.explore.agent"):
        invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})

    row = client.rows("explore_sessions")[0]
    assert float(row["cost_usd"]) == pytest.approx(0.01)
    messages = [record.getMessage() for record in caplog.records if "explore monid run" in record.getMessage()]
    assert messages
    assert "cost_usd=0.010000" in messages[0]
    assert "session_cost_usd=0.010000" in messages[0]
    assert "provider=exa" in messages[0]


def test_media_prompt_carries_images_and_removes_unknown_media(monkeypatch):
    client = _Client()
    image = "https://cdn.example.com/neuron.jpg"
    plan = {
        **START_PLAN,
        "sources": [
            {
                "title": "An image",
                "url": "https://example.com/image",
                "kind": "image",
                "via": "monid/img/fetch",
                "provider": "img",
                "image": image,
                "snippet": "A real neuron.",
            }
        ],
    }
    bad_source = (
        'root = Page([t, cards])\n'
        't = Text("![bad](https://evil.example/x.png) and ![ok](https://cdn.example.com/neuron.jpg)")\n'
        'cards = Cards([c1, c2])\n'
        f'c1 = Card("Good", "line", "https://example.com", "{image}")\n'
        'c2 = Card("Bad", "line", null, "https://evil.example/x.png")'
    )
    orchestrator = _orch(plan)
    ui = _ui(bad_source)
    api = MonidClient(
        "k",
        "https://api.monid.ai",
        transport=httpx.MockTransport(lambda r: httpx.Response(404, json={})),
    )
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: api)

    result = invoke(
        get_action("explore_start"),
        _ctx(client),
        {"topic": "neuroscience", "prefs": {"visual": True}},
    )
    system, user = orchestrator.calls[0][1], orchestrator.calls[0][2]
    assert "one real image" in system and "number/dataset" in system
    assert "always consider fetching one real image" in user
    ui_user = ui.calls[0][2]
    assert "Card(title, text?, href?, image?)" in ui_user
    assert image in ui_user

    source = result["view"]["source"]
    assert "evil.example" not in source
    assert image in source
    statements = dict(openui.statements(source))
    assert statements["c1"].args[3] == image
    assert len(statements["c2"].args) <= 2
    assert openui.parse(source).name == "Page"
    assert openui.problems(source) == []


def test_ui_agent_bad_root_retries_once_non_streaming(monkeypatch):
    client = _Client()
    orchestrator = _orch(START_PLAN)
    ui = _ui(['root = Text("not a page")', SOURCE])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    result = invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})
    assert result["view"]["source"] == SOURCE
    assert len([call for call in ui.calls if call[0] == "text"]) == 2


def test_finalize_source_drops_malformed_and_unknown_statements():
    raw = (
        'root = Page([t, bad, weird, kept])\n'
        't = Text("Hello.")\n'
        'bad = Text(\n'
        'weird = Fancy("x")\n'
        'kept = Text("Kept.")'
    )
    cleaned = agent.finalize_source(raw)
    assert "Fancy" not in cleaned
    statements = dict(openui.statements(cleaned))
    assert [block.name for block in statements["root"].args[0]] == ["t", "kept"]
    root = openui.parse(cleaned)
    assert root.name == "Page" and len(root.args[0]) == 2
    assert list(statements) == ["root", "t", "kept"]


def test_strict_check_drops_statements_that_break_the_schema(monkeypatch):
    client = _Client()
    raw = (
        'root = Page([t, c, f, g])\n'
        't = Text("Still here.")\n'
        'c = Card("Top level", "Not allowed directly under Page.")\n'
        'f = Figure("Against the rules", [chip, chip2])\n'
        'chip = Chip("Dove", "purple")\n'
        'chip2 = Chip("Owl", "blue", 7)\n'
        'g = Text(5)'
    )
    orchestrator = _orch(START_PLAN)
    ui = _ui(raw)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    result = invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})
    source = result["view"]["source"]
    names = [name for name, *_ in openui.statements(source)]
    assert names == ["root", "t", "f"]
    assert openui.problems(source) == []
    blocks = dict(openui.statements(source))["root"].args[0]
    assert [block.name for block in blocks] == ["t", "f"]
    assert dict(openui.statements(source))["f"].args[1] == []
    # Broken statements are dropped straight away, without a retry.
    assert len([call for call in ui.calls if call[0] == "text"]) == 1


def test_strict_check_retries_once_with_problems_when_the_root_is_broken(monkeypatch):
    client = _Client()
    orchestrator = _orch(START_PLAN)
    ui = _ui(['root = Page([])', SOURCE])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    result = invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})
    assert result["view"]["source"] == SOURCE
    calls = [call for call in ui.calls if call[0] == "text"]
    assert len(calls) == 2
    assert "no valid blocks" not in calls[0][2]
    assert "no valid blocks" in calls[1][2]
    assert "Your previous answer" in calls[1][2]
    assert "Answer again with the whole view" in calls[1][2]


def test_single_statement_with_problems_retries_once_then_applies(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]
    ui = _ui(['s = Text(5)', 's = Text("New idea.")'])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: _orch(REWRITE_PLAN))
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    result = invoke(
        get_action("explore_step"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": first_id,
            "gesture": "rewrite",
            "piece": {"kind": "block", "ref": "s", "text": "Old idea."},
            "text": "Make it about a new idea.",
        },
    )
    calls = [call for call in ui.calls if call[0] == "text"]
    assert len(calls) == 2
    assert "catalogue check found problems" in calls[1][2]
    assert "must be string" in calls[1][2]
    assert result["view"]["source"].endswith('s = Text("New idea.")')
    assert openui.problems(result["view"]["source"]) == []


def test_single_statement_keeps_the_old_statement_when_retry_still_fails(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]
    ui = _ui(['s = Text(5)', 's = Text(6)'])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: _orch(REWRITE_PLAN))
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    result = invoke(
        get_action("explore_step"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": first_id,
            "gesture": "rewrite",
            "piece": {"kind": "block", "ref": "s", "text": "Old idea."},
            "text": "Make it about a new idea.",
        },
    )
    calls = [call for call in ui.calls if call[0] == "text"]
    assert len(calls) == 2
    assert result["view"]["source"] == SOURCE


def test_stream_ui_agent_bad_root_retries_once(monkeypatch):
    client = _Client()

    class RetryStreamLLM(FakeLLM):
        def __init__(self) -> None:
            super().__init__(text_response="")
            self.stream_attempts = [
                ['root = Text("not a page")'],
                ['root = Page([t])\n', 't = Text("Recovered.")'],
            ]

        def stream_with_tools(self, system, user, tools, run_tool, max_rounds=50):
            self.calls.append(("stream", system, user))
            self.offered_tools.append([t["function"]["name"] for t in tools])
            tokens = self.stream_attempts.pop(0) if self.stream_attempts else []
            for token in tokens:
                yield {"type": "token", "text": token}

    orchestrator = _orch(START_PLAN)
    ui = RetryStreamLLM()
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    events = _parse(
        list(stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience")))
    )
    assert "error" not in [event["type"] for event in events]
    done = next(event for event in events if event["type"] == "done")
    assert done["view"]["source"] == 'root = Page([t])\nt = Text("Recovered.")'
    tokens = "".join(event["text"] for event in events if event["type"] == "token")
    assert tokens == done["view"]["source"]
    assert "not a page" not in tokens


def test_stream_deeper_has_no_session_event_and_plan_before_tokens(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]

    orchestrator = _orch(DEEPER_PLAN)
    ui = _ui(tokens=["root = Page([t])\n", 't = Text("A stronger view of the synapse.")'])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    events = _parse(
        list(
            stream_explore(
                _ctx(client),
                ExploreStreamParams(session_id=session_id, from_view_id=first_id, gesture="deeper", text="more"),
            )
        )
    )
    types = [event["type"] for event in events]
    assert "session" not in types
    assert types == ["plan", "plan", "token", "token", "meta", "done"]
    assert events[0]["view"]["parent_id"] == first_id
    assert events[0]["view"]["edge"] == "deeper"
    assert events[0]["view"]["provisional"] is True
    assert events[1]["view"]["provisional"] is False


# -- elicitive asks, profile prefs and implicit signals ---------------------------------------

ASK = {
    "piece": "s",
    "axis": "density",
    "prompt": "Less text here?",
    "options": [{"label": "Less", "value": "concise"}, {"label": "More", "value": "rich"}],
}


def test_ask_shape_is_saved_sent_with_meta_and_prompted(monkeypatch):
    client = _Client()
    plan = {**START_PLAN, "ask": ASK}
    orchestrator = _orch(plan)
    ui = _ui(tokens=["root = Page([t, s])\n", 't = Text("**Fast.** Neurons signal fast.")\n', 's = Text("Old idea.")'])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    events = _parse(
        list(stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience")))
    )
    meta = next(event for event in events if event["type"] == "meta")
    done = next(event for event in events if event["type"] == "done")
    expected = {**ASK, "answered": False}
    assert meta["ask"] == expected
    assert done["view"]["ask"] == expected
    assert client.rows("explore_sessions")[0]["asks"] == {"asks_shown": 1, "asks_answered": 0}

    system, user = orchestrator.calls[0][1], orchestrator.calls[0][2]
    assert "optional \"ask\"" in system
    assert "at most 6 words" in system and "at most 2 words" in system
    assert "density concise, balanced or rich" in system
    assert "Asks in this session: shown 0, answered 0, ignored 0." in user
    assert "Behaviour in this session:" in user


@pytest.mark.parametrize(
    "bad",
    [
        {**ASK, "piece": "missing"},
        {**ASK, "axis": "colour"},
        {**ASK, "prompt": "This question has far too many words in it"},
        {**ASK, "options": [{"label": "Less", "value": "concise"}]},
        {**ASK, "options": [{"label": "Less words here", "value": "concise"}, {"label": "More", "value": "rich"}]},
        {**ASK, "options": [{"label": "Less", "value": "concise"}, {"label": "More", "value": "concise"}]},
    ],
)
def test_invalid_or_unattached_asks_are_stripped(monkeypatch, bad):
    client = _Client()
    plan = {**START_PLAN, "ask": bad}
    orchestrator = _orch(plan)
    ui = _ui(SOURCE)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)

    result = invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})
    assert result["view"]["ask"] is None
    assert client.rows("explore_sessions")[0]["asks"]["asks_shown"] == 0


def test_ask_guard_strips_the_third_ask_after_two_were_ignored(monkeypatch):
    client = _Client()
    ask_plan = {**START_PLAN, "ask": ASK}
    _wire(monkeypatch, _orch(ask_plan), _ui(SOURCE))
    started = invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]
    assert started["view"]["ask"] is not None

    deeper_ask = {**DEEPER_PLAN, "ask": {**ASK, "piece": "t"}}
    _wire(monkeypatch, _orch(deeper_ask), _ui(SOURCE2))
    second = invoke(
        get_action("explore_step"),
        _ctx(client),
        {"session_id": session_id, "from_view_id": first_id, "gesture": "deeper", "text": "more"},
    )
    assert second["view"]["ask"] is not None
    assert client.rows("explore_sessions")[0]["asks"] == {"asks_shown": 2, "asks_answered": 0}

    orchestrator = _orch(deeper_ask)
    _wire(monkeypatch, orchestrator, _ui(SOURCE2))
    third = invoke(
        get_action("explore_step"),
        _ctx(client),
        {"session_id": session_id, "from_view_id": second["view"]["id"], "gesture": "deeper", "text": "more"},
    )
    assert third["view"]["ask"] is None
    assert client.rows("explore_sessions")[0]["asks"] == {"asks_shown": 2, "asks_answered": 0}
    assert "Two asks were already ignored: do not include an ask." in orchestrator.calls[0][2]


def test_answer_updates_prefs_and_rewrites_only_that_piece(monkeypatch):
    client = _Client()
    _wire(monkeypatch, _orch({**START_PLAN, "ask": ASK}), _ui(SOURCE))
    started = invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]
    assert started["view"]["ask"]["piece"] == "s"

    orchestrator = _orch(REWRITE_PLAN)
    ui = _ui(REWRITTEN)
    _wire(monkeypatch, orchestrator, ui)
    answered = invoke(
        get_action("explore_step"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": first_id,
            "gesture": "rewrite",
            "answer": {"value": "concise"},
        },
    )

    assert answered["replaced"] is True
    view = answered["view"]
    assert view["id"] == first_id
    assert view["ask"] == {**ASK, "answered": True}
    assert view["source"].endswith('s = Text("New idea.")')
    assert 't = Text("**Fast.** Neurons signal fast.")' in view["source"]
    assert invoke(get_action("explore_profile"), _ctx(client), {})["prefs"] == {"density": "concise"}
    session_row = client.rows("explore_sessions")[0]
    assert session_row["prefs"] == {"density": "concise"}
    assert session_row["asks"] == {"asks_shown": 1, "asks_answered": 1}
    assert '"density": "concise"' in ui.calls[0][2]
    assert "New preference from the ask: density = Less (concise)" in ui.calls[0][2]
    assert "Statement name to replace: s" in ui.calls[0][2]

    with pytest.raises(HTTPException) as exc:
        invoke(
            get_action("explore_step"),
            _ctx(client),
            {
                "session_id": session_id,
                "from_view_id": first_id,
                "gesture": "rewrite",
                "answer": {"value": "concise"},
            },
        )
    assert exc.value.status_code == 422


def test_answer_streams_and_returns_the_answered_ask(monkeypatch):
    client = _Client()
    _wire(monkeypatch, _orch({**START_PLAN, "ask": ASK}), _ui(SOURCE))
    started = invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]

    _wire(monkeypatch, _orch(REWRITE_PLAN), _ui(tokens=['s = Text("New ', 'idea.")']))
    events = _parse(
        list(
            stream_explore(
                _ctx(client),
                ExploreStreamParams(
                    session_id=session_id,
                    from_view_id=first_id,
                    gesture="rewrite",
                    answer={"value": "concise"},
                ),
            )
        )
    )
    assert [event["type"] for event in events] == ["plan", "plan", "token", "meta", "done"]
    meta = next(event for event in events if event["type"] == "meta")
    done = events[-1]["view"]
    assert meta["ask"]["answered"] is True
    assert done["ask"]["answered"] is True
    assert done["ask"]["axis"] == "density"


def test_implicit_signals_and_dwell_reach_the_orchestrator(monkeypatch):
    client = _Client()
    _wire(monkeypatch, _orch(START_PLAN), _ui(SOURCE))
    started = invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]
    invoke(get_action("explore_known"), _ctx(client), {"view_id": first_id, "known": True})

    orchestrator = _orch(DEEPER_PLAN)
    _wire(monkeypatch, orchestrator, _ui(SOURCE2))
    invoke(
        get_action("explore_step"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": first_id,
            "gesture": "deeper",
            "text": "more",
            "dwell_ms": 12000,
            "skipped_by_back": 1,
        },
    )
    session_row = client.rows("explore_sessions")[0]
    assert session_row["signals"] == {"dwell_ms": 12000, "dwell_count": 1, "skipped_by_back": 1}
    user = orchestrator.calls[0][2]
    assert '"known": 1' in user
    assert '"skipped_by_back": 1' in user
    assert '"avg_dwell_ms": 12000' in user


def test_explore_models_do_not_reason_first_by_default(monkeypatch):
    # Reasoning first held a view's first piece back 10-25 s; Explore streams to someone watching.
    from app.agents import client as llm_client
    from app.config import get_settings

    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.deepseek.com")
    get_settings.cache_clear()
    llm_client.get_explore_llm.cache_clear()
    llm_client.get_explore_web_llm.cache_clear()
    try:
        for llm in (llm_client.get_explore_llm(), llm_client.get_explore_web_llm()):
            assert llm._no_thinking == {"thinking": {"type": "disabled"}}
        monkeypatch.setenv("EXPLORE_THINKING", "true")
        get_settings.cache_clear()
        llm_client.get_explore_web_llm.cache_clear()
        assert llm_client.get_explore_web_llm()._no_thinking is None
    finally:
        monkeypatch.undo()  # restore the environment before the caches are rebuilt from it
        get_settings.cache_clear()
        llm_client.get_explore_llm.cache_clear()
        llm_client.get_explore_web_llm.cache_clear()
