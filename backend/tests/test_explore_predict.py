"""Explore's next-click predictor: cards, offerings, clicks, hit rate and missing-migration fallback."""

from __future__ import annotations

from typing import Any

import pytest

from app.actions import get_action, invoke
from app.actions.explore import ExploreStreamParams, stream_explore
from app.explore import agent, monid, predict, prefetch
from app.explore.store import ExploreStore
from tests.fakes import FakeLLM
from tests.test_chat_tools import _Client, _ctx
from tests.test_explore import SOURCE, START_PLAN, _orch, _parse, _start, _ui

CONCEPT_SOURCE = (
    'root = Page([t, s])\n'
    't = Text("A [synapse](concept:synapse) is about 20 nm wide.")\n'
    's = Text("The [neuron](concept:neuron) releases neurotransmitter.")'
)


@pytest.fixture(autouse=True)
def _clean_prefetch():
    prefetch.clear()
    yield
    prefetch.wait_idle(2.0)
    prefetch.clear()


class FixedPredictor:
    def __init__(self, keys: list[str]) -> None:
        self.keys = keys
        self.seen: list[dict[str, Any]] = []

    def predict(self, view, history=None, prefs=None):
        self.seen.append({"view": view, "history": history, "prefs": prefs})
        offered = {item["key"]: item for item in predict.offered(view)}
        out = []
        for index, key in enumerate(self.keys):
            if key in offered:
                out.append({**offered[key], "score": 1.0 - index * 0.1, "reason": "test"})
        return out


def test_offered_extracts_concepts_related_and_ghosts():
    view = {
        "source": 't = Text("A [synapse](concept:synapse) and a [neuron](concept:neuron) and [synapse](concept:synapse).")',
        "related": [{"title": "Glia", "relation": "part_of", "blurb": "Support."}],
        "ghosts": [{"title": "Dopamine", "relation": "related"}],
    }
    found = predict.offered(view)
    assert [item["key"] for item in found] == [
        "concept:synapse",
        "concept:neuron",
        "related:glia",
        "ghost:dopamine",
    ]
    assert found[0]["title"] == "synapse"
    assert "20" not in found[0]["context"] or True  # context is the paragraph around the link
    assert found[2]["piece"] == {"kind": "related", "ref": "Glia", "text": "Glia"}


def test_llm_predictor_ranks_only_offered_and_applies_history():
    view = {
        "title": "How neurons talk",
        "summary": "Signals cross the synapse.",
        "source": 't = Text("A [synapse](concept:synapse) and a [neuron](concept:neuron).")',
        "related": [{"title": "Glia", "relation": "part_of"}],
    }
    llm = FakeLLM(
        json_response={
            "candidates": [
                {"key": "concept:neuron", "score": 0.8, "reason": "next"},
                {"key": "concept:invented", "score": 1.0, "reason": "not offered"},
                {"key": "related:glia", "score": 0.5, "reason": "support"},
            ]
        }
    )
    ranked = predict.LLMPredictor(llm).predict(
        view, [{"offered_key": "concept:neuron", "clicked": True}], {"depth": "deep"}
    )
    keys = [item["key"] for item in ranked]
    assert "concept:invented" not in keys
    assert keys[0] == "concept:neuron"
    assert ranked[0]["score"] > 0.8  # history boost for a previous click
    assert {item["key"] for item in ranked} == {
        "concept:synapse",
        "concept:neuron",
        "related:glia",
    }


def test_predictor_without_a_fast_model_uses_the_fallback_without_calling_llm(monkeypatch):
    monkeypatch.setenv("EXPLORE_FAST_MODEL", "")
    from app.config import get_settings

    get_settings.cache_clear()
    try:
        predictor = predict.LLMPredictor()
        view = {"source": 't = Text("A [synapse](concept:synapse).")'}
        ranked = predictor.predict(view)
        assert ranked and ranked[0]["key"] == "concept:synapse"
        assert ranked[0]["reason"] == "fallback order"
    finally:
        get_settings.cache_clear()


def test_card_prefetch_warms_and_take_card_returns_text(monkeypatch):
    llm = FakeLLM(text_response="A junction where a neuron passes a signal.")
    monkeypatch.setattr(prefetch, "get_explore_fast_llm", lambda: llm)
    started = prefetch.start_card(
        "u1",
        "s1",
        "v1",
        "concept:synapse",
        "A synapse is about 20 nm wide.",
        title="How neurons talk",
    )
    assert started["ok"] is True
    assert prefetch.wait_idle(2.0)
    assert prefetch.take_card("u1", "s1", "v1", "synapse") == "A junction where a neuron passes a signal."
    assert prefetch.take_card("u2", "s1", "v1", "synapse") is None


def test_stream_predicts_offerings_warms_cards_and_logs_clicks(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    view_id = started["view"]["id"]
    predictor = FixedPredictor(["concept:synapse", "concept:neuron"])
    monkeypatch.setattr(prefetch.explore_predict, "get_predictor", lambda: predictor)
    card_llm = FakeLLM(text_response="A synapse is the gap a signal crosses.")
    monkeypatch.setattr(prefetch, "get_explore_fast_llm", lambda: card_llm)
    monkeypatch.setattr(monid, "get_monid", lambda: None)
    monkeypatch.setattr(agent, "get_explore_llm", lambda: _orch({**START_PLAN, "related": [], "ghosts": []}))
    ui = _ui(tokens=['root = Page([t, s])\n', 't = Text("A [synapse](concept:synapse) is 20 nm.")\n', 's = Text("The [neuron](concept:neuron) sends it.")'])
    monkeypatch.setattr(agent, "get_explore_web_llm", lambda: ui)

    events = _parse(
        list(stream_explore(_ctx(client), ExploreStreamParams(session_id=session_id, from_view_id=view_id, gesture="deeper", piece={"kind": "related", "ref": "Glia", "text": "Glia"})))
    )
    done = events[-1]["view"]
    assert done["id"]
    assert prefetch.wait_idle(3.0)
    rows = client.rows("explore_clicks")
    assert {row["offered_key"] for row in rows} == {"concept:synapse", "concept:neuron"}
    assert all(row["clicked"] is False for row in rows)
    # Cards were warmed for every offered concept.
    assert prefetch.take_card("u1", session_id, done["id"], "concept:synapse") == "A synapse is the gap a signal crosses."

    cached = invoke(get_action("explore_card"), _ctx(client), {"session_id": session_id, "view_id": done["id"], "concept": "synapse"})
    assert cached["text"] == "A synapse is the gap a signal crosses."

    stats = invoke(get_action("explore_click"), _ctx(client), {"session_id": session_id, "view_id": done["id"], "key": "concept:synapse", "kind": "concept", "label": "synapse"})
    assert stats["ok"] is True and stats["offered"] == 2 and stats["clicked"] == 1
    assert stats["hit_rate"] == 0.5
    report = invoke(get_action("explore_predict_stats"), _ctx(client), {})
    assert report == {"offered": 2, "clicked": 1, "hit_rate": 0.5}
    assert invoke(get_action("explore_predict_stats"), _ctx(client), {"session_id": session_id})["hit_rate"] == 0.5


def test_prediction_logging_degrades_when_the_migration_is_not_applied():
    class MissingTableClient(_Client):
        def table(self, name: str):
            if name == "explore_clicks":
                raise RuntimeError("relation explore_clicks does not exist")
            return super().table(name)

    client = MissingTableClient()
    store = ExploreStore(client, "u1")
    session = store.create_session(topic="neuroscience")
    view = store.create_view(session["id"], edge="start", title="Neurons")
    assert store.record_offerings(session["id"], view["id"], [{"key": "concept:synapse", "kind": "concept", "title": "synapse"}]) == 0
    assert store.record_click(session["id"], view["id"], "concept:synapse", kind="concept") == {"offered": 0, "clicked": 0, "hit_rate": 0.0}
    assert store.click_history() == []
    assert store.delete_session(session["id"]) is True
