"""Explore's progressive statement streaming and reset-on-retry behavior."""

from __future__ import annotations

import json
from types import SimpleNamespace

from app.actions.explore import ExploreStreamParams, stream_explore
from app.explore import agent
from tests.fakes import FakeLLM
from tests.test_chat_tools import _Client, _ctx
from tests.test_explore import (
    REWRITE_PLAN,
    SOURCE,
    START_PLAN,
    _orch,
    _start,
    _wire,
)

UNSAFE_SOURCE = (
    'root = Page([text, junk])\n'
    'text = Text("<img src=x onerror=alert(1)> hi [x](javascript:alert(1))")\n'
    'junk = Script("<script>alert(1)</script>")'
)


def _read_events(stream, ui=None):
    events = []
    for chunk in stream:
        if chunk.startswith(":"):
            continue
        assert chunk.startswith("data: ") and chunk.endswith("\n\n"), chunk
        event = json.loads(chunk[6:].strip())
        # Record how far the fake model had streamed when the event was produced.
        event["_chars"] = ui.chars if ui is not None else None
        events.append(event)
    return events


class CharByCharLLM(FakeLLM):
    def __init__(self, text: str) -> None:
        super().__init__(text_response="")
        self.text = text
        self.chars = 0

    def stream_with_tools(self, system, user, tools, run_tool, max_rounds=50):
        self.calls.append(("stream", system, user))
        self.offered_tools.append([t["function"]["name"] for t in tools])
        for char in self.text:
            self.chars += 1
            yield {"type": "token", "text": char}


def test_stream_full_source_emits_complete_statements_before_model_finishes():
    ui = CharByCharLLM(SOURCE)
    run = SimpleNamespace(
        session={"topic": "neuroscience"},
        topic="neuroscience",
        language="en",
        prefs={},
        gesture="start",
        piece=None,
        text="",
        ghost=None,
        views=[],
        current_view=None,
        compare_view=None,
    )
    plan = agent.Plan(
        title="How neurons talk",
        icon="brain",
        region="cells",
        summary="Signals cross the synapse.",
        brief="Lead with a fact.",
        sources=[],
    )
    tokens = []
    chars_at = []
    stream = agent.stream_full_source(ui, run, plan)
    while True:
        try:
            token = next(stream)
        except StopIteration as stop:
            source = stop.value
            break
        if token != agent.STREAM_RESET:
            tokens.append(token)
            chars_at.append(ui.chars)
    assert len(tokens) == 3
    assert tokens[0] == "root = Page([t, s])\n"
    assert tokens[1] == 't = Text("**Fast.** Neurons signal fast.")\n'
    # The first two statements arrived while the model was still generating the last one.
    assert chars_at[0] < len(SOURCE)
    assert chars_at[1] < len(SOURCE)
    assert "".join(tokens) == source


def test_a_fenced_answer_still_streams_statement_by_statement():
    ui = CharByCharLLM(f"```openui\n{SOURCE}\n```")
    run = SimpleNamespace(
        session={"topic": "neuroscience"}, topic="neuroscience", language="en", prefs={},
        gesture="start", piece=None, text="", ghost=None, views=[], current_view=None,
        compare_view=None,
    )
    plan = agent.Plan(
        title="How neurons talk", icon="brain", region="cells", summary="", brief="", sources=[]
    )
    first = next(agent.stream_full_source(ui, run, plan))
    assert first == "root = Page([t, s])\n"
    assert ui.chars < len(SOURCE)


def test_blank_lines_between_statements_do_not_redraw_the_view(monkeypatch):
    client = _Client()
    ui = CharByCharLLM(SOURCE.replace("\n", "\n\n"))
    _wire(monkeypatch, _orch({**START_PLAN, "sources": []}), ui)
    events = _read_events(
        stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience")),
        ui,
    )
    assert "reset" not in [event["type"] for event in events]


def test_stream_full_source_skips_unsafe_and_unknown_statements(monkeypatch):
    client = _Client()
    ui = CharByCharLLM(UNSAFE_SOURCE)
    _wire(monkeypatch, _orch({**START_PLAN, "sources": []}), ui)
    events = _read_events(
        stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience")),
        ui,
    )
    tokens = "".join(event["text"] for event in events if event["type"] == "token")
    done = next(event for event in events if event["type"] == "done")["view"]
    assert "<img" not in tokens and "javascript:" not in tokens and "Script" not in tokens
    assert "<script" not in tokens
    assert "<img" not in done["source"] and "javascript:" not in done["source"]
    assert "Script" not in done["source"] and "<script" not in done["source"]
    assert "hi x" in done["source"]
    reset_at = max(
        (index for index, event in enumerate(events) if event["type"] == "reset"), default=-1
    )
    after_reset = "".join(
        event["text"] for event in events[reset_at + 1 :] if event["type"] == "token"
    )
    assert after_reset == done["source"]


def test_stream_statement_emits_once_complete_and_resets_before_retry(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    view_id = started["view"]["id"]

    class RetryStatementLLM(FakeLLM):
        def __init__(self) -> None:
            super().__init__(text_response="")
            self.attempts = [
                's = Text(5)\n',
                's = Text("Recovered.")',
            ]

        def stream_with_tools(self, system, user, tools, run_tool, max_rounds=50):
            self.calls.append(("stream", system, user))
            self.offered_tools.append([t["function"]["name"] for t in tools])
            text = self.attempts.pop(0) if self.attempts else ""
            for char in text:
                yield {"type": "token", "text": char}

    ui = RetryStatementLLM()
    _wire(monkeypatch, _orch(REWRITE_PLAN), ui)
    events = _read_events(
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
    types = [event["type"] for event in events]
    assert "reset" in types
    reset_at = types.index("reset")
    assert "token" not in types[:reset_at]
    tokens = [event for event in events if event["type"] == "token"]
    assert len(tokens) == 1
    assert tokens[0]["text"] == 's = Text("Recovered.")'
    assert types.index("token") > reset_at
    done = next(event for event in events if event["type"] == "done")["view"]
    assert done["source"].endswith('s = Text("Recovered.")')
