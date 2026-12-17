"""Commissioned pieces are built while the view is written and land in it."""

from __future__ import annotations

import threading

from app.actions.explore import ExploreStreamParams, stream_explore
from app.agents import web
from app.explore import pieces
from tests.test_chat_tools import _Client, _ctx
from tests.test_explore import START_PLAN, _orch, _wire
from tests.test_explore_streaming import CharByCharLLM, _read_events

VIEW = 'root = Page([t, a])\nt = Text("Play with it.")\na = Artifact("Lever", "A slider moves the pivot.", 320)'
PIECE = "<template><div>lever</div></template>"


def test_a_piece_keeps_its_brief_until_it_is_built_and_when_it_cannot_be(monkeypatch):
    release = threading.Event()

    def draw(llm, kind, brief, label, notes, language):
        release.wait(5)
        return "", "it does not run"

    monkeypatch.setattr(web, "_draw", draw)
    builder = pieces.Builder([lambda: object()], lambda: "", "en")
    builder.watch(VIEW.splitlines()[-1])
    assert builder.pending()
    assert builder.apply(VIEW) == VIEW
    release.set()
    builder._jobs[("Artifact", "Lever", "A slider moves the pivot.")].join(5)
    assert not builder.pending()
    assert builder.apply(VIEW) == VIEW


def test_the_stream_saves_the_built_piece(monkeypatch):
    client = _Client()
    _wire(monkeypatch, _orch({**START_PLAN, "sources": []}), CharByCharLLM(VIEW))
    release = threading.Event()

    def draw(llm, kind, brief, label, notes, language):
        release.wait(0.3)
        return PIECE, ""

    monkeypatch.setattr(web, "_draw", draw)
    events = _read_events(
        stream_explore(_ctx(client), ExploreStreamParams(gesture="start", topic="levers"))
    )
    done = next(event for event in events if event["type"] == "done")
    final = next((event for event in events if event["type"] == "visual"), done)["view"]
    assert "lever</div>" in final["source"]
