"""Agent 3, Screens: writes one step's screen, with the catalogue in front of it."""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path
from typing import Any

from ..agents import openui
from ..agents.client import LLM
from ..agents.tree import READ_PAGE_TOOL, read_page_tool
from ..agents.web import draw_visuals
from .ask import language_line
from .content import drop_broken, normalize, problems
from .scenes import HEIGHT, draw_scene, pending
from .schemas import Config, Plan

log = logging.getLogger(__name__)

SOURCE_CHARS = 8000
BRIEF_CHARS = 400  # of each other step's brief, in a screen's outline
SOURCES_CHARS = 24000

SYSTEM = """\
You write one screen of a short course a student takes in Kolmi, their class's shared notebook.
The plan gives you the course and your step's brief; the class's pages give you the material,
and you may read any other page in the index (read_page) when your step needs it. Write only
your step: the steps before and after it have their own screens, and what the earlier ones told
the student already knows, so build on it instead of telling it again. An idea with moving parts is
best told as a scene, then checked with an exercise that uses what was just said and nothing
that wasn't. Each `why` says what to look at, not only which answer is right.

Answer with the screen as a JSON object, {"blocks": [...]}, in the format below.

The judgement for this kind of course:

"""


@lru_cache
def _guide() -> str:
    format_ = (Path(__file__).parent / "screen_format.md").read_text(encoding="utf-8").strip()
    return f"{format_}\n\n{openui.course_prompt()}"


def system(skills: str) -> str:
    return f"{SYSTEM}{skills}\n\n{_guide()}"


def sources_text(pages: list[dict[str, Any]]) -> str:
    """The source pages' Markdown, each cut to a fair share."""
    parts, total = [], 0
    for page in pages:
        markdown = (page.get("content_md") or "").strip()[:SOURCE_CHARS]
        if not markdown or total > SOURCES_CHARS:
            continue
        total += len(markdown)
        parts.append(f"## {page.get('title')}\n\n{markdown}")
    return "\n\n".join(parts) or "(no pages: write from what the brief says)"


AGENT_ON = (
    "The student has their own AI agent connected to Kolmi over the MCP, and has used it: a `long` "
    "exercise is a project they can really start, their agent sets it up on their computer."
)
AGENT_OFF = (
    "The student has not connected an AI agent to Kolmi yet. A `long` exercise needs one: the screen "
    "shows them where to connect it, but it is extra work before they can start, so it has to be worth it."
)


def agent_line(agent: bool | None) -> str:
    """What the writers know about the student's own AI agent, from their profile."""
    if agent is None:
        return ""
    return AGENT_ON if agent else AGENT_OFF


def _brief(config: Config, plan: Plan, at: int, sources: str, language: str, agent: bool | None = None) -> str:
    step = plan.steps[at]
    # Every step's brief, so a screen builds on what the earlier ones told instead of telling it
    # again: the screens are written at the same time and never see each other.
    outline = "\n".join(
        f"{i + 1}. {s.title}" + ("" if i == at else f": {s.brief[:BRIEF_CHARS]}")
        for i, s in enumerate(plan.steps)
    )
    return "\n".join(
        [
            language_line(language),
            "",
            f"Course: {plan.title}. {plan.description}",
            f"What the student wants: {config.brief}",
            agent_line(agent),
            "",
            "The steps:",
            outline,
            "",
            f"Your step, {at + 1}: {step.title}",
            step.brief,
            "",
            "The class's pages it is built from:",
            sources,
        ]
    )


def write_screen(
    llm: LLM,
    draw_llm: LLM,
    *,
    system_prompt: str,
    config: Config,
    plan: Plan,
    at: int,
    sources: str,
    language: str,
    note: str = "",
    previous: dict[str, Any] | None = None,
    tree: list[dict[str, Any]] | None = None,
    read_page=None,
    index: str = "",
    agent: bool | None = None,
) -> dict[str, Any]:
    """One step's screen, ready to save: {"data": {"blocks": [...]}, "dropped": [...], "tries": n}.

    A screen that can't be drawn goes back once with what is wrong. Then the OpenUI visuals are
    drawn, and whatever still can't be drawn is left out. Raises when nothing is left.
    """
    request = _brief(config, plan, at, sources, language, agent)
    if read_page and index:
        request += f"\n\nThe class's notes, as an index (read_page reads any of them):\n{index}"
    if note:
        request += (
            f"\n\nA reviewer read the whole course and sent this screen back: {note}\n"
            f"Your previous screen:\n{json.dumps((previous or {}).get('blocks', []), ensure_ascii=False)}"
        )
    screen: dict[str, Any] = {"blocks": []}
    found: list[str] = []
    tries = 0
    for attempt in range(2):
        tries += 1
        prompt = request
        if attempt:
            prompt += (
                "\n\nYour screen cannot be drawn as it is:\n- " + "\n- ".join(found[:12])
                + "\nAnswer again with the whole screen, fixed."
            )
        try:
            if read_page and tree is not None:
                answer = llm.complete_with_tools(system_prompt, prompt, [READ_PAGE_TOOL], read_page_tool(tree, read_page, []))
            else:
                answer = llm.complete_json(system_prompt, prompt)
            screen = normalize(answer)
        except ValueError as exc:
            found = [f"the answer was not a JSON object ({exc})"]
            continue
        found = problems(screen)
        if not found:
            break
    for block in screen["blocks"]:
        for node in block.get("children") or []:
            if node.get("type") == "openui" and not openui.problems(node.get("source") or ""):
                try:
                    node["source"], _ = draw_visuals(draw_llm, node["source"], language=language, notes=sources)
                except Exception as exc:  # a visual never fails the screen
                    log.warning("could not draw the visuals of step %s: %s", at + 1, exc)
    for block in screen["blocks"]:
        if pending(block):
            try:
                piece = draw_scene(draw_llm, block, language=language, notes=sources)
            except Exception as exc:  # the scene is read as text instead
                log.warning("could not draw a scene of step %s: %s", at + 1, exc)
                piece = ""
            if piece:
                block.update(piece=piece, height=block.get("height") or HEIGHT)
    screen, dropped = drop_broken(screen)
    if not screen["blocks"]:
        raise ValueError("the screen could not be drawn: " + "; ".join((found or dropped)[:5]))
    return {"data": screen, "dropped": dropped, "tries": tries}
