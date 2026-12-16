"""Explore's server-sent events: the streaming path the Explore screen uses."""

from __future__ import annotations

import json
import logging
from typing import Any, Iterator

from . import agent as explore_agent
from .agent import (
    apply_statement,
    build_target,
    finalize_source,
    prepare_start,
    prepare_step,
    run_plan,
    save_full_view,
    save_statement_view,
    stream_full_source,
    stream_statement,
)
from .store import ExploreStore, session_to_web, view_to_web

log = logging.getLogger(__name__)


def line(data: dict[str, Any]) -> str:
    """One SSE event: a single JSON object on the data line (the event type is inside it)."""
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


def _revert_trail(store: ExploreStore, session_id: str, trail: list[str]) -> None:
    try:
        store.update_session(session_id, {"trail": trail})
    except Exception as exc:  # best effort cleanup
        log.warning("couldn't restore the Explore trail after an error: %s", exc)


def events(run) -> Iterator[str]:
    target = None
    appended = False
    old_trail = list(run.session.get("trail") or [])
    try:
        plan = run_plan(run)
        target = build_target(run, plan)
        # Record the new view in the trail before the first event, so the session event for a
        # start already carries its trail; it is reverted below if the view cannot be built.
        if not target.in_place and target.view_id not in old_trail:
            updated = run.store.append_trail(run.session["id"], target.view_id)
            appended = True
            if updated:
                run.session = updated
            else:
                run.session = {**run.session, "trail": [*old_trail, target.view_id]}
        if run.gesture == "start":
            yield line({"type": "session", "session": session_to_web(run.session)})
        yield line({"type": "plan", "view": target.plan_view()})
        for text in run.statuses:
            yield line({"type": "status", "text": text})
        if not target.one_statement:
            for source in target.sources:
                yield line({"type": "source", "source": source})
        ui = explore_agent.get_explore_web_llm()
        if target.one_statement:
            raw = ""
            for token in stream_statement(ui, run, plan, target.one_statement):
                raw += token
                yield line({"type": "token", "text": token})
            assert target.existing_view is not None
            source = apply_statement(
                target.existing_view.get("source") or "", target.one_statement, raw
            )
            view = save_statement_view(run, target, source)
        else:
            raw = ""
            for token in stream_full_source(ui, run, plan, add_to_current=target.in_place):
                raw += token
                yield line({"type": "token", "text": token})
            source = finalize_source(raw)
            view, _ = save_full_view(run, target, source)
        appended = False
        yield line({"type": "meta", **target.meta()})
        yield line({"type": "done", "view": view_to_web(view)})
    except Exception as exc:
        log.warning("explore stream failed: %s", exc)
        if appended and target is not None:
            _revert_trail(run.store, run.session["id"], old_trail)
        yield line({"type": "error", "message": "Explore couldn't build this view. Try again."})


def _prepare(ctx: Any, params: Any):
    store = ExploreStore(ctx.client, ctx.user_id)
    if params.gesture == "start":
        return prepare_start(ctx, store, topic=params.topic or "", prefs=getattr(params, "prefs", None))
    return prepare_step(ctx, store, params)


def stream_explore(ctx: Any, params: Any):
    """Prepare synchronously (so bad sessions fail as HTTP errors) and return the SSE stream."""
    from ..actions.chat import with_heartbeat

    run = _prepare(ctx, params)
    return with_heartbeat(events(run))
