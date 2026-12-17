"""The video planner: a course page in, a lesson plan in OpenUI Lang out.

The model writes the whole lesson (narration and what is drawn) as one OpenUI Lang program from
the catalogue of the page's subject. The plan is checked by OpenUI's own parser and the
catalogue's limits (app/video/validate.py) before anything is paid for, and the errors, written for
a model, go back to it for another try. Nothing here renders, speaks or stores.
"""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel

from ..video.validate import SUBJECTS, prompt_for, validate_plan

MAX_ATTEMPTS = 3  # the first try and up to two corrections
_FENCE = re.compile(r"^```[a-zA-Z]*\n(.*?)\n```\s*$", re.DOTALL)


class Plan(BaseModel):
    title: str
    subject: str
    source: str
    narrations: list[str]
    seconds: int
    attempts: int
    usage: dict[str, int]
    # what each failed attempt was told, in order: how the model gets it wrong before it gets it right
    corrections: list[list[str]] = []


def _program(text: str) -> str:
    """The model's reply as OpenUI Lang: a code fence around it is dropped."""
    text = text.strip()
    fenced = _FENCE.match(text)
    return (fenced.group(1) if fenced else text).strip()


class PlanFailed(ValueError):
    def __init__(self, errors: list[dict[str, str]], attempts: int) -> None:
        super().__init__("the model's plan did not pass the checks")
        self.errors = errors
        self.attempts = attempts


def plan_video(llm, *, title: str, content: str, instruction: str, subject: str = "general") -> Plan:
    if subject not in SUBJECTS:
        raise ValueError(f"Unknown subject {subject!r}")
    system = prompt_for(subject)
    brief = f"Page title: {title}\nRequest: {instruction or 'Explain this page as a short lesson.'}\nCourse material:\n{content}"
    user, errors, corrections = brief, [], []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        source = _program(llm.complete_text(system, user))
        result = validate_plan(source, subject)
        if result["ok"]:
            usage: dict[str, Any] = getattr(llm, "usage", {}) or {}
            return Plan(
                title=result["title"],
                subject=subject,
                source=source,
                narrations=result["says"],
                seconds=result["seconds"],
                attempts=attempt,
                usage={"input": usage.get("input", 0), "output": usage.get("output", 0)},
                corrections=corrections,
            )
        errors = result["errors"]
        corrections.append([f"{e['where']}: {e['message']}" for e in errors])
        listing = "\n".join(f"- {e['where']}: {e['message']}" for e in errors[:12])
        user = f"{brief}\n\nYour previous plan:\n{source}\n\nIt has these problems; write the whole plan again with them fixed:\n{listing}"
    raise PlanFailed(errors, MAX_ATTEMPTS)
