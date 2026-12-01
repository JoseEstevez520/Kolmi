"""The long exercises of a Route: a starter project the person's own AI writes on their computer.

Each one is a folder `exercise_files/<route>/<name>/` with `exercise.json` (the statement, how to
set it up and how to know it is done) and the project's files under `files/`. They ship with the
app, so a lesson and its project change together.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).parent / "exercise_files"


def _folders() -> dict[str, Path]:
    return {f.parent.relative_to(ROOT).as_posix(): f.parent for f in sorted(ROOT.glob("*/*/exercise.json"))}


def keys() -> list[str]:
    return list(_folders())


def load(key: str) -> dict[str, Any] | None:
    """One exercise with its files, or None. The key is only looked up, never made into a path."""
    folder = _folders().get(key)
    if folder is None:
        return None
    base = folder / "files"
    files = [
        {"path": f.relative_to(base).as_posix(), "content": f.read_text(encoding="utf-8")}
        for f in sorted(base.rglob("*"))
        if f.is_file()
    ]
    return {"exercise": key, **json.loads((folder / "exercise.json").read_text(encoding="utf-8")), "files": files}
