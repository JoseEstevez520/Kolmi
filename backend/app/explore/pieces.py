"""Explore's interactive pieces: the view writer commissions one with a brief, and another model
builds it while the rest of the view is still being written."""

from __future__ import annotations

import logging
import threading
from typing import Any, Callable

from ..agents import openui, web

log = logging.getLogger(__name__)

# More than this in one view is noise, and each is a model call.
MAX_PER_VIEW = 2
_Key = tuple[str, str, str]


class Builder:
    """The pieces one view asked for, each built once on its own thread.

    `models` are tried in order (the stronger one first); `notes` is read when a build starts, so
    it carries whatever sources have arrived by then.
    """

    def __init__(self, models: list[Callable[[], Any]], notes: Callable[[], str], language: str):
        self._models = models
        self._notes = notes
        self._language = language
        self._jobs: dict[_Key, threading.Thread] = {}
        self._results: dict[_Key, tuple[str, str]] = {}

    @property
    def asked(self) -> bool:
        return bool(self._jobs)

    def pending(self) -> bool:
        return any(key not in self._results for key in self._jobs)

    def watch(self, text: str) -> None:
        """Start building whatever this finished statement commissions."""
        try:
            statements = openui.statements(text)
        except Exception:
            return
        for _name, expr in statements:
            for key in _commissions(expr):
                if key in self._jobs or len(self._jobs) >= MAX_PER_VIEW:
                    continue
                job = threading.Thread(target=self._build, args=(key,), daemon=True, name="explore-piece")
                self._jobs[key] = job
                job.start()

    def apply(self, source: str) -> str:
        """`source` with the built pieces written in. One still being built, or that couldn't be
        built, stays as its brief, which the screen doesn't draw."""
        if not self._jobs:
            return source

        def draw(kind: str, brief: str, label: str) -> tuple[str, str] | None:
            made = self._results.get((kind, label, brief))
            return made if made and made[0] else None

        drawn, report = web.draw_visuals(None, source, language=self._language, draw=draw)
        return drawn if report else source

    def _build(self, key: _Key) -> None:
        kind, label, brief = key
        result = ("", "no model to build it")
        for get_llm in self._models:
            try:
                llm = get_llm()
                if llm is None:
                    continue
                drawing, problem = web._draw(
                    llm, web._VISUALS[kind][2], brief, label, self._notes(), self._language
                )
            except Exception as exc:  # a piece never breaks its view
                drawing, problem = "", str(exc)
            result = (drawing, problem)
            if drawing:
                break
            log.warning("Explore %s %r was not drawn: %s", kind, label, problem)
        self._results[key] = result


def _commissions(value: Any) -> list[_Key]:
    """Every Diagram or Artifact in `value` that has a brief and no drawing yet."""
    if isinstance(value, list):
        return [key for item in value for key in _commissions(item)]
    if not isinstance(value, openui.Node):
        return []
    if value.name not in web._VISUALS:
        return [key for arg in value.args for key in _commissions(arg)]
    brief_at, drawn_at, _kind = web._VISUALS[value.name]
    args = list(value.args) + [None] * (drawn_at + 1 - len(value.args))
    brief, label = str(args[brief_at] or ""), str(args[0] or "")
    if args[drawn_at] or not brief.strip() or brief.lstrip().startswith("<"):
        return []
    return [(value.name, label, brief)]
