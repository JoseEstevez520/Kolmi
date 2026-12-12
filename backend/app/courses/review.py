"""Agent 4, Reviewer: reads the whole course as the student would and sends back what doesn't work."""

from __future__ import annotations

from typing import Any

from ..agents.client import LLM
from ..agents.tree import READ_PAGE_TOOL, build_index, read_page_tool
from .ask import ask, language_line
from .content import readable
from .schemas import Config, Plan, Review

SYSTEM = """\
You review a short course a student is about to take in Kolmi, their class's shared notebook,
before they see it. Read it as they would, screen after screen, and judge it with your own
criterion: does it give them what they asked for, does each screen teach, would they get stuck
or bored anywhere?

You may send screens back to their writer, each with a short note on what to change. Send back
only what is clearly wrong or clearly weak (a mistake in the content, an exercise whose right
answer isn't right, a screen that doesn't teach what its title says); a matter of taste is not
worth it, and a course that works goes out as it is. Be sure of a fix before you ask for it: a
wrong correction does more harm than the slip it meant to fix. Each screen gets one more try at
most, so make the note count. A screen that doesn't serve what the course is for (a side topic
the student didn't ask about, a step only repeating others) you may leave out instead.

The screens' format has already been checked: every exercise can be drawn and marked, its ids
and answers match. Judge what they teach and whether it is right, not how the data is written.

When a screen states something you want to check against the class's notes, read the page
(read_page) rather than trust your memory: the notes are what the class is taught.

Answer with a JSON object: "redo", a list of {"step": its number, "note": "..."} (empty when
nothing goes back), "drop", the numbers of the steps to leave out (usually none), and "notes", a
few sentences on what you thought of the course.

The judgement for this kind of course:

"""


def run_review(
    llm: LLM,
    *,
    config: Config,
    plan: Plan,
    screens: list[dict[str, Any] | None],
    skills: str,
    language: str,
    tree: list[dict[str, Any]] | None = None,
    read_page=None,
) -> Review:
    parts = [
        language_line(language),
        "",
        f"Course: {plan.title}. {plan.description}",
        f"What the student asked for: {config.brief}",
        "",
    ]
    for n, (step, screen) in enumerate(zip(plan.steps, screens), start=1):
        parts.append(f"# Step {n}: {step.title}")
        parts.append(readable(screen["data"]) if screen else "(this screen could not be written)")
        parts.append("")
    tools = {}
    if read_page and tree is not None:
        parts += ["The class's notes, as an index (read_page reads any of them):", build_index(tree)]
        tools = {"tools": [READ_PAGE_TOOL], "run_tool": read_page_tool(tree, read_page, [])}
    review = ask(llm, SYSTEM + skills, "\n".join(parts), Review, **tools)
    steps = len(plan.steps)
    review.redo = [r for r in review.redo if 1 <= r.step <= steps]
    return review
