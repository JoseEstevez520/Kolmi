"""A class's starting structure, proposed from one line about it.

The admin of an empty instance says what the class is; the model answers with the sections, the
pages and, if hours were given, the timetable slots. It only drafts: the draft is stored as a
chat proposal, and nothing is created until the admin confirms (see actions/first_steps.py).
"""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from ..class_settings import FALLBACK_LANGUAGE, language_name
from .client import LLM

_SYSTEM = """\
You set up the notes of a class in Kolmi, a shared notebook. The admin says in a line or two what \
the class is: the subject, its units, maybe the hours. Answer with the starting tree and, only \
if they gave hours, the weekly timetable, as one JSON object:

{"sections": [{"title": "...", "description": "...", "pages": [{"title": "...", "description": "..."}]}],
 "slots": [{"section": "...", "day": 1, "start_time": "08:10", "end_time": "09:50"}]}

Rules:
- A section is a unit, module or block; a page is one topic inside it. Follow the units the admin \
named, in their order. If they named none, propose the units a course like it has.
- Titles are short, as a sidebar shows them. A description is one line on what it covers; the AI \
reads it to decide where students' notes go.
- Pages start empty: the notes fill them in. Propose the topics, never their content.
- At most 8 sections and 8 pages each. Fewer is better than padding.
- slots: only when the admin gave days and hours. "section" is the exact title of a section or \
page you propose. day is an ISO weekday, 1 Monday to 7 Sunday. Times are HH:MM. One slot per \
session; leave "slots" empty otherwise.
- Do not repeat what the class already has (listed below, if anything).
- Write every title and description in {language}.
"""


def _context(existing: list[str], schedule: dict[str, Any]) -> str:
    lines = []
    if existing:
        lines.append("The class already has these top-level sections: " + ", ".join(existing) + ".")
    days = ", ".join(str(d) for d in schedule.get("schedule_days", []))
    lines.append(
        f"The timetable runs on weekdays {days}, from {schedule.get('schedule_start')} to "
        f"{schedule.get('schedule_end')}, in sessions of {schedule.get('schedule_session_minutes')} "
        "minutes."
    )
    return "\n".join(lines)


def propose_structure(
    llm: LLM,
    description: str,
    *,
    params_model: type,
    language: str = FALLBACK_LANGUAGE,
    existing: list[str] | None = None,
    schedule: dict[str, Any] | None = None,
):
    """The model's draft, validated as `params_model` (the build action's params). Raises
    ValueError when the model's answer is not a usable draft."""
    system = _SYSTEM.replace("{language}", language_name(language))
    user = f"{_context(existing or [], schedule or {})}\n\nThe class: {description.strip()}"
    try:
        raw = llm.complete_json(system, user)
        return params_model.model_validate(raw)
    except (ValidationError, ValueError, TypeError) as exc:
        raise ValueError(f"the model's draft was not usable: {exc}") from exc
