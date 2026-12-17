"""Explore streams the first view before the slow tool-backed research pass finishes."""

from __future__ import annotations

import json
import time
from typing import Any

from app.actions.explore import ExploreStreamParams, stream_explore
from app.explore import agent, monid
from tests.fakes import FakeLLM
from tests.test_chat_tools import _Client, _ctx
from tests.test_explore import START_PLAN, _orch, _ui

SOURCE = 'root = Page([t, s])\n'
TOKENS = ['root = Page([t, s])\n', 't = Text("**Fast.** Neurons signal fast.")\n', 's = Text("Old idea.")']


class DelayedLLM(FakeLLM):
    """The retry planner is quick; the tool loop and the UI stream take controlled time."""

    def __init__(
        self,
        *,
        json_delay: float = 0.0,
        tools_delay: float = 0.0,
        token_delay: float = 0.0,
        tool_rounds: list[list[tuple[str, dict[str, Any]]]] | None = None,
    ) -> None:
        super().__init__(json_response=START_PLAN)
        self.json_delay = json_delay
        self.tools_delay = tools_delay
        self.token_delay = token_delay
        self.tool_rounds = tool_rounds or []
        self.stream_tokens = list(TOKENS)
        self.tool_answer_at: float | None = None

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        self.calls.append(("json", system, user))
        if self.json_delay:
            time.sleep(self.json_delay)
        return self.json_response

    def complete_with_tools(self, system, user, tools, run_tool):
        self.calls.append(("tools", system, user))
        self.offered_tools.append([tool["function"]["name"] for tool in tools])
        if self.tools_delay:
            time.sleep(self.tools_delay)
        for round_ in self.tool_rounds:
            for name, args in round_:
                run_tool(name, args)
        self.tool_answer_at = time.monotonic()
        return self.json_response

    def stream_with_tools(self, system, user, tools, run_tool, max_rounds=50):
        self.calls.append(("stream", system, user))
        self.offered_tools.append([tool["function"]["name"] for tool in tools])
        for piece in self.stream_tokens:
            if self.token_delay:
                time.sleep(self.token_delay)
            yield {"type": "token", "text": piece}


class TimedMonid:
    def __init__(self, delay: float = 0.0) -> None:
        self.delay = delay
        self.finished_at: float | None = None

    def discover(self, query: str, limit: int = 5):
        return {"items": [{"provider": "exa", "endpoint": "/search", "displayName": "Web search"}], "total": 1}

    def inspect(self, provider: str, endpoint: str):
        return {}

    def run(self, provider: str, endpoint: str, input: dict[str, Any], max_cost=None):
        if self.delay:
            time.sleep(self.delay)
        self.finished_at = time.monotonic()
        return {
            "status": "COMPLETED",
            "output": {"results": [{"title": "A real paper", "url": "https://example.com/paper"}]},
            "cost": 0.01,
            "httpStatus": 200,
        }


def _events(stream):
    received = []
    for chunk in stream:
        if chunk.startswith(":"):
            continue
        received.append((time.monotonic(), json.loads(chunk[6:].strip())))
    return received


def test_first_content_arrives_before_slow_research_and_sources_update_after_done(monkeypatch):
    client = _Client()
    slow = TimedMonid(delay=0.45)
    llm = DelayedLLM(
        json_delay=0.01,
        token_delay=0.01,
        tool_rounds=[
            [
                ("find_tools", {"query": "recent papers"}),
                ("run_tool", {"provider": "exa", "endpoint": "/search", "input": {"body": {"query": "synapse"}}}),
            ]
        ],
    )
    monkeypatch.setattr(agent, "get_explore_llm", lambda: llm)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: llm)
    monkeypatch.setattr(monid, "get_monid", lambda: slow)

    started = time.monotonic()
    received = _events(
        stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience"))
    )
    events = [event for _, event in received]
    types = [event["type"] for event in events]
    first_token_at = next(at for at, event in received if event["type"] == "token")
    done_at = next(at for at, event in received if event["type"] == "done")
    assert slow.finished_at is not None
    # The view is already saved and usable while the Monid tool is still running.
    assert llm.tool_answer_at is not None
    assert first_token_at - started < 0.3
    assert done_at < slow.finished_at
    # The late real source lands as an update after done, on the same saved view.
    assert types.index("done") < types.index("update")
    update = next(event for event in events if event["type"] == "update")["view"]
    assert [source["url"] for source in update["sources"]] == ["https://example.com/paper"]
    done = next(event for event in events if event["type"] == "done")["view"]
    assert done["id"] == update["id"]
    # The quick plan was tool-free; only the research pass was offered the Monid tools.
    call_kinds = [call[0] for call in llm.calls]
    assert call_kinds.count("json") == 1 and call_kinds.count("tools") == 1
    assert ["find_tools", "tool_input", "run_tool"] in llm.offered_tools


def test_research_finishing_during_stream_adds_sources_live_without_update(monkeypatch):
    client = _Client()
    fast = TimedMonid(delay=0.15)
    llm = DelayedLLM(
        token_delay=0.08,
        tool_rounds=[
            [("run_tool", {"provider": "exa", "endpoint": "/search", "input": {"body": {"query": "synapse"}}})]
        ],
    )
    monkeypatch.setattr(agent, "get_explore_llm", lambda: llm)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: llm)
    monkeypatch.setattr(monid, "get_monid", lambda: fast)

    received = _events(
        stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience"))
    )
    events = [event for _, event in received]
    types = [event["type"] for event in events]
    assert "source" in types
    assert types.index("source") < types.index("done")
    assert "update" not in types
    done = next(event for event in events if event["type"] == "done")["view"]
    assert [source["url"] for source in done["sources"]] == ["https://example.com/paper"]
    final_plan = next(
        event["view"]
        for event in events
        if event["type"] == "plan" and event["view"]["provisional"] is False
    )
    assert final_plan["title"] == "How neurons talk"


def test_writer_no_wait_starts_before_the_quick_plan_and_keeps_the_plan_metadata(monkeypatch):
    from types import SimpleNamespace

    from app.explore import prefetch
    from app.explore import stream as stream_module

    client = _Client()
    llm = DelayedLLM(json_delay=0.35, token_delay=0.01)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: llm)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: llm)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(prefetch, "get_settings", lambda: SimpleNamespace(explore_prefetch=False))
    monkeypatch.setattr(
        stream_module,
        "get_settings",
        lambda: SimpleNamespace(
            explore_writer_no_wait=True,
            explore_open_images=False,
            explore_fast_model="",
        ),
    )
    started = time.monotonic()
    received = _events(
        stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience"))
    )
    events = [event for _, event in received]
    types = [event["type"] for event in events]
    first_token_at = next(at for at, event in received if event["type"] == "token")
    plan_at = next(at for at, event in received if event["type"] == "plan" and event["view"]["provisional"] is False)
    assert first_token_at - started < 0.25
    assert plan_at > first_token_at
    assert types.index("token") < max(i for i, event in enumerate(events) if event["type"] == "plan")
    done = events[-1]
    assert done["type"] == "done"
    assert done["view"]["title"] == "How neurons talk"
    assert done["view"]["icon"] == "brain"
