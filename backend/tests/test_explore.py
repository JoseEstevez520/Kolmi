"""Explore mode: actions, agents, Monid tools and the SSE stream, all with fakes."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
from fastapi import HTTPException

from app.actions import get_action, invoke
from app.actions.explore import ExploreStreamParams, stream_explore
from app.explore import agent, monid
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
        }
    ],
    "related": [{"title": "Glia", "icon": "brain", "relation": "part_of"}],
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
    "related": [{"title": "Receptors", "icon": "brain", "relation": "part_of"}],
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
    assert types.index("plan") < types.index("token")
    assert [name for name in types if name == "status"] == ["status"] * 3
    assert "source" in types and "meta" in types and types[-1] == "done"
    assert types == ["session", "plan", "status", "status", "status", "source", "token", "token", "token", "meta", "done"]

    session = events[0]["session"]
    plan = events[1]["view"]
    assert session["topic"] == "neuroscience"
    assert session["prefs"] == {}
    assert len(session["regions"]) == 4
    assert session["trail"][-1] == plan["id"]
    assert plan["title"] == "How neurons talk"
    assert plan["edge"] == "start" and plan["parent_id"] is None

    assert orchestrator.offered_tools[0] == ["find_tools", "tool_input", "run_tool"]
    assert ui.offered_tools[0] == []
    assert seen[0]["auth"] == "Bearer test-key"
    assert [s["path"] for s in seen[:3]] == ["/v1/discover/endpoints", "/v1/inspect", "/v1/run"]
    assert seen[-1]["path"] == "/v1/runs/run1"
    assert "Monid tools are available" in orchestrator.calls[0][2]
    assert any("Web search" in result for result in orchestrator.tool_results)

    source_event = next(e for e in events if e["type"] == "source")
    assert source_event["source"] == START_PLAN["sources"][0]
    meta = next(e for e in events if e["type"] == "meta")
    assert meta["summary"] == "Signals cross the synapse."
    assert meta["related"][0]["title"] == "Glia"
    assert meta["ghosts"][0]["from"] == plan["id"]

    done = events[-1]["view"]
    assert done["id"] == plan["id"]
    assert done["source"] == SOURCE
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
    assert types == ["plan", "token", "token", "meta", "done"]
    assert events[-1]["view"]["id"] == first_id
    assert events[-1]["view"]["source"].endswith('s = Text("New idea.")')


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
    assert client.rows("explore_sessions")[0]["trail"] == []


def test_monid_errors_become_short_tool_results(monkeypatch):
    client = _Client()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/run":
            return httpx.Response(402, json={"code": 402, "message": "no funds", "errorCode": "WALLET_INSUFFICIENT_FUNDS"})
        return httpx.Response(404, json={"code": 404, "message": "no", "errorCode": "NOT_FOUND"})

    api = MonidClient("k", "https://api.monid.ai", transport=httpx.MockTransport(handler))
    tools = agent.MonidTools(
        api,
        max_cost=0.05,
        budget_left=1.0,
        store=agent.ExploreStore(client, "u1"),
        session_id="missing",
        statuses=[],
    )
    reply = tools("run_tool", {"provider": "p", "endpoint": "/e", "input": {}})
    assert "wallet" in reply.lower() and "enough funds" in reply.lower()
    assert "HTTP 402" not in reply
    # 429 and MAX_COST have clear messages too.
    assert "rate limited" in api._error(httpx.Response(429, headers={"retry-after": "3"}), 0.05).args[0].lower()
    cost_err = api._error(httpx.Response(400, json={"code": 400, "message": "estimate", "errorCode": "MAX_COST_EXCEEDED"}), 0.05)
    assert "per-run limit" in str(cost_err) and "$0.05" in str(cost_err)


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
    assert types == ["plan", "token", "token", "meta", "done"]
    assert events[0]["view"]["parent_id"] == first_id
    assert events[0]["view"]["edge"] == "deeper"
