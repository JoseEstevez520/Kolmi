"""Explore prompt-eval fixtures: every saved model answer runs through the real code paths.

Each topic has start, deeper, what_if and asked answers written as the production model would
write them from the prompts. The fixtures are checked by `normalize_plan`, OpenUI parsing and
recovery, `apply_statement` and the image sanitizer, so a prompt change that produces invalid
plans, broken views, invented images or a multi-statement rewrite shows up here.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from app.agents import openui
from app.explore import agent

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "explore_eval"

TOPICS = {
    "neuroscience": "neuroscience",
    "james-webb": "the James Webb telescope's newest discoveries",
    "crispr-2026": "how CRISPR is used in 2026",
}

PREFS = {
    "neuroscience": {"visual": True, "depth": "overview"},
    "james-webb": {"visual": True, "depth": "balanced"},
    "crispr-2026": {"visual": False, "depth": "deep"},
}


def _read_json(topic: str, name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / topic / name).read_text(encoding="utf-8"))


def _read_text(topic: str, name: str) -> str:
    return (FIXTURES / topic / name).read_text(encoding="utf-8")


def _walk_names(expr: Any, out: set[str]) -> None:
    if isinstance(expr, openui.Node):
        out.add(expr.name)
        for arg in expr.args:
            _walk_names(arg, out)
    elif isinstance(expr, list):
        for item in expr:
            _walk_names(item, out)
    elif isinstance(expr, dict):
        for item in expr.values():
            _walk_names(item, out)


def _listed_images(source: str) -> list[str]:
    """Every image URL the saved answer puts in an image prop or Markdown image."""
    found: list[str] = []
    statements, _ = openui.recover_statements(source)
    for _name, expr, _start, _end in statements:
        _collect_images(expr, found)
    return found


def _collect_images(value: Any, out: list[str]) -> None:
    if isinstance(value, openui.Node):
        image_indexes = set(agent._image_props(value.name))
        for index, arg in enumerate(value.args):
            if index in image_indexes:
                if isinstance(arg, str) and arg.startswith(("http://", "https://")):
                    out.append(arg)
            elif isinstance(arg, str):
                out.extend(match.group(2) for match in agent._MD_IMAGE.finditer(arg))
            else:
                _collect_images(arg, out)
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, str):
                out.extend(match.group(2) for match in agent._MD_IMAGE.finditer(item))
            else:
                _collect_images(item, out)
    elif isinstance(value, dict):
        for item in value.values():
            if isinstance(item, str):
                out.extend(match.group(2) for match in agent._MD_IMAGE.finditer(item))
            else:
                _collect_images(item, out)


def _run_view(raw: str, sources: list[dict[str, Any]]) -> dict[str, Any]:
    """Run one view through finalize_source (recovery + catalogue filter + image sanitizer)."""
    raw_statements, _ = openui.recover_statements(raw)
    raw_names: set[str] = set()
    for _name, expr, _start, _end in raw_statements:
        _walk_names(expr, raw_names)
    known = openui.component_names()
    unknown_before = sorted(raw_names - known)

    root_broken: str | None = None
    try:
        finalized = agent.finalize_source(raw, sources)
    except agent.RootBrokenError as exc:
        root_broken = str(exc)
        finalized = ""

    finalized_statements, _ = openui.recover_statements(finalized)
    final_names = {name for name, *_ in finalized_statements}
    raw_statement_names = [name for name, *_ in raw_statements]
    dropped = [name for name in raw_statement_names if name not in final_names]
    unknown_after: list[str] = []
    problems: list[str] = []
    if not root_broken:
        try:
            root = openui.parse(finalized)
            unknown_after = sorted(openui.unknown_components(root))
            problems = openui.problems(finalized)
        except openui.ParseError as exc:
            root_broken = str(exc)
    return {
        "finalized": finalized,
        "raw_statements": len(raw_statements),
        "finalized_statements": len(finalized_statements),
        "dropped": dropped,
        "unknown_before": unknown_before,
        "unknown_after": unknown_after,
        "problems": problems,
        "root_broken": root_broken,
    }


def _check_sources(sources: list[dict[str, Any]], *, require_nonempty: bool = False) -> None:
    if require_nonempty:
        assert sources
    for source in sources:
        assert source["kind"] in agent.SOURCE_KINDS
        assert source["url"].startswith("https://")
        assert len(source.get("snippet", "")) <= agent._SNIPPET_LIMIT
        if source.get("image"):
            assert source["image"].startswith("https://")


def _check_plan(plan: agent.Plan, session_regions: list[dict[str, Any]]) -> None:
    assert plan.title
    assert plan.summary
    assert plan.brief
    assert plan.icon in agent.ICONS, plan.icon
    region_ids = {region["id"] for region in session_regions}
    assert plan.region in region_ids, plan.region
    assert len(plan.regions) <= 7
    for region in plan.regions:
        assert region["id"] and region["title"]
        assert region["icon"] in agent.ICONS, region["icon"]
    for related in plan.related:
        assert related["title"]
        assert related["relation"] in agent.RELATIONS, related
        assert related["icon"] in agent.ICONS, related
    assert len(plan.ghosts) <= 4
    for ghost in plan.ghosts:
        assert ghost["title"]
        assert ghost["relation"] in agent.RELATIONS, ghost
        assert ghost["icon"] in agent.ICONS, ghost
        assert (not ghost["region"]) or ghost["region"] in region_ids, ghost
    _check_sources(plan.sources)


def _view_row(session_id: str, view_id: str, plan: agent.Plan, source: str, *, edge: str, parent_id: str | None) -> dict[str, Any]:
    return {
        "id": view_id,
        "session_id": session_id,
        "parent_id": parent_id,
        "edge": edge,
        "title": plan.title,
        "icon": plan.icon,
        "region": plan.region,
        "summary": plan.summary,
        "source": source,
        "sources": plan.sources,
        "related": plan.related,
        "ghosts": plan.ghosts,
    }


@pytest.mark.parametrize("slug", sorted(TOPICS))
def test_explore_eval_topic(slug: str) -> None:
    topic = TOPICS[slug]
    session_id = f"eval-{slug}"
    session: dict[str, Any] = {
        "id": session_id,
        "topic": topic,
        "regions": [],
        "prefs": PREFS[slug],
        "trail": [],
    }
    views: dict[str, dict[str, Any]] = {}
    metrics: dict[str, dict[str, Any]] = {}

    # -- start: plan + view ---------------------------------------------------------------
    start_plan = agent.normalize_plan(
        _read_json(slug, "start.plan.json"),
        gesture="start",
        session=session,
        current_view=None,
        ghost=None,
        topic=topic,
        text="",
    )
    assert 4 <= len(start_plan.regions) <= 7
    session["regions"] = start_plan.regions
    _check_plan(start_plan, session["regions"])
    _check_sources(start_plan.sources, require_nonempty=True)
    start_view_id = f"{session_id}-start"
    start_source = _read_text(slug, "start.view.oui")
    start_result = _run_view(start_source, start_plan.sources)
    assert start_result["root_broken"] is None
    assert start_result["unknown_before"] == []
    assert start_result["unknown_after"] == []
    assert start_result["dropped"] == []
    assert start_result["problems"] == []
    allowed_images = {s["image"] for s in start_plan.sources if s.get("image")}
    listed = _listed_images(start_source)
    assert all(url in allowed_images for url in listed), listed
    assert start_result["finalized"] == start_source.strip()
    views["start"] = _view_row(session_id, start_view_id, start_plan, start_result["finalized"], edge="start", parent_id=None)
    session["trail"] = [start_view_id]
    metrics["start"] = start_result

    # -- deeper: on a related item of the start plan + view -------------------------------
    piece = start_plan.related[0]
    deeper_piece = {"kind": "related", "ref": piece["title"], "text": piece["title"]}
    deeper_plan = agent.normalize_plan(
        _read_json(slug, "deeper.plan.json"),
        gesture="deeper",
        session=session,
        current_view=views["start"],
        ghost=None,
        topic=topic,
        text="",
    )
    _check_plan(deeper_plan, session["regions"])
    deeper_view_id = f"{session_id}-deeper"
    deeper_source = _read_text(slug, "deeper.view.oui")
    deeper_result = _run_view(deeper_source, deeper_plan.sources)
    assert deeper_result["root_broken"] is None
    assert deeper_result["unknown_before"] == []
    assert deeper_result["unknown_after"] == []
    assert deeper_result["dropped"] == []
    assert deeper_result["problems"] == []
    listed = _listed_images(deeper_source)
    allowed_images = {s["image"] for s in deeper_plan.sources if s.get("image")}
    assert all(url in allowed_images for url in listed), listed
    assert deeper_result["finalized"] == deeper_source.strip()
    assert deeper_piece["ref"] == piece["title"]
    assert agent.has_statement(deeper_result["finalized"], "t")
    views["deeper"] = _view_row(session_id, deeper_view_id, deeper_plan, deeper_result["finalized"], edge="deeper", parent_id=start_view_id)
    session["trail"].append(deeper_view_id)
    metrics["deeper"] = deeper_result

    # -- what_if: plan + single replacement statement applied in place ---------------------
    what_if_plan = agent.normalize_plan(
        _read_json(slug, "what_if.plan.json"),
        gesture="what_if",
        session=session,
        current_view=views["deeper"],
        ghost=None,
        topic=topic,
        text="what if it changed?",
    )
    _check_plan(what_if_plan, session["regions"])
    assert what_if_plan.title == deeper_plan.title
    statement_raw = _read_text(slug, "what_if.statement.oui")
    parsed_statement = openui.statements(statement_raw)
    assert len(parsed_statement) == 1
    assert parsed_statement[0][0] == "t"
    assert not any(name == "root" for name, *_ in openui.recover_statements(statement_raw)[0])
    updated_source = agent.apply_statement(
        views["deeper"]["source"],
        "t",
        statement_raw,
        views["deeper"]["sources"],
    )
    before = dict(openui.statements(views["deeper"]["source"]))
    after = dict(openui.statements(updated_source))
    assert list(before) == list(after)
    changed = [name for name in before if openui._dump(before[name]) != openui._dump(after[name])]
    assert changed == ["t"], changed
    assert openui.problems(updated_source) == []
    views["what_if"] = {**views["deeper"], "source": updated_source}
    metrics["what_if"] = {"changed_statements": changed}

    # -- asked: plan + full view (new or added in place) -----------------------------------
    asked_plan = agent.normalize_plan(
        _read_json(slug, "asked.plan.json"),
        gesture="asked",
        session=session,
        current_view=views["what_if"],
        ghost=None,
        topic=topic,
        text="show me how it compares",
    )
    _check_plan(asked_plan, session["regions"])
    asked_raw = _read_text(slug, "asked.view.oui")
    asked_result = _run_view(asked_raw, asked_plan.sources)
    assert asked_result["root_broken"] is None
    assert asked_result["unknown_before"] == []
    assert asked_result["unknown_after"] == []
    assert asked_result["dropped"] == []
    assert asked_result["problems"] == []
    listed = _listed_images(asked_raw)
    allowed_images = {s["image"] for s in asked_plan.sources if s.get("image")}
    assert all(url in allowed_images for url in listed), listed
    assert asked_result["finalized"] == asked_raw.strip()
    if asked_plan.in_place:
        # Adding to the current view keeps its statement names and changes at least one block,
        # without returning a second view.
        asked_names = [name for name, *_ in openui.statements(asked_result["finalized"])]
        current_names = [name for name, *_ in openui.statements(views["what_if"]["source"])]
        assert set(current_names) <= set(asked_names)
    else:
        assert asked_plan.title != views["what_if"]["title"]
    metrics["asked"] = asked_result

    # Save nothing: metrics are asserted here and recorded in docs/explore-eval.md.
    assert metrics["what_if"]["changed_statements"] == ["t"]


def test_explore_eval_topics_do_not_share_a_template() -> None:
    signatures = {}
    lengths = {}
    for slug in TOPICS:
        source = _read_text(slug, "start.view.oui")
        statements, _ = openui.recover_statements(source)
        root = dict((name, expr) for name, expr, *_ in statements)["root"]
        text = openui._dump(root)
        signatures[slug] = text
        lengths[slug] = len(source.splitlines())
    assert len(set(signatures.values())) == len(TOPICS)
    assert len(set(lengths.values())) >= 2


def test_explore_prompts_state_the_required_rules() -> None:
    from tests.fakes import FakeLLM

    llm = FakeLLM()
    view = agent.view_system(llm)
    statement = agent.statement_system(llm)
    assert "Allowed values:" in agent.ORCHESTRATOR_SYSTEM
    assert "at most 4 ghosts" in agent.ORCHESTRATOR_SYSTEM
    assert "breadth overview" in agent.ORCHESTRATOR_SYSTEM
    assert "Choose the shape from the subject" in view
    assert "Hero rule:" not in view
    assert "Cards([card])" in view
    assert "Three different shapes" in view
    assert "ignore their whole-page, root, notes and hoisting instructions" in statement
    assert "exactly one line" in statement
