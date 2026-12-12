"""Agent 1, Config: reads what the student asked for and fills in the course's settings."""

from __future__ import annotations

import json
from typing import Any

from ..agents.client import LLM
from ..agents.tree import READ_PAGE_TOOL, build_index, read_page_tool
from .ask import ask, language_line
from .schemas import SETTING_KEYS, Config, CourseSettings
from .skills import FOCUSES, SESSIONS

# Used when the model leaves a closed setting empty: the skills need one of each.
DEFAULTS = {"session": "review", "focus": "balanced"}
MAX_SOURCES = 8

SYSTEM = f"""\
You set up a short course a student is about to take in Kolmi, their class's shared notebook.

You get what the student wrote (word for word, it may be empty), the settings they chose (null
means "decide for me"), the index of the class's notes, and the student's own latest notes and
questions. Work out what they want and fill in the rest. You may read any page or section in
the index (read_page) to see what it really covers before you choose.

What they wrote and chose is the course; fill the rest so it fits with it (a topic chosen
inside the subject they chose, say). Their notes and questions tell you where they are, and
count only where they touch this course: if they ask about one subject, a doubt they had in
another is not what this course is about. A narrow question stays narrow: their other doubts
and an exam coming up tell you how to explain it, not what else to add, unless they ask for
those ("my doubts", "for the exam", "the whole unit"). The brief says what the course covers
and what it leaves out.

Answer with a JSON object:
- "settings": "subject" and "topic" (a section or page title from the index when one fits, else
  your own words; the topic narrows the subject down, it doesn't repeat it), "session" (one of
  {", ".join(SESSIONS)}) and "focus" (one of {", ".join(FOCUSES)}). Keep every setting the
  student chose exactly as it is.
- "sources": the ids of the pages in the index the course should be built from, most useful
  first (at most {MAX_SOURCES}).
- "title": a short title for the course, in the student's language.
- "brief": in a few sentences, what you understood the student wants and needs, with every
  indication they gave (dates, what they find hard, what they want more or less of), and what
  their notes and questions say about where they are. The agents after you read only this.
"""


def _fix(answer: dict[str, Any], chosen: CourseSettings) -> dict[str, Any]:
    """The model's settings under the student's, with any closed one it got wrong left to the
    default."""
    given = answer.get("settings") if isinstance(answer.get("settings"), dict) else {}
    settings: dict[str, Any] = {}
    for key in SETTING_KEYS:
        value = getattr(chosen, key)
        if value is None:
            value = given.get(key)
            if key == "session" and value not in SESSIONS:
                value = DEFAULTS["session"]
            if key == "focus" and value not in FOCUSES:
                value = DEFAULTS["focus"]
        settings[key] = value
    filled = [k for k in SETTING_KEYS if getattr(chosen, k) is None and settings[k] not in (None, "")]
    sources = [s for s in answer.get("sources") or [] if isinstance(s, int)]
    return {**answer, "settings": settings, "filled": filled, "sources": sources}


def run_config(
    llm: LLM,
    *,
    request: str,
    chosen: CourseSettings,
    tree: list[dict[str, Any]],
    notes: list[dict[str, Any]],
    questions: list[str],
    language: str,
    read_page=None,
) -> Config:
    titles = {n["id"]: n.get("title") for n in tree}
    parts = [
        language_line(language),
        "",
        "What the student wrote:",
        request.strip() or "(nothing: only the settings)",
        "",
        "Settings they chose:",
        json.dumps(chosen.model_dump(), ensure_ascii=False),
        "",
        "The class's notes, as an index ([id] kind: title):",
        build_index(tree),
    ]
    if notes:
        parts += ["", "The student's latest notes (newest first):"]
        parts += [f"- {('[on ' + str(titles.get(n.get('node_id'))) + '] ') if n.get('node_id') in titles else ''}{n['content']}" for n in notes]
    if questions:
        parts += ["", "What the student asked the class's chat lately (newest first):"]
        parts += [f"- {q}" for q in questions]
    tools = {"tools": [READ_PAGE_TOOL], "run_tool": read_page_tool(tree, read_page, [])} if read_page else {}
    config = ask(llm, SYSTEM, "\n".join(parts), Config, fix=lambda a: _fix(a, chosen), **tools)
    # The index shows a title with its description after a dash; a model may copy both.
    for key in ("subject", "topic"):
        value = getattr(config.settings, key)
        if key in config.filled and value:
            setattr(config.settings, key, next((t for t in titles.values() if t and value.startswith(f"{t} — ")), value))
    pages = {n["id"] for n in tree if n.get("kind") == "page"}
    config.sources = [s for s in dict.fromkeys(config.sources) if s in pages][:MAX_SOURCES]
    return config
