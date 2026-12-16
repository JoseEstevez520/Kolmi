"""Explore sketch contract: concept links, branch blurbs and span-deeper titles."""

from __future__ import annotations

from app.actions.explore import ExploreStreamParams, stream_explore
from app.agents import openui
from app.explore import agent
from app.explore import stream as explore_stream_module
from app.explore.sanitize import sanitize_markdown
from tests.test_chat_tools import _Client, _ctx
from tests.test_explore import (
    DEEPER_PLAN,
    SOURCE,
    START_PLAN,
    _orch,
    _parse,
    _start,
    _ui,
    _wire,
)

REGIONS = [
    {"id": "molecules", "title": "Molecules", "icon": "flask"},
    {"id": "cells", "title": "Cells", "icon": "brain"},
]


def _plan(raw_related):
    return agent.normalize_plan(
        {
            "title": "How neurons talk",
            "icon": "brain",
            "region": "cells",
            "summary": "Signals cross the synapse.",
            "brief": "Show the synapse.",
            "related": raw_related,
            "ghosts": [],
        },
        gesture="start",
        session={},
        current_view=None,
        ghost=None,
        topic="neuroscience",
        text="",
    )


def test_concept_links_survive_sanitizing_and_bad_ones_are_unwrapped():
    good = (
        "A [synapse](concept:synapse) and [DNA repair](concept:dna-repair) "
        "plus [a paper](https://example.com/paper)."
    )
    assert sanitize_markdown(good) == good

    too_long = "x" * 61
    bad = (
        "[space](concept:has space) [upper](concept:Synapse) [empty](concept:) "
        "[underscore](concept:snake_case) [slash](concept:foo/bar) "
        f"[long](concept:{too_long}) [js](javascript:alert(1)) [data](data:text/html,x) "
        "![img](concept:synapse)"
    )
    cleaned = sanitize_markdown(bad)
    for label in ("space", "upper", "empty", "underscore", "slash", "long", "js", "data", "img"):
        assert label in cleaned
    assert "concept:" not in cleaned and "javascript:" not in cleaned and "data:" not in cleaned
    assert "](" not in cleaned

    raw = (
        'root = Page([t, c])\n'
        't = Text("See [synapse](concept:synapse) and [bad](concept:Bad_Slug) and [js](javascript:alert(1)).")\n'
        'c = Card("Title", "Text", "concept:synapse")'
    )
    finalized = agent.finalize_source(raw)
    statements = dict(openui.statements(finalized))
    text = statements["t"].args[0]
    assert "[synapse](concept:synapse)" in text
    assert "bad" in text and "concept:Bad_Slug" not in text
    assert "js" in text and "javascript:" not in finalized
    assert len(statements["c"].args) <= 2
    assert agent._normalize_sources(
        [{"title": "Concept source", "url": "concept:synapse"}]
    ) == []


def test_blurb_is_normalized_trimmed_and_capped():
    plan = _plan(
        [
            {
                "title": "Glia",
                "icon": "brain",
                "relation": "part_of",
                "blurb": "  Support <b>cells</b>\nthat feed neurons.  ",
            },
            {
                "title": "Receptors",
                "icon": "flask",
                "relation": "leads_to",
                "blurb": "y" * 200,
            },
        ]
    )
    assert plan.related[0]["blurb"] == "Support cells that feed neurons."
    assert len(plan.related[1]["blurb"]) == agent.BLURB_LIMIT == 90


def test_related_items_are_capped_at_four_and_keep_two_or_more():
    raw = [
        {"title": f"Branch {index}", "icon": "lightbulb", "relation": "related", "blurb": "A door."}
        for index in range(6)
    ]
    plan = _plan(raw)
    assert [item["title"] for item in plan.related] == [
        "Branch 0",
        "Branch 1",
        "Branch 2",
        "Branch 3",
    ]
    two = _plan(raw[:2])
    assert len(two.related) == 2
    assert "2 to 4 related" in agent.ORCHESTRATOR_SYSTEM
    assert "blurb" in agent.ORCHESTRATOR_SYSTEM


def test_related_blurbs_flow_through_meta_done_and_storage(monkeypatch):
    client = _Client()
    noisy = {
        **START_PLAN,
        "related": [
            {"title": "Glia", "icon": "brain", "relation": "part_of", "blurb": "Feeds\nneurons."},
            {"title": "Myelin", "icon": "layers", "relation": "part_of", "blurb": "z" * 120},
        ],
    }
    ui = _ui(tokens=['root = Page([t, s])\n', 't = Text("**Fast.** Neurons signal fast.")\n', 's = Text("Old idea.")'])
    _wire(monkeypatch, _orch(noisy), ui)
    events = _parse(
        list(
            stream_explore(
                _ctx(client), ExploreStreamParams(gesture="start", topic="neuroscience")
            )
        )
    )
    meta = next(event for event in events if event["type"] == "meta")
    done = next(event for event in events if event["type"] == "done")["view"]
    expected = [
        {"title": "Glia", "icon": "brain", "relation": "part_of", "blurb": "Feeds neurons."},
        {"title": "Myelin", "icon": "layers", "relation": "part_of", "blurb": "z" * 90},
    ]
    assert meta["related"] == expected
    assert done["related"] == expected
    assert client.rows("explore_views")[0]["related"] == expected


def test_deeper_on_a_concept_span_titles_the_provisional_plan_after_the_concept(monkeypatch):
    client = _Client()
    started = _start(client, monkeypatch)
    session_id = started["session"]["id"]
    first_id = started["view"]["id"]
    orchestrator = _orch(DEEPER_PLAN)
    ui = _ui(tokens=['root = Page([t])\n', 't = Text("A stronger view of the synapse.")'])
    _wire(monkeypatch, orchestrator, ui)

    run = explore_stream_module._prepare(
        _ctx(client),
        ExploreStreamParams(
            session_id=session_id,
            from_view_id=first_id,
            gesture="deeper",
            piece={
                "kind": "span",
                "ref": "synapse",
                "text": "The synapse is the gap where one neuron signals the next.",
            },
        ),
    )
    events = _parse(list(explore_stream_module.events(run)))
    provisional = events[0]["view"]
    final_plan = events[1]["view"]
    assert provisional["provisional"] is True
    assert provisional["title"] == "synapse"
    assert final_plan["provisional"] is False
    assert final_plan["title"] == "Inside the synapse"
    assert final_plan["id"] == provisional["id"]


def test_prompts_describe_concepts_and_branch_blurbs():
    assert "3 to 6" in agent.EXPLORE_VIEW_GUIDE
    assert "concept:slug" in agent.EXPLORE_VIEW_GUIDE
    assert "[synapse](concept:synapse)" in agent.EXPLORE_VIEW_GUIDE
    assert "90" in agent.ORCHESTRATOR_SYSTEM
    assert "next doors" in agent.ORCHESTRATOR_SYSTEM
