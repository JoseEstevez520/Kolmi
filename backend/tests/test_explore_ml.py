"""Explore's small learned pieces: embeddings, dedupe, MMR ranking, positions and logging."""

from __future__ import annotations

import json
import math
from typing import Any

import pytest

from app.actions import get_action, invoke
from app.actions.explore import ExploreStreamParams, stream_explore
from app.explore import agent, ml, monid
from app.explore import stream as explore_stream_module
from app.explore.store import ExploreStore
from tests.fakes import FakeLLM
from tests.test_chat_tools import _Client, _ctx
from tests.test_explore import DEEPER_PLAN, SOURCE, SOURCE2, START_PLAN, _orch, _parse, _ui

DIM = 4


class FakeEmbedder:
    """Deterministic vectors: an exact map, then a stable text-derived fallback."""

    def __init__(self, mapping: dict[str, list[float]] | None = None) -> None:
        self.mapping = {" ".join(key.split()).casefold(): value for key, value in (mapping or {}).items()}
        self.calls: list[list[str]] = []

    def _vector(self, text: str) -> list[float]:
        key = " ".join(text.split()).casefold()
        if key in self.mapping:
            return list(self.mapping[key])
        for needle, vector in self.mapping.items():
            if needle and needle in key:
                return list(vector)
        seed = sum(ord(char) for char in text) % 7
        return [math.sin(seed + index + 1) for index in range(DIM)]

    def embed(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        return [self._vector(text) for text in texts]


def _wire(monkeypatch, orchestrator: FakeLLM, ui: FakeLLM, embedder: FakeEmbedder | None) -> None:
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(ml, "get_embedder", lambda: embedder)


def _start(monkeypatch, embedder: FakeEmbedder | None):
    client = _Client()
    orchestrator = _orch(START_PLAN)
    ui = _ui(SOURCE)
    _wire(monkeypatch, orchestrator, ui, embedder)
    result = invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})
    return client, result, orchestrator, ui


def test_view_is_embedded_and_position_saved_and_returned(monkeypatch):
    embedder = FakeEmbedder({"How neurons talk\nSignals cross the synapse.": [1.0, 0.0, 0.0, 0.0]})
    client, result, orchestrator, ui = _start(monkeypatch, embedder)

    view = result["view"]
    assert "embedding" not in view
    assert view["position"] is not None
    assert -1 <= view["position"]["x"] <= 1 and -1 <= view["position"]["y"] <= 1
    row = client.rows("explore_views")[0]
    assert row["embedding"] == [1.0, 0.0, 0.0, 0.0]
    assert row["position"] == view["position"]
    # Title+summary was embedded for the saved view.
    assert "How neurons talk\nSignals cross the synapse." in embedder.calls[-1] or any(
        "How neurons talk\nSignals cross the synapse." in call for call in embedder.calls
    )


def test_positions_are_stable_across_calls_and_bounded():
    vector = [0.2, -0.4, 0.8, 0.1]
    first = ml.position_from_embedding(vector)
    second = ml.position_from_embedding(vector)
    assert first == second
    assert -1 <= first["x"] <= 1 and -1 <= first["y"] <= 1
    assert ml.position_from_embedding([-0.9, 0.3, 0.1, 0.5]) != first


def test_dedupe_hit_reuses_existing_view_without_calling_models(monkeypatch, caplog):
    embedder = FakeEmbedder(
        {
            "How neurons talk\nSignals cross the synapse.": [0.0, 0.0, 0.0, 1.0],
            "Glia": [1.0, 0.0, 0.0, 0.0],
        }
    )
    client, started, _, _ = _start(monkeypatch, embedder)
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]
    store = ExploreStore(client, "u1")
    existing = store.create_view(
        session_id,
        parent_id=first_id,
        edge="deeper",
        title="Glia overview",
        icon="brain",
        region="molecules",
        summary="Glia support neurons.",
    )
    store.update_view(existing["id"], {"embedding": [1.0, 0.0, 0.0, 0.0]})
    # Trail ends somewhere else so the revisit is appended.
    store.update_session(session_id, {"trail": [existing["id"], first_id]})
    # Sleep mode: these must not be called.
    orchestrator = _orch({"title": "should not be generated"})
    ui = _ui(SOURCE2)
    _wire(monkeypatch, orchestrator, ui, embedder)

    with caplog.at_level("INFO", logger="app.explore.ml"):
        events = _parse(
            list(
                stream_explore(
                    _ctx(client),
                    ExploreStreamParams(
                        session_id=session_id,
                        from_view_id=first_id,
                        gesture="deeper",
                        piece={"kind": "related", "ref": "Glia", "text": "Glia"},
                    ),
                )
            )
        )

    assert [event["type"] for event in events] == ["session", "plan", "done"]
    assert events[0]["session"]["links"] == [{"from": first_id, "to": existing["id"], "kind": "deeper"}]
    plan = next(event for event in events if event["type"] == "plan")
    assert plan["view"]["id"] == existing["id"]
    assert plan["view"]["provisional"] is False
    assert events[-1]["view"]["id"] == existing["id"]
    assert orchestrator.calls == [] and ui.calls == []
    assert len(client.rows("explore_views")) == 2
    row = next(r for r in client.rows("explore_views") if r["id"] == existing["id"])
    assert row["parent_id"] == first_id and row["edge"] == "deeper"
    session = next(r for r in client.rows("explore_sessions") if r["id"] == session_id)
    assert session["trail"] == [existing["id"], first_id, existing["id"]]
    assert session["links"] == [{"from": first_id, "to": existing["id"], "kind": "deeper"}]
    messages = [record.getMessage() for record in caplog.records if "explore ml" in record.getMessage()]
    assert messages and "repeats_avoided=1" in messages[-1] and "distinct_regions=2" in messages[-1]


def test_revisit_keeps_the_reused_views_parent_and_edge(monkeypatch):
    embedder = FakeEmbedder(
        {
            "How neurons talk\nSignals cross the synapse.": [0.0, 0.0, 0.0, 1.0],
            "Glia": [1.0, 0.0, 0.0, 0.0],
        }
    )
    client, started, _, _ = _start(monkeypatch, embedder)
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]
    store = ExploreStore(client, "u1")
    existing = store.create_view(
        session_id,
        parent_id=first_id,
        edge="asked",
        title="Glia overview",
        icon="brain",
        region="molecules",
        summary="Glia support neurons.",
    )
    store.update_view(existing["id"], {"embedding": [1.0, 0.0, 0.0, 0.0]})
    orchestrator = _orch({"title": "should not be generated"})
    ui = _ui(SOURCE2)
    _wire(monkeypatch, orchestrator, ui, embedder)

    step = invoke(
        get_action("explore_step"),
        _ctx(client),
        {
            "session_id": session_id,
            "from_view_id": first_id,
            "gesture": "deeper",
            "piece": {"kind": "related", "ref": "Glia", "text": "Glia"},
        },
    )
    detail = invoke(get_action("explore_session"), _ctx(client), {"session_id": session_id})
    assert detail["session"]["links"] == [{"from": first_id, "to": existing["id"], "kind": "deeper"}]
    assert step["view"]["id"] == existing["id"]
    assert step["view"]["parent_id"] == first_id and step["view"]["edge"] == "asked"
    row = next(r for r in client.rows("explore_views") if r["id"] == existing["id"])
    assert row["edge"] == "asked"
    assert len(client.rows("explore_views")) == 2


def test_dedupe_miss_generates_a_new_view_and_embeds_it(monkeypatch):
    embedder = FakeEmbedder(
        {
            "How neurons talk\nSignals cross the synapse.": [1.0, 0.0, 0.0, 0.0],
            "Glia": [0.0, 1.0, 0.0, 0.0],
        }
    )
    client, started, _, _ = _start(monkeypatch, embedder)
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]
    store = ExploreStore(client, "u1")
    existing = store.create_view(
        session_id,
        parent_id=first_id,
        edge="deeper",
        title="Glia overview",
        icon="brain",
        region="molecules",
        summary="Glia support neurons.",
    )
    store.update_view(existing["id"], {"embedding": [1.0, 0.0, 0.0, 0.0]})
    orchestrator = _orch(DEEPER_PLAN)
    ui = _ui(tokens=['root = Page([t])\n', 't = Text("A stronger view of the synapse.")'])
    _wire(monkeypatch, orchestrator, ui, embedder)

    events = _parse(
        list(
            stream_explore(
                _ctx(client),
                ExploreStreamParams(
                    session_id=session_id,
                    from_view_id=first_id,
                    gesture="deeper",
                    piece={"kind": "related", "ref": "Glia", "text": "Glia"},
                ),
            )
        )
    )
    types = [event["type"] for event in events]
    assert "error" not in types
    assert orchestrator.calls and ui.calls
    done = events[-1]["view"]
    assert done["id"] not in (first_id, existing["id"])
    assert done["edge"] == "deeper" and done["parent_id"] == first_id
    assert done["position"] is not None
    row = next(r for r in client.rows("explore_views") if r["id"] == done["id"])
    assert row["embedding"] and row["position"] == done["position"]


def test_mmr_order_prefers_diverse_candidates():
    items = [
        {"title": "A", "region": "r"},
        {"title": "B", "region": "r"},
        {"title": "C", "region": "r"},
    ]
    vectors = [[0.8, 0.0, 0.6], [0.76, 0.0, 0.57], [0.65, 0.76, 0.0]]
    ranked = ml.rank_candidates(items, vectors, query_vector=[1.0, 0.0, 0.0], lambda_=0.7)
    assert [item["title"] for item in ranked] == ["A", "C", "B"]


def test_rank_plan_prefers_unseen_region_caps_ghosts_and_embeds_in_one_batch():
    ghosts = [
        {"title": f"Ghost {index}", "icon": "lightbulb", "region": "cells", "relation": "related", "from": "v1"}
        for index in range(5)
    ] + [
        {"title": "Ghost 5", "icon": "lightbulb", "region": "molecules", "relation": "related", "from": "v1"}
    ]
    related = [{"title": "Related 1", "icon": "brain", "relation": "part_of"}]
    vectors = {
        "Related 1": [0.9, 0.1, 0.0, 0.0],
        **{f"Ghost {index}": [1.0, 0.0, 0.0, 0.0] for index in range(5)},
        "Ghost 5": [0.5, 0.0, 0.0, 0.0],
    }
    embedder = FakeEmbedder(vectors)
    run = type(
        "Run",
        (),
        {
            "views": [
                {"id": "v1", "title": "Seen", "region": "cells", "embedding": [1.0, 0.0, 0.0, 0.0], "related": []}
            ],
            "current_view": {"id": "v1", "embedding": [1.0, 0.0, 0.0, 0.0], "related": []},
        },
    )()
    plan = agent.Plan(
        title="Current",
        icon="brain",
        region="cells",
        summary="",
        brief="",
        related=related,
        ghosts=ghosts,
    )
    ranked = ml.rank_plan(run, plan, embedder=embedder)
    assert len(embedder.calls) == 1
    assert set(embedder.calls[0]) == {"Related 1", *[f"Ghost {index}" for index in range(6)]}
    assert len(ranked.ghosts) == 4
    assert ranked.ghosts[0]["title"] == "Ghost 5"  # unseen region beats seen region coverage
    assert ranked.related == related


def test_no_key_path_is_unchanged(monkeypatch):
    client = _Client()
    orchestrator = _orch(START_PLAN)
    ui = _ui(SOURCE)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: orchestrator)
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(ml, "get_embedder", lambda: None)

    result = invoke(get_action("explore_start"), _ctx(client), {"topic": "neuroscience"})
    assert result["view"]["position"] is None
    row = client.rows("explore_views")[0]
    assert "embedding" not in row
    # No dedupe: a deeper step still calls the models and creates a new view.
    orchestrator.json_response = DEEPER_PLAN
    ui.text_response = SOURCE2
    step = invoke(
        get_action("explore_step"),
        _ctx(client),
        {"session_id": result["session"]["id"], "from_view_id": result["view"]["id"], "gesture": "deeper"},
    )
    assert step["view"]["id"] != result["view"]["id"]
    assert step["view"]["position"] is None
    assert len(client.rows("explore_views")) == 2
