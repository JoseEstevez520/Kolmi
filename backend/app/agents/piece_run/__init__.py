"""Run a piece before it is kept, to catch what only shows when it runs.

A piece is checked by reading it first (`web._piece_problem`), but some mistakes only show in the
browser: a property read off `undefined`, a value used before it exists, a handler that throws.
The student then sees the frame's error instead of the drawing. Here the piece runs the way the
sandbox frame runs it, in V8 (mini-racer) with Vue's own runtime and template compiler and no
browser: mounted on a renderer that keeps its nodes in memory, sent each step a scene goes
through, and touched (every click, input and change handler once). What throws comes back as
the piece's problem, so its writer can fix it.

A headless browser would be closer still, but it doesn't fit the small server Kolmi runs on.
When mini-racer isn't installed the check is skipped: the piece is kept as it was read.
"""

from __future__ import annotations

import json
import re
import threading
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).parent
TIMEOUT_MS = 2000
MAX_STEPS = 12
_engine_lock = threading.Lock()

_IMPORT = re.compile(r"""^\s*import\s*\{([^}]*)\}\s*from\s*['"]([^'"]+)['"]\s*;?""", re.M)
_EXPORT = re.compile(r"\bexport\s+default\b")


@lru_cache
def _sources() -> tuple[str, str]:
    return (HERE / "vue.global.prod.js").read_text(encoding="utf-8"), (HERE / "harness.js").read_text(encoding="utf-8")


def _program(piece: str) -> tuple[str, str] | None:
    """The piece's template and its script as an expression that evaluates to its definition."""
    open_tpl = re.search(r"<template(\s[^>]*)?>", piece, re.I)
    close_tpl = piece.lower().rfind("</template>")
    script = re.search(r"<script(\s[^>]*)?>(.*)</script>", piece[close_tpl:] if close_tpl >= 0 else piece, re.S | re.I)
    if not open_tpl or close_tpl < open_tpl.end() or not script:
        return None
    template = piece[open_tpl.end() : close_tpl]

    def imports(match: re.Match[str]) -> str:
        names = []
        for part in match.group(1).split(","):
            part = part.strip()
            if not part:
                continue
            name, _, alias = part.partition(" as ")
            names.append(f"{name.strip()}: {alias.strip()}" if alias else name.strip())
        source = "Vue" if match.group(2) == "vue" else "__lib"
        return f"var {{ {', '.join(names)} }} = {source};"

    body = _EXPORT.sub("var __definition =", _IMPORT.sub(imports, script.group(2)), count=1)
    return template, f"(function () {{\n{body}\n;return __definition\n}})()"


def run_problems(piece: str, steps: int = 1) -> list[str]:
    """What throws when the piece is mounted, sent each of its `steps` and touched; empty when
    nothing does, or when it can't be run here."""
    # MiniRacer's V8 isolates can crash when used concurrently in one process.
    with _engine_lock:
        return _run_problems(piece, steps)


def _run_problems(piece: str, steps: int) -> list[str]:
    try:
        from py_mini_racer import MiniRacer
    except ImportError:
        return []
    program = _program(piece)
    if program is None:
        return []
    template, definition = program
    vue, harness = _sources()
    ctx = MiniRacer()
    try:
        ctx.eval(vue, timeout=TIMEOUT_MS)
        ctx.eval(harness, timeout=TIMEOUT_MS)
        try:
            ctx.eval(f"var __def = {definition};", timeout=TIMEOUT_MS)
        except Exception as exc:  # a script that doesn't even parse or run its top level
            return [f"its <script> fails as it loads: {_message(exc)}"]
        ctx.eval(f"__mount(__def, {json.dumps(template)})", timeout=TIMEOUT_MS)
        for step in range(1, min(max(steps, 1), MAX_STEPS)):
            ctx.eval(f"__send({step}); __flush(3)", timeout=TIMEOUT_MS)
        ctx.eval("__touch()", timeout=TIMEOUT_MS)
        return list(json.loads(ctx.eval("JSON.stringify(__errors)", timeout=TIMEOUT_MS)))[:5]
    except Exception as exc:  # a loop that never ends, or the engine itself giving up
        return [f"it does not finish running: {_message(exc)}"]
    finally:
        ctx.close()


def _message(exc: Exception) -> str:
    return str(exc).strip().splitlines()[0][:300] if str(exc).strip() else type(exc).__name__
