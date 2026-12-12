"""Agent 2, Plan: reads the source pages and splits the course into mini steps."""

from __future__ import annotations

import json
from typing import Any

from ..agents.client import LLM
from ..agents.tree import READ_PAGE_TOOL, build_index, read_page_tool
from .ask import ask, language_line
from .schemas import Config, Plan

SYSTEM = """\
You plan a short course a student takes in Kolmi, their class's shared notebook. Another agent
writes each step's screen from your brief, and a reviewer reads the result.

Read the pages the course is built from (read_page; any other page in the index too, if it
helps), then decide the steps the course needs and how each one teaches. A good step
usually goes the way a good lesson does: why the idea exists, one concrete case, a scene whose
drawing changes while it is told, then a check or a try on just that. Some steps are mostly a
scene, some mostly exercises, an exam-style question, whatever fits the idea; don't give every
step the same shape, and never ask about something before it has been told. Each step is one
screen the student walks through in a minute or two.

First decide what the student should be able to answer or do at the end, in a sentence: that
is the course's "description". Then plan the steps that get there and nothing that is only
related. For scale: in the class's hand-made course, a whole lesson ("why Spring Boot exists")
is about five scenes and a check, so a narrow question is a few steps, like one such lesson; "the
whole unit" gets more, but still one sitting (the student can ask for another course). Stay on
the course's subject and topic: the notes you read are there to build it, not to wander into
what else they cover. When they say how much time they have, the course fits it. A check goes in
the step of the idea it checks, not in a step of its own, and no step is there only to sum up
what the others said. Before you answer, go through your steps once more and drop any the
course would still reach its goal without.

Answer with a JSON object:
- "title": the course's title; "description": that goal, in one line.
- "steps": in order, each with a "title" and a "brief": what the screen does and how, with the
  material it needs from the notes (the cases, the code, the numbers), so its writer doesn't
  have to guess. The writer gets its own brief, the course's and the source pages, and may read
  more, but your brief is what tells it what this screen is for.

The judgement for this kind of course:

"""


def run_plan(
    llm: LLM,
    *,
    config: Config,
    tree: list[dict[str, Any]],
    read_page,
    skills: str,
    language: str,
) -> tuple[Plan, list[int]]:
    """The plan, and the pages it read."""
    titles = {n["id"]: n.get("title") for n in tree}
    parts = [
        language_line(language),
        "",
        f"Course: {config.title}",
        f"Settings: {json.dumps(config.settings.model_dump(), ensure_ascii=False)}",
        "",
        "What the student wants:",
        config.brief,
        "",
        "Pages to build it from:",
        *([f"[{s}] {titles.get(s)}" for s in config.sources] or ["(none chosen: look in the index)"]),
        "",
        "The class's notes, as an index:",
        build_index(tree),
    ]
    reads: list[int] = []
    plan = ask(
        llm,
        SYSTEM + skills,
        "\n".join(parts),
        Plan,
        tools=[READ_PAGE_TOOL],
        run_tool=read_page_tool(tree, read_page, reads),
    )
    return plan, reads
