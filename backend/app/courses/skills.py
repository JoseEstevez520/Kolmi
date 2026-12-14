"""The skills: short Markdown files with the judgement for each kind of course.

`base.md` goes to every course; then the one for its session and the one for its focus. A new
kind of course is one more file here and its name in the tuple below.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).parent / "skills"

SESSIONS = ("exam", "review", "from_scratch")
FOCUSES = ("theory", "balanced", "practice")


@lru_cache
def _read(name: str) -> str:
    return (HERE / f"{name}.md").read_text(encoding="utf-8").strip()


def skills_for(session: str | None, focus: str | None) -> str:
    """The skills a course's agents read, for its session and focus."""
    names = ["base"]
    names += [session] if session in SESSIONS else []
    names += [focus] if focus in FOCUSES else []
    return "\n\n".join(_read(name) for name in names)
