"""Explore's intent prefetch: warm the orchestrator plan for a likely next click.

The web calls `explore_prefetch` when a related item or ghost is hovered or focused for a
moment. The orchestrator (plan + Monid tools) runs in a background thread and its result is kept
in a small process cache keyed by (user, session, from view, gesture, normalized title) for two
minutes. The real stream checks the same key and, on a hit, replays the statuses/sources and plan
without calling the orchestrator again.

The same cache warms missing what-if controls when a block's menu opens. Prefetch is a cost
checkpoint: at most two jobs in flight per session and six per view. Any Monid spend is charged
to the session budget whether or not the target is clicked.
"""

from __future__ import annotations

import logging
import queue
import threading
import time
from dataclasses import dataclass, field
from hashlib import sha256
from typing import Any

from ..config import get_settings
from . import agent

log = logging.getLogger(__name__)

PREFETCH_TTL = 120.0
VIEW_COUNTS_TTL = 600.0
MAX_CACHE_ENTRIES = 256
MAX_VIEW_COUNTS = 256
PREFETCH_WAIT_TIMEOUT = 10.0
WHAT_IF_WAIT_TIMEOUT = 4.5
MAX_IN_FLIGHT_PER_SESSION = 2
MAX_PER_VIEW = 6
PREFETCH_GESTURES = frozenset({"deeper", "beside", "ghost"})
RELATED_GESTURES = frozenset({"deeper", "beside"})

CacheKey = tuple[str, str, str, str, str]


@dataclass
class _Entry:
    key: CacheKey
    session_id: str
    view_id: str
    done: threading.Event = field(default_factory=threading.Event)
    created_at: float = field(default_factory=time.monotonic)
    stored_at: float = 0.0
    plan: agent.Plan | None = None
    what_if: dict[str, Any] | None = None
    events: list[dict[str, Any]] = field(default_factory=list)
    error: BaseException | None = None


_lock = threading.RLock()
_cache: dict[CacheKey, _Entry] = {}
_view_counts: dict[tuple[str, str], tuple[float, int]] = {}


def clear() -> None:
    """Drop the prefetch cache and per-view counters (tests and a clean process start)."""
    with _lock:
        _cache.clear()
        _view_counts.clear()


def purge_session(session_id: str) -> None:
    """Drop a deleted session's cached prefetches and per-view counters."""
    with _lock:
        for key, entry in list(_cache.items()):
            if entry.session_id == session_id:
                _cache.pop(key, None)
        for key in list(_view_counts):
            if key[0] == session_id:
                _view_counts.pop(key, None)


def _normalize_title(title: Any) -> str:
    return " ".join(str(title or "").split()).casefold()


def _key_gesture(gesture: str) -> str:
    """A related title plans the same whether it is hovered as beside or clicked deeper."""
    return "related" if gesture in RELATED_GESTURES else gesture


def cache_key(run: Any) -> CacheKey:
    """The key shared by a prefetch and the matching stream, from the prepared run."""
    preview = agent.provisional_target(run)
    user = str(getattr(getattr(run, "ctx", None), "user_id", "") or "")
    session = str(run.session.get("id") or "")
    current = run.current_view or {}
    from_view = str(current.get("id") or getattr(run, "from_view_id", "") or "")
    return (user, session, from_view, _key_gesture(str(run.gesture)), _normalize_title(preview.title))


def key_text(key: CacheKey) -> str:
    return "|".join(key)


def _fresh(entry: _Entry, now: float) -> bool:
    return now - entry.stored_at < PREFETCH_TTL


def _purge_locked(now: float) -> None:
    expired = [
        key
        for key, entry in _cache.items()
        if entry.done.is_set() and now - entry.stored_at >= PREFETCH_TTL
    ]
    for key in expired:
        _cache.pop(key, None)
    view_ttl = min(VIEW_COUNTS_TTL, PREFETCH_TTL)
    stale = [
        key
        for key, (saved_at, _count) in _view_counts.items()
        if now - saved_at >= view_ttl
    ]
    for key in stale:
        _view_counts.pop(key, None)


def _evict_oldest_cache_locked(*, limit: int | None = None) -> None:
    limit = MAX_CACHE_ENTRIES if limit is None else limit
    while len(_cache) > max(0, limit):
        oldest = min(
            _cache.items(),
            key=lambda item: (not item[1].done.is_set(), item[1].created_at),
        )[0]
        _cache.pop(oldest, None)


def _evict_oldest_view_counts_locked(*, limit: int | None = None) -> None:
    limit = MAX_VIEW_COUNTS if limit is None else limit
    while len(_view_counts) > max(0, limit):
        oldest = min(_view_counts.items(), key=lambda item: item[1][0])[0]
        _view_counts.pop(oldest, None)


def _in_flight_locked(session_id: str) -> int:
    return sum(
        1
        for entry in _cache.values()
        if entry.session_id == session_id and not entry.done.is_set()
    )


def _drain_events(run: Any) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    events_queue = getattr(run, "events", None)
    if events_queue is None:
        return events
    while True:
        try:
            item = events_queue.get_nowait()
        except queue.Empty:
            break
        if isinstance(item, dict) and item.get("type") in ("status", "source"):
            events.append(item)
    return events


def _run_prefetch(entry: _Entry, run: Any) -> None:
    try:
        if run.gesture == "what_if":
            entry.what_if = agent.suggest_what_if(run)
        else:
            entry.plan = agent.run_plan(run)
        events = _drain_events(run)
    except BaseException as exc:  # recorded for the waiting stream; never escapes the thread
        log.warning("explore prefetch session_id=%s failed: %s", entry.session_id, exc)
        with _lock:
            entry.error = exc
            entry.stored_at = time.monotonic()
            entry.done.set()
        return
    with _lock:
        entry.events = events
        entry.stored_at = time.monotonic()
        entry.done.set()


def start(run: Any, *, key: CacheKey | None = None) -> dict[str, Any]:
    """Start (or join) a background prefetch for `run`. Returns `{ok, key}` quickly."""
    key = key or cache_key(run)
    session_id = key[1]
    from_view = key[2]
    if not get_settings().explore_prefetch:
        log.info(
            "explore prefetch session_id=%s result=miss reason=disabled key=%s",
            session_id,
            key_text(key),
        )
        return {"ok": False, "key": key_text(key)}

    now = time.monotonic()
    with _lock:
        _purge_locked(now)
        existing = _cache.get(key)
        if existing is not None:
            if not existing.done.is_set() or (
                existing.error is None and _fresh(existing, now)
            ):
                log.info(
                    "explore prefetch session_id=%s result=duplicate key=%s",
                    session_id,
                    key_text(key),
                )
                return {"ok": True, "key": key_text(key)}
            _cache.pop(key, None)
        if _in_flight_locked(session_id) >= MAX_IN_FLIGHT_PER_SESSION:
            log.info(
                "explore prefetch session_id=%s result=refused reason=in_flight key=%s",
                session_id,
                key_text(key),
            )
            return {"ok": False, "key": key_text(key)}
        count_key = (session_id, from_view)
        _saved_at, count = _view_counts.get(count_key, (now, 0))
        if count >= MAX_PER_VIEW:
            log.info(
                "explore prefetch session_id=%s result=refused reason=view_limit key=%s",
                session_id,
                key_text(key),
            )
            return {"ok": False, "key": key_text(key)}
        entry = _Entry(key=key, session_id=session_id, view_id=from_view)
        _cache[key] = entry
        _view_counts[count_key] = (now, count + 1)
        _evict_oldest_cache_locked()
        _evict_oldest_view_counts_locked()

    log.info(
        "explore prefetch session_id=%s result=started gesture=%s key=%s",
        session_id,
        key[3],
        key_text(key),
    )
    threading.Thread(
        target=_run_prefetch,
        args=(entry, run),
        daemon=True,
        name="explore-prefetch",
    ).start()
    return {"ok": True, "key": key_text(key)}


def what_if(run: agent.Run) -> dict[str, Any]:
    """Read or warm a block's control within the shared prefetch limits."""
    current = run.current_view or {}
    source = current.get("source") or ""
    piece = run.piece or {}
    ref = piece.get("ref") or ""
    if piece.get("kind") != "block" or ref not in agent._top_level_pieces(source):
        return {"ok": False}
    for control in agent.normalize_what_ifs(current.get("what_ifs"), refs={ref}):
        return {"ok": True, "what_if": control}

    signature = sha256(agent.statement_text(source, ref).encode()).hexdigest()[:16]
    key = (str(run.ctx.user_id), str(run.session["id"]), str(current["id"]), "what_if", f"{ref}:{signature}")
    result = start(run, key=key)
    if not result["ok"]:
        return result
    with _lock:
        entry = _cache.get(key)
    if entry is not None and entry.done.wait(WHAT_IF_WAIT_TIMEOUT):
        return {**result, "what_if": entry.what_if}
    return result


def take(run: Any) -> tuple[agent.Plan, list[dict[str, Any]]] | None:
    """The cached plan and its status/source transcript for `run`, waiting if still in flight."""
    if run.gesture not in PREFETCH_GESTURES:
        return None
    key = cache_key(run)
    session_id = key[1]
    if not get_settings().explore_prefetch:
        log.info(
            "explore prefetch session_id=%s result=miss reason=disabled key=%s",
            session_id,
            key_text(key),
        )
        return None

    with _lock:
        _purge_locked(time.monotonic())
        entry = _cache.get(key)
    if entry is None:
        log.info("explore prefetch session_id=%s result=miss key=%s", session_id, key_text(key))
        return None

    # An in-flight prefetch is joined briefly; a slow one falls back to a normal orchestrator run.
    deadline = time.monotonic() + PREFETCH_WAIT_TIMEOUT
    while not entry.done.wait(0.05):
        cancel = getattr(run, "cancel", None)
        if cancel is not None and cancel.is_set():
            return None
        if time.monotonic() >= deadline:
            log.info(
                "explore prefetch session_id=%s result=miss reason=timeout key=%s",
                session_id,
                key_text(key),
            )
            return None
    now = time.monotonic()
    with _lock:
        _purge_locked(now)
        if entry.plan is None or entry.error is not None or not _fresh(entry, now):
            if _cache.get(key) is entry:
                _cache.pop(key, None)
            log.info(
                "explore prefetch session_id=%s result=miss reason=failed key=%s",
                session_id,
                key_text(key),
            )
            return None
        plan = entry.plan
        events = list(entry.events)
    log.info("explore prefetch session_id=%s result=hit key=%s", session_id, key_text(key))
    return plan, events


def wait_idle(timeout: float = 5.0) -> bool:
    """Wait until no prefetch is in flight (handy for tests and orderly shutdowns)."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with _lock:
            busy = any(not entry.done.is_set() for entry in _cache.values())
        if not busy:
            return True
        time.sleep(0.005)
    return False
