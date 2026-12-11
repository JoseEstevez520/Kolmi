"""Agent 4, Reviewer: reads the whole course as the student would and sends back what doesn't work."""

from __future__ import annotations

from typing import Any

from ..agents.client import LLM
from .ask import ask, language_line
from .content import readable
from .schemas import Config, Plan, Review

SYSTEM = """\
You review a short course a student is about to take in Kolmi, their class's shared notebook,
before they see it. Read it as they would, screen after screen, and judge it with your own
criterion: does it give them what they asked for, does each screen teach, would they get stuck
or bored anywhere?

You may send screens back to their writer, each with a short note on what to change. Send back
only what is worth another try; a course that works goes out as it is. Each screen gets one more
try at most, so make the note count.

Answer with a JSON object: "redo", a list of {"step": its number, "note": "..."} (empty when
nothing goes back), and "notes", a few sentences on what you thought of the course.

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
    review = ask(llm, SYSTEM + skills, "\n".join(parts), Review)
    steps = len(plan.steps)
    review.redo = [r for r in review.redo if 1 <= r.step <= steps]
    return review
