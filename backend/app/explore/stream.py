"""Explore's server-sent events: the streaming path the Explore screen uses."""

from __future__ import annotations

import json
import logging
import queue
import threading
import time
from typing import Any, Iterator

from . import agent as explore_agent
from . import generated as explore_generated
from . import images as explore_images
from . import ml
from . import pieces as explore_pieces
from . import prefetch
from .agent import (
    _anchor_ghosts,
    _record_regions,
    build_target,
    merge_plan,
    prepare_start,
    prepare_step,
    provisional_target,
    run_plan,
    run_quick_plan,
    save_full_view,
    save_statement_view,
    source_key,
    STREAM_RESET,
    stream_full_source,
    stream_statement,
)
from ..config import get_settings
from .store import ExploreStore, session_to_web, view_to_web

log = logging.getLogger(__name__)

# After the saved view is done, wait at most this long for the tool-backed research pass so its
# sources and related topics can land as an `update`; the view itself is already usable.
RESEARCH_AFTER_DONE_TIMEOUT = 60.0
# How long the connection stays open for a commissioned piece after the view is saved.
PIECE_AFTER_DONE_TIMEOUT = 120.0
# A generated piece may spend a picture (about 20 s) and a voice before its answer is written.
GENERATED_AFTER_DONE_TIMEOUT = 100.0


def line(data: dict[str, Any]) -> str:
    """One SSE event: a single JSON object on the data line (the event type is inside it)."""
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


def _revert_trail(store: ExploreStore, session_id: str, trail: list[str]) -> None:
    try:
        store.update_session(session_id, {"trail": trail})
    except Exception as exc:  # best effort cleanup
        log.warning("couldn't restore the Explore trail after an error: %s", exc)


def _merge_sources_into(target, sources: list[dict[str, Any]]) -> None:
    if target.one_statement:
        return
    if not sources:
        return
    existing = {source_key(source) for source in target.sources}
    for source in sources:
        key = source_key(source)
        if key in existing:
            continue
        existing.add(key)
        target.sources.append(source)


def _apply_plan_to_target(target, plan) -> None:
    """Merge the research pass into a target that is already drawing (keep its header)."""
    if target.one_statement:
        return
    if plan.summary:
        target.summary = plan.summary
    if plan.related:
        target.related = list(plan.related)
    if plan.ghosts:
        target.ghosts = _anchor_ghosts(list(plan.ghosts), target.view_id)
    if plan.ask is not None:
        target.ask = plan.ask
    _merge_sources_into(target, list(plan.sources or []))


def _update_saved_view(run, target, view: dict[str, Any], plan, received: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Persist late research results onto an already saved view."""
    if target.one_statement:
        return None
    patch: dict[str, Any] = {}
    if plan.summary:
        patch["summary"] = plan.summary
    if plan.related:
        patch["related"] = list(plan.related)
    if plan.ghosts:
        patch["ghosts"] = _anchor_ghosts(list(plan.ghosts), target.view_id)
    sources: list[dict[str, Any]] = []
    seen: set[str] = set()
    for source in [*(view.get("sources") or []), *(plan.sources or []), *received]:
        key = source_key(source)
        if key in seen:
            continue
        seen.add(key)
        sources.append(source)
    if sources:
        patch["sources"] = explore_agent.stamp_receipts(sources, run.monid)
    if not patch:
        return None
    try:
        row = run.store.update_view(str(view["id"]), patch)
    except Exception as exc:
        log.warning("couldn't save late Explore research results: %s", exc)
        return None
    if row is None:
        return None
    if patch.get("summary"):
        row = ml.enrich_view(run.store, row)
    return row


def _wants_open_image(run, plan) -> bool:
    if not get_settings().explore_open_images:
        return False
    if any(source.get("image") for source in (plan.sources or [])):
        return False
    if run.gesture in ("what_if", "rewrite"):
        return False
    if run.gesture == "asked" and run.piece:
        return False
    if (run.prefs or {}).get("visual") is False:
        return False
    return bool(plan.title or run.topic or run.session.get("topic"))


def _open_image_queries(run, plan) -> list[str]:
    title = str(plan.title or "").strip()
    topic = str(run.session.get("topic") or run.topic or "").strip()
    # A later view asks for its own subject only: the topic alone brings the same generic photo
    # to every view, and no image is better than that.
    queries = [topic, title] if run.gesture == "start" else [f"{topic} {title}" if title else topic]
    out: list[str] = []
    for query in queries:
        clean = " ".join(query.split())
        if clean and clean.lower() not in (item.lower() for item in out):
            out.append(clean)
    return out


def _add_source_to_saved_view(run, target, view: dict[str, Any], source: dict[str, Any]) -> dict[str, Any] | None:
    if target.one_statement or not source:
        return None
    sources = list(view.get("sources") or [])
    existing = {source_key(item) for item in sources}
    key = source_key(source)
    if key in existing:
        return None
    sources.append(source)
    try:
        row = run.store.update_view(str(view["id"]), {"sources": sources})
    except Exception as exc:
        log.warning("couldn't save the Explore image source: %s", exc)
        return None
    return row


def _provisional_plan(run, preview) -> Any:
    """A plan-shaped brief for the writer when the real plan has not arrived yet."""
    import json

    topic = str((run.session or {}).get("topic") or run.topic or preview.title or "").strip()
    prefs = json.dumps(run.prefs or {}, ensure_ascii=False)
    brief = (
        "No separate plan has arrived yet. Plan and write this Explore view directly from the "
        f"topic, preferences and trail. Topic: {topic}. Preferences: {prefs}. "
        "Open with something readable, pick the shape that fits the topic; keep it short and concrete."
    )
    return explore_agent.Plan(
        title=preview.title or topic,
        icon=preview.icon or "lightbulb",
        region=preview.region or "",
        summary="",
        brief=brief,
        sources=[],
        related=[],
        ghosts=[],
        regions=[],
    )


def _apply_full_plan_to_target(target, plan) -> None:
    """Merge a plan that arrived after the writer started into the target metadata."""
    if target.one_statement:
        return
    if plan.title:
        target.title = plan.title
    if plan.icon:
        target.icon = plan.icon
    if plan.region:
        target.region = plan.region
    if plan.summary:
        target.summary = plan.summary
    if plan.related:
        target.related = list(plan.related)
    if plan.ghosts:
        target.ghosts = _anchor_ghosts(list(plan.ghosts), target.view_id)
    if plan.ask is not None:
        target.ask = plan.ask
    _merge_sources_into(target, list(plan.sources or []))


def _start_ui_stream(stream, out: queue.Queue) -> threading.Thread:
    def run_ui() -> None:
        try:
            while True:
                try:
                    token = next(stream)
                except StopIteration as stop:
                    out.put(("done", stop.value))
                    return
                except BaseException as exc:
                    out.put(("error", exc))
                    return
                if token == STREAM_RESET:
                    out.put(("reset", None))
                else:
                    out.put(("token", token))
        except BaseException as exc:  # pragma: no cover - defensive
            out.put(("error", exc))

    thread = threading.Thread(target=run_ui, daemon=True, name="explore-ui")
    thread.start()
    return thread


def events(run) -> Iterator[str]:
    target = None
    appended = False
    saved = False
    old_trail = list(run.session.get("trail") or [])
    seen_sources: set[str] = set()
    received_sources: list[dict[str, Any]] = []
    prediction_saved = threading.Event()
    prediction_started = False
    live_source = ""
    token_count = 0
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
        log.info(
            "explore step session_id=%s gesture=%s inherited_sources=%d",
            run.session.get("id"),
            run.gesture,
            len(explore_agent.inherited_sources(run)),
        )

        # A prefetched plan (finished or still in flight) is reused instead of calling the
        # orchestrator again; its statuses and sources are replayed quickly.
        prefetched = prefetch.take(run)
        if run.cancel.is_set():
            return
        work_queue: queue.Queue = run.events if run.events is not None else queue.Queue()
        run.events = work_queue
        if run.monid is not None:
            run.monid.events = work_queue
        research_pending = False
        research_finished = False
        research_out: dict[str, Any] = {}
        RESEARCH_DONE = object()
        image_pending = False
        image_finished = False
        image_out: dict[str, Any] = {}
        IMAGE_DONE = object()
        plan_pending = False
        no_wait_plan = False
        quick_finished = False
        quick_out: dict[str, Any] = {}
        plan_outcome: dict[str, Any] = {}
        PLAN_DONE = object()
        QUICK_DONE = object()
        RESEARCH_DONE = object()

        def note_source(source: dict[str, Any]) -> dict[str, Any] | None:
            key = source_key(source)
            if not source or key in seen_sources:
                return None
            seen_sources.add(key)
            received_sources.append(source)
            return source

        if prefetched is not None:
            plan, transcript = prefetched
            for item in transcript:
                if item.get("type") == "source":
                    note_source(item.get("source") or {})
                yield line(item)
            run.plan = plan
        else:
            tools = run.monid.schemas() if run.monid is not None else []
            no_wait = bool(getattr(get_settings(), "explore_writer_no_wait", False))
            if no_wait:
                early_plan = _provisional_plan(run, preview)
                early_target = build_target(run, early_plan)
                if early_target.one_statement is None and not early_target.in_place:
                    no_wait_plan = True
                    plan = early_plan
                    target = early_target
                    run.plan = plan
                    if tools and run.monid is not None:
                        def research_in_worker() -> None:
                            try:
                                research_out["plan"] = run_plan(run, update_regions=False)
                            except BaseException as exc:
                                research_out["error"] = exc
                            finally:
                                work_queue.put(RESEARCH_DONE)

                        def quick_in_worker() -> None:
                            try:
                                quick_out["plan"] = run_quick_plan(run)
                            except BaseException as exc:
                                quick_out["error"] = exc
                            finally:
                                work_queue.put(QUICK_DONE)

                        threading.Thread(
                            target=research_in_worker, daemon=True, name="explore-research"
                        ).start()
                        threading.Thread(
                            target=quick_in_worker, daemon=True, name="explore-quick-plan"
                        ).start()
                        research_pending = True
                        plan_pending = True
                    else:
                        def plan_in_worker() -> None:
                            try:
                                plan_outcome["plan"] = run_plan(run)
                            except BaseException as exc:
                                plan_outcome["error"] = exc
                            finally:
                                work_queue.put(PLAN_DONE)

                        threading.Thread(
                            target=plan_in_worker, daemon=True, name="explore-plan"
                        ).start()
                        plan_pending = True
            if not no_wait_plan:
                if tools and run.monid is not None:
                    # Two plans at once. The quick, tool-free one gives the first view its header and
                    # brief at once; the tool-backed research runs in parallel and adds real sources,
                    # related topics and ghosts as they arrive.

                    def research_in_worker() -> None:
                        try:
                            research_out["plan"] = run_plan(run, update_regions=False)
                        except BaseException as exc:
                            research_out["error"] = exc
                        finally:
                            work_queue.put(RESEARCH_DONE)

                    def quick_in_worker() -> None:
                        try:
                            quick_out["plan"] = run_quick_plan(run)
                        except BaseException as exc:
                            quick_out["error"] = exc
                        finally:
                            work_queue.put(QUICK_DONE)

                    threading.Thread(
                        target=research_in_worker, daemon=True, name="explore-research"
                    ).start()
                    threading.Thread(
                        target=quick_in_worker, daemon=True, name="explore-quick-plan"
                    ).start()
                    research_pending = True
                    while True:
                        if run.cancel.is_set():
                            return
                        try:
                            item = work_queue.get(timeout=0.05)
                        except queue.Empty:
                            continue
                        if item is QUICK_DONE:
                            break
                        if item is RESEARCH_DONE:
                            research_finished = True
                            research_pending = False
                            continue
                        if isinstance(item, dict) and "type" in item:
                            if item.get("type") == "source":
                                if note_source(item.get("source") or {}) is None:
                                    continue
                            yield line(item)
                    if quick_out.get("plan") is None:
                        # The fast pass failed: wait for the tool-backed one instead of failing now.
                        while not research_finished:
                            if run.cancel.is_set():
                                return
                            try:
                                item = work_queue.get(timeout=0.05)
                            except queue.Empty:
                                continue
                            if item is RESEARCH_DONE:
                                research_finished = True
                                research_pending = False
                                continue
                            if item is QUICK_DONE:
                                continue
                            if isinstance(item, dict) and "type" in item:
                                if item.get("type") == "source":
                                    if note_source(item.get("source") or {}) is None:
                                        continue
                                yield line(item)
                        if research_out.get("plan") is None:
                            raise research_out.get("error") or quick_out.get("error") or ValueError(
                                "the Explore planner answered nothing"
                            )
                        plan = research_out["plan"]
                        _record_regions(run, plan)
                        run.plan = plan
                    else:
                        plan = quick_out["plan"]
                        if research_finished and research_out.get("plan") is not None:
                            plan = merge_plan(plan, research_out["plan"])
                            run.plan = plan
                        else:
                            run.plan = plan
                else:
                    # Without a Monid key (or over budget) the single plan is already tool-free.
                    def plan_in_worker() -> None:
                        try:
                            plan_outcome["plan"] = run_plan(run)
                        except BaseException as exc:
                            plan_outcome["error"] = exc
                        finally:
                            work_queue.put(PLAN_DONE)

                    threading.Thread(target=plan_in_worker, daemon=True, name="explore-plan").start()
                    while True:
                        if run.cancel.is_set():
                            return
                        try:
                            item = work_queue.get(timeout=0.1)
                        except queue.Empty:
                            continue
                        if item is PLAN_DONE:
                            break
                        if isinstance(item, dict) and "type" in item:
                            if item.get("type") == "source":
                                if note_source(item.get("source") or {}) is None:
                                    continue
                            yield line(item)
                    if "error" in plan_outcome:
                        raise plan_outcome["error"]
                    plan = plan_outcome["plan"]
        if target is None:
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
        if not no_wait_plan:
            yield line({"type": "plan", "view": target.plan_view(provisional=False)})
            if run.gesture == "start":
                yield line({"type": "session", "session": session_to_web(run.session)})
            if not target.one_statement:
                for source in target.sources:
                    if note_source(source) is not None:
                        yield line({"type": "source", "source": source})
        open_image_queries: list[str] = []
        image_deferred = False

        def start_open_image():
            """Look for an openly licensed photo on Wikimedia Commons, alongside the view."""
            nonlocal image_pending
            if not open_image_queries:
                return
            shown = {
                str(source.get("image"))
                for view in run.views
                for source in view.get("sources") or []
                if source.get("image")
            }

            def image_in_worker() -> None:
                try:
                    for query in open_image_queries:
                        found = explore_images.search(query, exclude=shown)
                        if found:
                            image_out["source"] = found
                            break
                except BaseException as exc:
                    image_out["error"] = exc
                finally:
                    work_queue.put(IMAGE_DONE)

            threading.Thread(target=image_in_worker, daemon=True, name="explore-open-image").start()
            image_pending = True
            yield line({"type": "status", "text": "Finding an image · Wikimedia Commons"})

        if _wants_open_image(run, plan):
            open_image_queries = _open_image_queries(run, plan)
            if open_image_queries:
                if research_pending:
                    # Monid is looking for pictures of this very subject: Commons is the fallback
                    # for when it brings none, not a rival that gets there first.
                    image_deferred = True
                else:
                    yield from start_open_image()
        ui = explore_agent.get_explore_web_llm()
        if target.one_statement:
            assert target.existing_view is not None
            statement_sources = list(
                target.existing_view.get("sources") or target.sources or []
            )
            stream = stream_statement(ui, run, plan, target.one_statement, statement_sources)
        else:
            stream = stream_full_source(ui, run, plan, add_to_current=target.in_place)
        builder = explore_pieces.Builder(
            [explore_agent.get_explore_llm, explore_agent.get_explore_web_llm],
            lambda: explore_agent.piece_notes(run),
            run.language,
        )
        ui_queue: queue.Queue = queue.Queue()
        _start_ui_stream(stream, ui_queue)
        source = None

        def maybe_predict() -> None:
            nonlocal prediction_started
            if prediction_started or not live_source.strip():
                return
            # Wait for the first concept link: a view without one has nothing to card yet.
            if "concept:" not in live_source:
                return
            prediction_started = True
            if target.one_statement and target.existing_view is not None:
                snapshot = {**target.existing_view, "source": live_source}
            else:
                snapshot = {
                    "id": target.view_id,
                    "title": target.title,
                    "summary": target.summary,
                    "source": live_source,
                    "related": list(target.related or []),
                    "ghosts": list(target.ghosts or []),
                }
            try:
                prefetch.start_predictions(run, snapshot, save_event=prediction_saved)
            except Exception as exc:  # prediction never disturbs the stream
                log.info("explore prediction could not start: %s", exc)

        while True:
            if run.cancel.is_set():
                return
            # Tool statuses, sources, research, deferred plans and the open image arrive while
            # the view streams.
            if plan_pending or research_pending or image_pending:
                while True:
                    try:
                        item = work_queue.get_nowait()
                    except queue.Empty:
                        break
                    if item is PLAN_DONE:
                        plan_pending = False
                        if plan_outcome.get("plan") is not None:
                            plan = plan_outcome["plan"]
                            run.plan = plan
                            _apply_full_plan_to_target(target, plan)
                            yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                            if run.gesture == "start":
                                yield line({"type": "session", "session": session_to_web(run.session)})
                            if not target.one_statement:
                                for source in target.sources:
                                    if note_source(source) is not None:
                                        yield line({"type": "source", "source": source})
                        else:
                            log.warning(
                                "explore deferred plan failed; keeping the provisional brief: %s",
                                plan_outcome.get("error"),
                            )
                            yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                            if run.gesture == "start":
                                yield line({"type": "session", "session": session_to_web(run.session)})
                        continue
                    if item is QUICK_DONE:
                        quick_finished = True
                        quick_plan = quick_out.get("plan")
                        if quick_plan is not None:
                            if research_finished and research_out.get("plan") is not None:
                                quick_plan = merge_plan(quick_plan, research_out["plan"])
                            plan = quick_plan
                            run.plan = plan
                            _apply_full_plan_to_target(target, plan)
                            plan_pending = False
                            yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                            if run.gesture == "start":
                                yield line({"type": "session", "session": session_to_web(run.session)})
                            if not target.one_statement:
                                for source in target.sources:
                                    if note_source(source) is not None:
                                        yield line({"type": "source", "source": source})
                        elif research_finished:
                            plan_pending = False
                            if research_out.get("plan") is not None:
                                plan = research_out["plan"]
                                run.plan = plan
                                _apply_full_plan_to_target(target, plan)
                                yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                                if run.gesture == "start":
                                    yield line({"type": "session", "session": session_to_web(run.session)})
                                if not target.one_statement:
                                    for source in target.sources:
                                        if note_source(source) is not None:
                                            yield line({"type": "source", "source": source})
                            else:
                                log.warning(
                                    "explore deferred plans failed; keeping the provisional brief: %s",
                                    research_out.get("error") or quick_out.get("error"),
                                )
                                yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                                if run.gesture == "start":
                                    yield line({"type": "session", "session": session_to_web(run.session)})
                        continue
                    if item is RESEARCH_DONE:
                        research_finished = True
                        research_pending = False
                        research_plan = research_out.get("plan")
                        if research_plan is not None:
                            if plan_pending:
                                if quick_finished and quick_out.get("plan") is None:
                                    plan = research_plan
                                    run.plan = plan
                                    _apply_full_plan_to_target(target, plan)
                                    plan_pending = False
                                    yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                                    if run.gesture == "start":
                                        yield line({"type": "session", "session": session_to_web(run.session)})
                                    if not target.one_statement:
                                        for source in target.sources:
                                            if note_source(source) is not None:
                                                yield line({"type": "source", "source": source})
                            else:
                                plan = merge_plan(plan, research_plan)
                                run.plan = plan
                                if target is not None:
                                    _apply_plan_to_target(target, plan)
                                    if not target.one_statement:
                                        for found in plan.sources:
                                            if note_source(found) is not None:
                                                yield line({"type": "source", "source": found})
                        elif research_out.get("error") is not None:
                            log.warning(
                                "explore research pass failed; keeping the fast plan: %s",
                                research_out.get("error"),
                            )
                            if plan_pending and quick_finished and quick_out.get("plan") is None:
                                plan_pending = False
                                yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                                if run.gesture == "start":
                                    yield line({"type": "session", "session": session_to_web(run.session)})
                        continue
                    if item is IMAGE_DONE:
                        image_finished = True
                        image_pending = False
                        found = image_out.get("source")
                        if found and target is not None and not target.one_statement:
                            if not any(source.get("image") for source in target.sources):
                                _merge_sources_into(target, [found])
                                if not any(source.get("image") for source in (plan.sources or [])):
                                    plan.sources = [*(plan.sources or []), found]
                                if note_source(found) is not None:
                                    yield line({"type": "source", "source": found})
                        elif image_out.get("error") is not None:
                            log.info(
                                "explore open image failed; continuing without it: %s",
                                image_out.get("error"),
                            )
                        continue
                    if isinstance(item, dict) and "type" in item:
                        if item.get("type") == "source":
                            if note_source(item.get("source") or {}) is None:
                                continue
                        yield line(item)
            try:
                kind, value = ui_queue.get(timeout=0.05)
            except queue.Empty:
                continue
            if kind == "token":
                live_source += value or ""
                token_count += 1
                yield line({"type": "token", "text": value})
                builder.watch(value)
                maybe_predict()
            elif kind == "reset":
                yield line({"type": "reset"})
            elif kind == "done":
                source = value
                break
            else:
                raise value

        # With the no-wait writer, the view can finish before the quick plan. Give the plan a
        # bounded moment so the saved view keeps its real title, icon and sources.
        if plan_pending:
            deadline = time.monotonic() + RESEARCH_AFTER_DONE_TIMEOUT
            while plan_pending and time.monotonic() < deadline:
                if run.cancel.is_set():
                    return
                try:
                    item = work_queue.get(timeout=0.05)
                except queue.Empty:
                    continue
                if item is PLAN_DONE:
                    plan_pending = False
                    if plan_outcome.get("plan") is not None:
                        plan = plan_outcome["plan"]
                        run.plan = plan
                        _apply_full_plan_to_target(target, plan)
                        yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                        if run.gesture == "start":
                            yield line({"type": "session", "session": session_to_web(run.session)})
                        for found in target.sources:
                            if note_source(found) is not None:
                                yield line({"type": "source", "source": found})
                    else:
                        log.warning(
                            "explore deferred plan failed; keeping the provisional brief: %s",
                            plan_outcome.get("error"),
                        )
                        yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                        if run.gesture == "start":
                            yield line({"type": "session", "session": session_to_web(run.session)})
                    continue
                if item is QUICK_DONE:
                    quick_finished = True
                    quick_plan = quick_out.get("plan")
                    if quick_plan is not None:
                        if research_finished and research_out.get("plan") is not None:
                            quick_plan = merge_plan(quick_plan, research_out["plan"])
                        plan = quick_plan
                        run.plan = plan
                        _apply_full_plan_to_target(target, plan)
                        plan_pending = False
                        yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                        if run.gesture == "start":
                            yield line({"type": "session", "session": session_to_web(run.session)})
                        for found in target.sources:
                            if note_source(found) is not None:
                                yield line({"type": "source", "source": found})
                    elif research_finished:
                        plan_pending = False
                        if research_out.get("plan") is not None:
                            plan = research_out["plan"]
                            run.plan = plan
                            _apply_full_plan_to_target(target, plan)
                            yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                            if run.gesture == "start":
                                yield line({"type": "session", "session": session_to_web(run.session)})
                            for found in target.sources:
                                if note_source(found) is not None:
                                    yield line({"type": "source", "source": found})
                        else:
                            yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                            if run.gesture == "start":
                                yield line({"type": "session", "session": session_to_web(run.session)})
                    continue
                if item is RESEARCH_DONE:
                    research_finished = True
                    research_pending = False
                    research_plan = research_out.get("plan")
                    if research_plan is not None and quick_finished and quick_out.get("plan") is None:
                        plan = research_plan
                        run.plan = plan
                        _apply_full_plan_to_target(target, plan)
                        plan_pending = False
                        yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                        if run.gesture == "start":
                            yield line({"type": "session", "session": session_to_web(run.session)})
                        for found in target.sources:
                            if note_source(found) is not None:
                                yield line({"type": "source", "source": found})
                    elif research_plan is not None and quick_finished:
                        plan = merge_plan(plan, research_plan)
                        run.plan = plan
                        _apply_plan_to_target(target, plan)
                        for found in plan.sources:
                            if note_source(found) is not None:
                                yield line({"type": "source", "source": found})
                    elif research_out.get("error") is not None and quick_finished:
                        log.warning(
                            "explore research pass failed; keeping the fast plan: %s",
                            research_out.get("error"),
                        )
                        if quick_out.get("plan") is None:
                            plan_pending = False
                            yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                            if run.gesture == "start":
                                yield line({"type": "session", "session": session_to_web(run.session)})
                    continue
                if item is IMAGE_DONE:
                    image_finished = True
                    image_pending = False
                    found = image_out.get("source")
                    if found and target is not None and not target.one_statement:
                        if not any(source.get("image") for source in target.sources):
                            _merge_sources_into(target, [found])
                            if not any(source.get("image") for source in (plan.sources or [])):
                                plan.sources = [*(plan.sources or []), found]
                            if note_source(found) is not None:
                                yield line({"type": "source", "source": found})
                    continue
                if isinstance(item, dict) and "type" in item:
                    if item.get("type") == "source":
                        if note_source(item.get("source") or {}) is None:
                            continue
                    yield line(item)
            if plan_pending:
                log.warning(
                    "explore deferred plan still running after the view; keeping provisional metadata"
                )
                plan_pending = False
                yield line({"type": "plan", "view": target.plan_view(provisional=False)})
                if run.gesture == "start":
                    yield line({"type": "session", "session": session_to_web(run.session)})

        builder.watch(source)
        source = builder.apply(source)
        if target.one_statement:
            view = save_statement_view(run, target, source)
        else:
            _merge_sources_into(target, received_sources)
            view, _ = save_full_view(run, target, source)
        saved = True
        appended = False
        prediction_saved.set()
        yield line({"type": "meta", **target.meta()})
        yield line({"type": "done", "view": view_to_web(view), "building": builder.pending()})
        if run.cancel.is_set():
            return

        def has_image(sources) -> bool:
            return any(source.get("image") for source in sources or [])

        if image_deferred and not research_pending:
            image_deferred = False
            if not has_image(target.sources) and not has_image(received_sources):
                yield from start_open_image()

        data_started = False
        data_pending = False
        data_out: dict[str, Any] = {}
        data_before = ""
        DATA_DONE = object()

        def start_data_pass() -> None:
            """Give the saved view a chart from a dataset Monid brought back after it was written."""
            nonlocal data_started, data_pending, data_before
            if data_started or run.monid is None or target is None or target.one_statement:
                return
            datasets = [dict(item) for item in run.monid.fetched if item.get("dataset")]
            if not datasets or run.cancel.is_set():
                return
            data_started = True
            data_pending = True
            data_before = str(view.get("source") or "")
            snapshot = dict(view)

            def data_in_worker() -> None:
                try:
                    data_out["source"] = explore_agent.write_with_data(run, snapshot, datasets)
                except BaseException as exc:
                    data_out["error"] = exc
                finally:
                    work_queue.put(DATA_DONE)

            threading.Thread(target=data_in_worker, daemon=True, name="explore-data").start()

        gen_started = False
        gen_pending = False
        gen_out: dict[str, Any] = {}
        GEN_DONE = object()

        def start_generated_pass() -> None:
            """After the view is saved, let a model build one more piece from tools chosen for the
            topic (off unless EXPLORE_GENERATED_PIECES is on and Monid is configured)."""
            nonlocal gen_started, gen_pending
            if gen_started or target is None or target.one_statement or run.cancel.is_set():
                return
            if not explore_generated.enabled():
                return
            gen_started = True
            gen_pending = True
            snapshot = dict(view)

            def gen_in_worker() -> None:
                try:
                    gen_out["piece"] = explore_generated.run_pass(run, snapshot, work_queue)
                except BaseException as exc:
                    gen_out["error"] = exc
                finally:
                    work_queue.put(GEN_DONE)

            threading.Thread(target=gen_in_worker, daemon=True, name="explore-generated").start()

        def late(item):
            """What the research and the open image bring once the view is saved, each kept on
            the saved view as it arrives: the person may open the next view before the research
            ends, and that view is written from what is saved."""
            nonlocal view, research_finished, research_pending, image_finished, image_pending
            nonlocal image_deferred, data_pending, gen_pending
            if item is GEN_DONE:
                gen_pending = False
                piece = gen_out.get("piece")
                if piece is not None and target is not None:
                    row = run.store.get_view(str(view["id"]))
                    placed = (
                        explore_generated.place(str(row.get("source") or ""), piece) if row else None
                    )
                    if placed:
                        row = run.store.update_view(
                            str(view["id"]),
                            {
                                "source": placed,
                                "sources": explore_generated.merge_sources(row.get("sources"), piece.sources),
                            },
                        )
                        if row is not None:
                            view = row
                            yield line({"type": "update", "view": view_to_web(view)})
                    else:
                        log.info("explore generated %s could not be placed in the view", piece.kind)
                elif gen_out.get("error") is not None:
                    log.warning("explore generated piece failed: %s", gen_out.get("error"))
                return
            if item is explore_agent.DATASET_READY:
                start_data_pass()
                return
            if item is DATA_DONE:
                data_pending = False
                new_source = data_out.get("source")
                if new_source and target is not None:
                    row = run.store.get_view(str(view["id"]))
                    # Only when the view is still as the data pass read it: never over a piece
                    # that was drawn in the meantime.
                    if row is not None and str(row.get("source") or "") == data_before:
                        row = run.store.update_view(str(view["id"]), {"source": new_source})
                        if row is not None:
                            view = row
                            yield line({"type": "update", "view": view_to_web(view)})
                    else:
                        log.info("explore data pass skipped: the view changed while it ran")
                elif data_out.get("error") is not None:
                    log.warning("explore data pass failed: %s", data_out.get("error"))
                return
            if item is RESEARCH_DONE:
                research_finished = True
                research_pending = False
                if image_deferred:
                    image_deferred = False
                    if not has_image(view.get("sources")) and not has_image(received_sources):
                        yield from start_open_image()
                research_plan = research_out.get("plan")
                if research_plan is not None and target is not None:
                    updated = _update_saved_view(run, target, view, research_plan, received_sources)
                    if updated is not None:
                        view = updated
                        run.plan = merge_plan(plan, research_plan)
                        yield line({"type": "update", "view": view_to_web(view)})
                elif research_out.get("error") is not None:
                    log.warning(
                        "explore research pass failed after save: %s", research_out.get("error")
                    )
                return
            if item is IMAGE_DONE:
                image_finished = True
                image_pending = False
                found = image_out.get("source")
                if found and target is not None:
                    updated = _add_source_to_saved_view(run, target, view, found)
                    if updated is not None:
                        view = updated
                        yield line({"type": "update", "view": view_to_web(view)})
                elif image_out.get("error") is not None:
                    log.info("explore open image failed after save: %s", image_out.get("error"))
                return
            if isinstance(item, dict) and item.get("type") == "source":
                found = note_source(item.get("source") or {})
                if found is not None and target is not None:
                    updated = _add_source_to_saved_view(run, target, view, found)
                    if updated is not None:
                        view = updated
                        yield line({"type": "update", "view": view_to_web(view)})
            elif isinstance(item, dict) and item.get("type") == "status":
                yield line(item)

        start_data_pass()
        start_generated_pass()
        if builder.pending():
            yield line({"type": "status", "text": "Building the interactive piece"})
            deadline = time.monotonic() + PIECE_AFTER_DONE_TIMEOUT
            while builder.pending() and time.monotonic() < deadline:
                if run.cancel.is_set():
                    return
                try:
                    item = work_queue.get(timeout=0.1)
                except queue.Empty:
                    continue
                yield from late(item)
            row = run.store.get_view(str(view["id"]))
            saved_source = str((row or view).get("source") or "")
            built = builder.apply(saved_source)
            if built != saved_source:
                row = run.store.update_view(str(view["id"]), {"source": built})
                if row is not None:
                    view = row
                    yield line({"type": "visual", "view": view_to_web(view)})

        # A still-running research pass or open image lookup may add real sources/related after
        # the view is already usable. Keep the connection open only for a bounded time and send
        # the update then.
        if research_pending or image_pending or data_pending or gen_pending:
            deadline = time.monotonic() + (
                GENERATED_AFTER_DONE_TIMEOUT if gen_pending else RESEARCH_AFTER_DONE_TIMEOUT
            )
            while (
                research_pending or image_pending or data_pending or gen_pending
            ) and time.monotonic() < deadline:
                if run.cancel.is_set():
                    return
                try:
                    item = work_queue.get(timeout=0.05)
                except queue.Empty:
                    continue
                yield from late(item)
            if research_pending or image_pending or data_pending or gen_pending:
                log.warning(
                    "explore research, image, data or generated piece still running after the saved view; continuing without it"
                )
                run.cancel.set()

        try:
            drawn = None if builder.asked else explore_agent.draw_view_visuals(run, view)
        except Exception as exc:  # a drawing pass never turns a saved view into an error
            log.warning("Explore visual pass failed: %s", exc)
            drawn = None
        if drawn is not None:
            yield line({"type": "visual", "view": view_to_web(drawn)})
    except Exception as exc:
        log.warning("explore stream failed: %s", exc)
        yield line({"type": "error", "message": "Explore couldn't build this view. Try again."})
    finally:
        prediction_saved.set()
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
