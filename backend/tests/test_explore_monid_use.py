"""What Explore does with what Monid brings: the next view reads it, late sources are kept, the
known endpoints are offered, and a turn's tool calls run at once."""

from __future__ import annotations

import json
import threading
import time
from types import SimpleNamespace

from app.actions.explore import ExploreStreamParams, stream_explore
from app.agents.client import _run_tool_calls
from app.explore import agent, monid, playbook
from app.explore import stream as explore_stream_module
from tests.test_chat_tools import _Client, _ctx
from tests.test_explore import DEEPER_PLAN, _orch, _start, _ui
from tests.test_explore_speed import DelayedLLM, TimedMonid, _events

FOUND = [
    {
        "title": "Synapse - Wikipedia",
        "url": "https://en.wikipedia.org/wiki/Synapse",
        "kind": "web",
        "via": "monid/litescrape/wikipedia/article",
        "provider": "litescrape",
        "snippet": "A synapse is a structure that lets a neuron pass a signal.",
        "image": "https://upload.wikimedia.org/synapse.jpg",
    }
]


def _step_prompts(client, monkeypatch, *, sources):
    started = _start(client, monkeypatch)
    first_id = started["view"]["id"]
    agent.ExploreStore(client, "u1").update_view(first_id, {"sources": sources})
    orchestrator = _orch(DEEPER_PLAN)
    ui = _ui(tokens=['root = Page([t])\n', 't = Text("Inside.")'])
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    run = explore_stream_module._prepare(
        _ctx(client),
        ExploreStreamParams(
            session_id=started["session"]["id"],
            from_view_id=first_id,
            gesture="deeper",
            piece={"kind": "related", "ref": "Glia", "text": "Glia"},
        ),
    )
    list(explore_stream_module.events(run))
    return orchestrator, ui


def test_the_next_view_is_written_from_what_the_previous_one_found(monkeypatch):
    orchestrator, ui = _step_prompts(_Client(), monkeypatch, sources=FOUND)
    writer_prompt = next(call[2] for call in ui.calls if call[0] == "stream")
    assert "Material already gathered for the view in focus" in writer_prompt
    assert "https://en.wikipedia.org/wiki/Synapse" in writer_prompt
    assert "lets a neuron pass a signal" in writer_prompt
    # Its picture is not offered to the new view: the sanitiser only lets listed images through.
    assert "synapse.jpg" not in writer_prompt
    planner_prompt = next(call[2] for call in orchestrator.calls if call[0] in ("json", "tools"))
    assert "https://en.wikipedia.org/wiki/Synapse" in planner_prompt


def test_nothing_is_inherited_when_the_view_in_focus_found_nothing(monkeypatch):
    _, ui = _step_prompts(_Client(), monkeypatch, sources=[])
    writer_prompt = next(call[2] for call in ui.calls if call[0] == "stream")
    assert "Material already gathered" not in writer_prompt


def test_a_new_session_and_a_statement_rewrite_inherit_nothing():
    base = {"current_view": {"id": "v", "sources": FOUND}, "views": [], "ghost": None}
    start = SimpleNamespace(gesture="start", piece=None, **base)
    assert agent.inherited_sources(start) == []
    rewrite = SimpleNamespace(gesture="rewrite", piece={"kind": "block", "ref": "t"}, **base)
    assert agent.inherited_sources(rewrite) == []
    deeper = SimpleNamespace(gesture="deeper", piece={"kind": "related"}, **base)
    assert [source["url"] for source in agent.inherited_sources(deeper)] == [FOUND[0]["url"]]


def test_a_ghost_also_reads_the_view_it_grew_from():
    parent = {"id": "p", "sources": [{"title": "Parent", "url": "https://example.com/p"}]}
    current = {"id": "c", "sources": [{"title": "Current", "url": "https://example.com/c"}]}
    run = SimpleNamespace(
        gesture="ghost", piece=None, current_view=current, views=[parent, current], ghost={"from": "p"}
    )
    assert [source["url"] for source in agent.inherited_sources(run)] == [
        "https://example.com/c",
        "https://example.com/p",
    ]


def test_an_in_place_ask_keeps_the_sources_the_view_already_had():
    merged = agent._union_sources(FOUND, [{"title": "New", "url": "https://example.com/n"}, FOUND[0]])
    assert [source["url"] for source in merged] == [FOUND[0]["url"], "https://example.com/n"]


def test_a_late_source_is_kept_on_the_saved_view_before_the_research_ends(monkeypatch):
    """Opening the next view cancels the stream; what Monid already brought stays saved."""
    client = _Client()
    slow = TimedMonid(delay=0.05)
    llm = DelayedLLM(
        token_delay=0.01,
        tool_rounds=[
            [("run_tool", {"provider": "exa", "endpoint": "/search", "input": {"body": {"query": "synapse"}}})]
        ],
    )
    # The research keeps thinking after its run, as the real one does while it writes its JSON.
    original = llm.complete_with_tools

    def lingering(system, user, tools, run_tool):
        answer = original(system, user, tools, run_tool)
        time.sleep(2.0)
        return answer

    llm.complete_with_tools = lingering
    monkeypatch.setattr(agent, "get_explore_llm", lambda: llm)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: llm)
    monkeypatch.setattr(monid, "get_monid", lambda: slow)

    stream = stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience"))
    started = time.monotonic()
    seen = []
    for chunk in stream:
        if chunk.startswith(":"):
            continue
        event = json.loads(chunk[6:].strip())
        seen.append(event["type"])
        if event["type"] == "update":
            break
    stream.close()
    assert "done" in seen and seen[-1] == "update"
    # The source arrives with its own update, well before the research's final answer.
    assert time.monotonic() - started < 1.5
    saved = client.rows("explore_views")[0]
    assert [source["url"] for source in saved["sources"]] == ["https://example.com/paper"]


def test_tool_calls_of_one_turn_run_at_once_and_keep_their_order():
    calls = [
        SimpleNamespace(function=SimpleNamespace(name="run_tool", arguments=json.dumps({"n": index})))
        for index in range(3)
    ]
    threads: set[int] = set()

    def run(name, args):
        threads.add(threading.get_ident())
        time.sleep(0.2)
        return f"result {args['n']}"

    run.parallel_safe = True
    started = time.monotonic()
    assert _run_tool_calls(calls, run) == ["result 0", "result 1", "result 2"]
    assert time.monotonic() - started < 0.5
    assert len(threads) == 3

    def plain(name, args):
        return f"plain {args['n']}"

    assert _run_tool_calls(calls, plain) == ["plain 0", "plain 1", "plain 2"]


def test_the_monid_runner_is_safe_to_call_from_several_threads():
    store = agent.ExploreStore(_Client(), "u1")
    session_id = store.create_session(topic="neuroscience")["id"]

    class Quick:
        def run(self, provider, endpoint, input, max_cost=None):
            time.sleep(0.05)
            return {"status": "COMPLETED", "output": {}, "cost": 0.001, "httpStatus": 200}

    tools = agent.MonidTools(
        Quick(), max_cost=0.05, budget=1.0, store=store, session_id=session_id, statuses=[], max_runs=3
    )
    assert tools.parallel_safe
    results: list[str] = []
    workers = [
        threading.Thread(
            target=lambda: results.append(tools("run_tool", {"provider": "exa", "endpoint": "/search"}))
        )
        for _ in range(5)
    ]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    assert tools.runs_made == 5
    assert sum("already used" in result for result in results) == 2


def test_the_playbook_lists_endpoints_with_inputs_the_client_accepts():
    text = agent.ORCHESTRATOR_SYSTEM
    assert "{PLAYBOOK}" not in text
    for entry in playbook.PLAYBOOK:
        assert f"{entry.provider} {entry.endpoint}" in text
        assert set(entry.input) <= {"body", "queryParams", "pathParams"}
        assert monid.normalize_input(entry.input) == entry.input
        json.dumps(entry.input)
    assert playbook.known("EXA", "search")
    assert playbook.known("litescrape", "/wikipedia/article")
    assert not playbook.known("dataforseo", "/backlinks/summary")


def test_pieces_are_drawn_from_the_numbers_a_run_brought_back():
    store = agent.ExploreStore(_Client(), "u1")
    session_id = store.create_session(topic="markets")["id"]

    class Prices:
        def run(self, provider, endpoint, input, max_cost=None):
            rows = [{"date": f"2026-0{month}", "close": 100 + month} for month in range(1, 6)]
            return {"status": "COMPLETED", "output": {"symbol": "AAPL", "prices": rows}, "cost": 0.00015}

    tools = agent.MonidTools(
        Prices(), max_cost=0.05, budget=1.0, store=store, session_id=session_id, statuses=[]
    )
    tools("run_tool", {"provider": "litescrape", "endpoint": "/yahoo/finance-history", "input": {}})
    run = SimpleNamespace(plan=None, monid=tools, gesture="start", piece=None, current_view=None, views=[], ghost=None)
    notes = agent.piece_notes(run)
    assert "Data fetched with Monid" in notes
    assert "litescrape/yahoo/finance-history" in notes and '"close":103' in notes


WITH_CHART = (
    'root = Page([t, s, c])\n'
    't = Text("**Fast.** Neurons signal fast.")\n'
    's = Text("Old idea.")\n'
    'p1 = ChartSeries("Close", [{"x": 1, "y": 101}, {"x": 2, "y": 102}, {"x": 3, "y": 103}])\n'
    'c = Chart("AAPL close, Jan-Mar 2026", [p1], "line", {title: "Month"}, {title: "USD"}, "Yahoo Finance via Monid")'
)


class _Prices:
    def discover(self, query, limit=5):
        return {"items": []}

    def run(self, provider, endpoint, input, max_cost=None):
        rows = [{"date": f"2026-0{month}", "close": 100 + month} for month in range(1, 4)]
        return {"status": "COMPLETED", "output": {"symbol": "AAPL", "prices": rows}, "cost": 0.00015}


def _stream_with_dataset(monkeypatch, answer: str):
    client = _Client()
    llm = DelayedLLM(
        token_delay=0.01,
        tools_delay=0.2,
        tool_rounds=[
            [("run_tool", {"provider": "litescrape", "endpoint": "/yahoo/finance-history", "input": {}})]
        ],
    )
    llm.text_response = answer
    monkeypatch.setattr(agent, "get_explore_llm", lambda: llm)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: llm)
    monkeypatch.setattr(monid, "get_monid", lambda: _Prices())
    events = [
        event
        for _, event in _events(
            stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="markets"))
        )
    ]
    return client, llm, events


def test_a_dataset_that_arrives_after_the_view_becomes_a_chart_on_it(monkeypatch):
    client, llm, events = _stream_with_dataset(monkeypatch, WITH_CHART)
    types = [event["type"] for event in events]
    assert types.index("done") < len(types) - 1
    charted = [event["view"] for event in events if event["type"] == "update" and "Chart(" in event["view"]["source"]]
    assert charted, types
    # The model was handed the real numbers, and the saved view is the one with the chart.
    data_prompt = next(call[2] for call in llm.calls if call[0] == "text" and "Real data Monid returned" in call[2])
    assert '"close":101' in data_prompt
    assert "Chart(" in client.rows("explore_views")[0]["source"]


def test_the_view_is_left_alone_when_the_data_changes_what_it_had(monkeypatch):
    changed = WITH_CHART.replace("Old idea.", "A different idea.")
    client, _, events = _stream_with_dataset(monkeypatch, changed)
    assert "Chart(" not in client.rows("explore_views")[0]["source"]
    _, _, events = _stream_with_dataset(monkeypatch, "NO_CHANGE")
    assert not any(event["type"] == "update" and "Chart(" in event["view"]["source"] for event in events)


def test_a_dataset_is_condensed_before_a_model_reads_it():
    rows = [{"timestamp": 1641013200, "close": 312.239990234375, "volume": 1916006400, "r": 0.000123456}]
    assert agent._condense_data({"prices": rows}) == {
        "prices": [{"timestamp": "2022-01-01", "close": 312.24, "volume": 1916006400, "r": 0.000123}]
    }
