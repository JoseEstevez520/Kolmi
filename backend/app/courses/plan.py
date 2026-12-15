"""Agent 2, Plan: reads the source pages and splits the course into mini steps."""

from __future__ import annotations

import json
from typing import Any

from ..agents.client import LLM
from ..agents.tree import READ_PAGE_TOOL, build_index, read_page_tool
from .ask import ask, language_line
from .schemas import Config, Plan
from .screens import agent_line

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

Start from what the student should be able to answer or do at the end, in a sentence: that is
the course's "description", and every step is there to get them to it. Each extra step costs
them a minute or two and some attention, so a step that is only related, that only checks or
only sums up what others told, makes the course worse, not fuller: a check belongs in the step of
its idea. The notes cover more than this course; they are material, not a list to go through. A
narrow question is about one lesson; "the whole unit" is more, but still one sitting, and the
student can ask for another course. When they say how much time they have, it fits. Before you
answer, read your steps once more as the student would and take out any the course would reach
its goal without.

A step can also give the student a project on their own computer, done with their own AI agent
(a `long` exercise: a small starter project with TODOs and tests, which their agent sets up and
tutors them through while they write). It is optional and takes them longer than a screen.
Whether the student has an agent connected is in what you get. When a step has a project, its
brief says so and what the project practises.

<example>
A student who knows Java asks why Spring Boot exists. The class's hand-made lesson on it, as a
plan: "description": "Tell what you write yourself, what Spring does and what Spring Boot adds".
Steps: a web app with only Java (the whole path is yours; your part is small); library or
framework (who calls whom); what Spring does and what it still asked you to set up; Spring Boot
(server included, starters, defaults), with a piece to switch between the three and a check on
who does what; an app starting, line by line. Five steps, and nothing on controllers yet: that
is the next lesson.
</example>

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
    agent: bool | None = None,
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
        agent_line(agent),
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
