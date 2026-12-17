"""Validate a lesson plan with OpenUI's own parser, without Node.

`validator.js` is the video/ package's validator bundled into one script (`npm run
build:validator:kolmi` in video/): the real @openuidev/lang-core parser, the lesson catalogue and
its limits. It runs here in MiniRacer, as the piece runner does, so the API needs no Node and the
check is the same one the renderer's catalogue defines.
"""

from __future__ import annotations

import json
import threading
from functools import lru_cache
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
PROMPTS = HERE.parent / "agents" / "openui"
SUBJECTS = ("general", "educational", "programming", "maths")
TIMEOUT_MS = 5000

# MiniRacer's V8 isolates can crash when used concurrently in one process.
_lock = threading.Lock()


@lru_cache
def _source() -> str:
    return (HERE / "validator.js").read_text(encoding="utf-8")


def prompt_for(subject: str) -> str:
    """The system prompt generated from the catalogue of `subject` (`npm run prompt:kolmi`)."""
    if subject not in SUBJECTS:
        raise ValueError(f"Unknown subject {subject!r}; use one of {', '.join(SUBJECTS)}")
    return (PROMPTS / f"video-{subject}.txt").read_text(encoding="utf-8").strip()


def validate_plan(source: str, subject: str = "general") -> dict[str, Any]:
    """`{ok, errors: [{where, message}], scenes, seconds, title, narrations}`; the messages are
    written for the model that wrote the plan."""
    if subject not in SUBJECTS:
        raise ValueError(f"Unknown subject {subject!r}")
    from py_mini_racer import MiniRacer

    with _lock:
        ctx = MiniRacer()
        try:
            ctx.eval(_source(), timeout=TIMEOUT_MS)
            return json.loads(
                ctx.eval(f"videoKit.validate({json.dumps(source)}, {json.dumps(subject)})", timeout=TIMEOUT_MS)
            )
        except Exception as exc:  # a check that never ends, or the engine giving up: the plan is the thing to fix
            return {"ok": False, "errors": [{"where": "plan", "message": f"The check did not finish ({type(exc).__name__}): a check expression runs for too long or fails to run"}],
                    "beats": 0, "seconds": 0, "title": "", "says": [], "subtitles": False}
        finally:
            ctx.close()
