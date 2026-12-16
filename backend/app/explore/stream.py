"""Explore's server-sent events: the streaming path the Explore screen uses."""

from __future__ import annotations

import json
import logging
import queue
import threading
from typing import Any, Iterator

from . import agent as explore_agent
from . import ml
from . import prefetch
from .agent import (
    build_target,
    prepare_start,
    prepare_step,
    provisional_target,
    run_plan,
    save_full_view,
    save_statement_view,
    source_key,
    STREAM_RESET,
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
    saved = False
    old_trail = list(run.session.get("trail") or [])
    seen_sources: set[str] = set()
    try:
        preview = provisional_target(run)
        revisit = ml.find_revisit(run, preview)
        if revisit is not None:
            existing = ml.record_revisit(run, revisit)
            saved = True
            yield line({"type": "session", "session": session_to_web(run.session)})
            yield line({"type": "plan", "view": ml.revisit_plan_view(existing)})
            yield line({"type": "done", "view": view_to_web(existing)})
            return
        # Record the new view in the trail before the first event, so the session event for a
        # start already carries its trail; it is reverted below if the view cannot be built.
        if not preview.in_place and preview.view_id not in old_trail:
            updated = run.store.append_trail(run.session["id"], preview.view_id)
            appended = True
            if updated:
                run.session = updated
            else:
                run.session = {**run.session, "trail": [*old_trail, preview.view_id]}
        if run.gesture == "start":
            yield line({"type": "session", "session": session_to_web(run.session)})
        yield line({"type": "plan", "view": preview.plan_view(provisional=True)})

        # A prefetched plan (finished or still in flight) is reused instead of calling the
        # orchestrator again; its statuses and sources are replayed quickly.
        prefetched = prefetch.take(run)
        if run.cancel.is_set():
            return
        if prefetched is not None:
            plan, transcript = prefetched
            for item in transcript:
                if item.get("type") == "source":
                    key = source_key(item.get("source") or {})
                    if key in seen_sources:
                        continue
                    seen_sources.add(key)
                yield line(item)
            run.plan = plan
        else:
            # Plan in a worker thread so the live status/source events reach the screen as they happen.
            work_queue: queue.Queue = run.events if run.events is not None else queue.Queue()
            run.events = work_queue
            if run.monid is not None:
                run.monid.events = work_queue
            done = object()
            outcome: dict[str, Any] = {}

            def plan_in_worker() -> None:
                try:
                    outcome["plan"] = run_plan(run)
                except Exception as exc:
                    outcome["error"] = exc
                finally:
                    work_queue.put(done)

            threading.Thread(target=plan_in_worker, daemon=True, name="explore-plan").start()
            while True:
                if run.cancel.is_set():
                    return
                try:
                    item = work_queue.get(timeout=0.1)
                except queue.Empty:
                    continue
                if item is done:
                    break
                if isinstance(item, dict) and "type" in item:
                    if item.get("type") == "source":
                        seen_sources.add(source_key(item.get("source") or {}))
                    yield line(item)
            if "error" in outcome:
                raise outcome["error"]
            plan = outcome["plan"]
        target = build_target(run, plan)
        # The orchestrator may have chosen the current view for an in-place "asked"; keep the
        # trail true to the target that will actually be saved.
        if appended and (target.in_place or target.view_id != preview.view_id):
            _revert_trail(run.store, run.session["id"], old_trail)
            run.session = {**run.session, "trail": old_trail}
            appended = False
            if not target.in_place and target.view_id not in old_trail:
                updated = run.store.append_trail(run.session["id"], target.view_id)
                appended = True
                if updated:
                    run.session = updated
                else:
                    run.session = {**run.session, "trail": [*old_trail, target.view_id]}
        yield line({"type": "plan", "view": target.plan_view(provisional=False)})
        if run.gesture == "start":
            yield line({"type": "session", "session": session_to_web(run.session)})
        if not target.one_statement:
            for source in target.sources:
                key = source_key(source)
                if key in seen_sources:
                    continue
                seen_sources.add(key)
                yield line({"type": "source", "source": source})
        ui = explore_agent.get_explore_web_llm()
        if target.one_statement:
            assert target.existing_view is not None
            statement_sources = list(
                target.existing_view.get("sources") or target.sources or []
            )
            stream = stream_statement(ui, run, plan, target.one_statement, statement_sources)
            while True:
                try:
                    token = next(stream)
                except StopIteration as stop:
                    source = stop.value
                    break
                if token == STREAM_RESET:
                    yield line({"type": "reset"})
                else:
                    yield line({"type": "token", "text": token})
            view = save_statement_view(run, target, source)
        else:
            stream = stream_full_source(ui, run, plan, add_to_current=target.in_place)
            while True:
                try:
                    token = next(stream)
                except StopIteration as stop:
                    source = stop.value
                    break
                if token == STREAM_RESET:
                    yield line({"type": "reset"})
                else:
                    yield line({"type": "token", "text": token})
            view, _ = save_full_view(run, target, source)
        saved = True
        appended = False
        yield line({"type": "meta", **target.meta()})
        yield line({"type": "done", "view": view_to_web(view)})
        if run.cancel.is_set():
            return
        try:
            drawn = explore_agent.draw_view_visuals(run, view)
        except Exception as exc:  # a drawing pass never turns a saved view into an error
            log.warning("Explore visual pass failed: %s", exc)
            drawn = None
        if drawn is not None:
            yield line({"type": "visual", "view": view_to_web(drawn)})
    except Exception as exc:
        log.warning("explore stream failed: %s", exc)
        yield line({"type": "error", "message": "Explore couldn't build this view. Try again."})
    finally:
        run.cancel.set()
        if appended and not saved:
            _revert_trail(run.store, run.session["id"], old_trail)
            run.session = {**run.session, "trail": old_trail}
        if run.gesture == "start" and not saved:
            try:
                if not run.store.views_for(run.session["id"]):
                    run.store.delete_session(run.session["id"])
            except Exception as exc:  # best effort cleanup
                log.warning("couldn't remove an empty Explore session: %s", exc)


def _prepare(ctx: Any, params: Any):
    store = ExploreStore(ctx.client, ctx.user_id)
    if params.gesture == "start":
        return prepare_start(ctx, store, topic=params.topic or "", prefs=getattr(params, "prefs", None))
    return prepare_step(ctx, store, params)


def stream_explore(ctx: Any, params: Any):
    """Prepare synchronously (so bad sessions fail as HTTP errors) and return the SSE stream."""
    from ..actions.chat import with_heartbeat

    run = _prepare(ctx, params)
    return with_heartbeat(events(run), on_close=run.cancel.set)
