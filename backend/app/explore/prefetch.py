"""Explore's intent prefetch: warm the orchestrator plan for a likely next click.

The web calls `explore_prefetch` when a related item or ghost is hovered or focused for a
moment. The orchestrator (plan + Monid tools) runs in a background thread and its result is kept
in a small process cache keyed by (user, session, from view, gesture, normalized title) for two
minutes. The real stream checks the same key and, on a hit, replays the statuses/sources and plan
without calling the orchestrator again.

Prefetch is a cost checkpoint: at most two orchestrations in flight per session and six per
view, and any Monid spend is charged to the session budget whether or not the target is clicked.
"""

from __future__ import annotations

import logging
import queue
import threading
import time
from dataclasses import dataclass, field
from typing import Any

from types import SimpleNamespace

from ..agents.client import get_explore_fast_llm
from ..agents.prompts import reader_system
from ..config import get_settings
from . import agent
from . import predict as explore_predict

log = logging.getLogger(__name__)

PREFETCH_TTL = 120.0
VIEW_COUNTS_TTL = 600.0
MAX_CACHE_ENTRIES = 256
MAX_VIEW_COUNTS = 256
PREFETCH_WAIT_TIMEOUT = 10.0
MAX_IN_FLIGHT_PER_SESSION = 2
MAX_PER_VIEW = 6
PREFETCH_GESTURES = frozenset({"deeper", "beside", "ghost"})
RELATED_GESTURES = frozenset({"deeper", "beside"})

# Concept cards are short Curio explanations warmed while a view streams. They have their own
# small cache and limits so a long view cannot flood the model or the process.
CARD_TTL = 120.0
MAX_CARD_ENTRIES = 256
MAX_CARDS_PER_VIEW = 8
MAX_CARDS_IN_FLIGHT = 4
PREDICT_WAIT_SAVE = 15.0
PREDICT_FULL_VIEWS = 2

CardKey = tuple[str, str, str, str]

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
    events: list[dict[str, Any]] = field(default_factory=list)
    error: BaseException | None = None


@dataclass
class _CardEntry:
    key: CardKey
    session_id: str
    view_id: str
    concept: str
    done: threading.Event = field(default_factory=threading.Event)
    created_at: float = field(default_factory=time.monotonic)
    stored_at: float = 0.0
    text: str = ""
    error: BaseException | None = None


_lock = threading.RLock()
_cache: dict[CacheKey, _Entry] = {}
_view_counts: dict[tuple[str, str], tuple[float, int]] = {}
_cards: dict[CardKey, _CardEntry] = {}
_card_counts: dict[tuple[str, str], tuple[float, int]] = {}
_predictions_active = 0


def clear() -> None:
    """Drop the prefetch cache, concept cards and per-view counters (tests and clean start)."""
    global _predictions_active
    with _lock:
        _cache.clear()
        _view_counts.clear()
        _cards.clear()
        _card_counts.clear()
        _predictions_active = 0


def purge_session(session_id: str) -> None:
    """Drop a deleted session's cached prefetches, cards and per-view counters."""
    with _lock:
        for key, entry in list(_cache.items()):
            if entry.session_id == session_id:
                _cache.pop(key, None)
        for key in list(_view_counts):
            if key[0] == session_id:
                _view_counts.pop(key, None)
        for key, card in list(_cards.items()):
            if card.session_id == session_id:
                _cards.pop(key, None)
        for key in list(_card_counts):
            if key[0] == session_id:
                _card_counts.pop(key, None)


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
    expired_cards = [
        key
        for key, card in _cards.items()
        if card.done.is_set() and now - card.stored_at >= CARD_TTL
    ]
    for key in expired_cards:
        _cards.pop(key, None)
    stale_cards = [
        key
        for key, (saved_at, _count) in _card_counts.items()
        if now - saved_at >= min(VIEW_COUNTS_TTL, CARD_TTL)
    ]
    for key in stale_cards:
        _card_counts.pop(key, None)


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


def _evict_oldest_cards_locked(*, limit: int | None = None) -> None:
    limit = MAX_CARD_ENTRIES if limit is None else limit
    while len(_cards) > max(0, limit):
        oldest = min(
            _cards.items(),
            key=lambda item: (not item[1].done.is_set(), item[1].created_at),
        )[0]
        _cards.pop(oldest, None)


def _evict_oldest_card_counts_locked(*, limit: int | None = None) -> None:
    limit = MAX_VIEW_COUNTS if limit is None else limit
    while len(_card_counts) > max(0, limit):
        oldest = min(_card_counts.items(), key=lambda item: item[1][0])[0]
        _card_counts.pop(oldest, None)


def _cards_in_flight_locked() -> int:
    return sum(1 for card in _cards.values() if not card.done.is_set())


def _concept_key(concept: Any) -> str:
    raw = str(concept or "").strip().casefold()
    if not raw:
        return ""
    if raw.startswith("concept:"):
        raw = raw[len("concept:") :]
    slug = "".join(ch if (ch.isalnum() or ch == "-") else "-" for ch in raw).strip("-")
    return f"concept:{slug}" if slug else ""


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
    # No Monid spend before a real click: warm the plan tool-free, even when Monid is configured.
    # A click that uses this plan still runs the normal view writer; research is not pre-bought.
    saved_monid = getattr(run, "monid", None)
    try:
        run.monid = None
        plan = agent.run_plan(run)
        events = _drain_events(run)
    except BaseException as exc:  # recorded for the waiting stream; never escapes the thread
        log.warning("explore prefetch session_id=%s failed: %s", entry.session_id, exc)
        with _lock:
            entry.error = exc
            entry.stored_at = time.monotonic()
            entry.done.set()
        return
    finally:
        run.monid = saved_monid
    with _lock:
        entry.plan = plan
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


def _run_card(entry: _CardEntry, context: str, title: str, language: str, llm: Any) -> None:
    try:
        client = llm or get_explore_fast_llm()
        system = reader_system(language or "en")
        passage = " ".join(str(context or "").split())[:4000]
        user = (
            f"Selected text: {entry.concept}\n\n"
            f"Source passage ({title or 'Explore view'}):\n{passage}"
        )
        text = " ".join(str(client.complete_text(system, user) or "").split()).strip()
        if not text:
            raise ValueError("the model answered with an empty card")
        with _lock:
            entry.text = text[:1600]
            entry.stored_at = time.monotonic()
            entry.done.set()
    except BaseException as exc:
        log.info("explore concept card failed for %s: %s", entry.concept, exc)
        with _lock:
            entry.error = exc
            entry.stored_at = time.monotonic()
            entry.done.set()


def start_card(
    user_id: str,
    session_id: str,
    view_id: str,
    concept: str,
    context: str = "",
    *,
    title: str = "",
    language: str = "en",
    llm: Any = None,
) -> dict[str, Any]:
    """Warm one concept's short Curio card in the background, bounded per view and in flight."""
    key_concept = _concept_key(concept)
    if not key_concept:
        return {"ok": False}
    if not get_settings().explore_prefetch:
        return {"ok": False}
    key: CardKey = (str(user_id), str(session_id), str(view_id), key_concept)
    now = time.monotonic()
    with _lock:
        _purge_locked(now)
        existing = _cards.get(key)
        if existing is not None and (not existing.done.is_set() or (
            existing.error is None and existing.text and now - existing.stored_at < CARD_TTL
        )):
            return {"ok": True, "key": key_concept}
        if _cards_in_flight_locked() >= MAX_CARDS_IN_FLIGHT:
            return {"ok": False, "key": key_concept}
        count_key = (str(session_id), str(view_id))
        _saved_at, count = _card_counts.get(count_key, (now, 0))
        if count >= MAX_CARDS_PER_VIEW:
            return {"ok": False, "key": key_concept}
        entry = _CardEntry(
            key=key,
            session_id=str(session_id),
            view_id=str(view_id),
            concept=key_concept.split(":", 1)[1].replace("-", " "),
        )
        _cards[key] = entry
        _card_counts[count_key] = (now, count + 1)
        _evict_oldest_cards_locked()
        _evict_oldest_card_counts_locked()
    threading.Thread(
        target=_run_card,
        args=(entry, context, title, language, llm),
        daemon=True,
        name="explore-concept-card",
    ).start()
    return {"ok": True, "key": key_concept}


def take_card(user_id: str, session_id: str, view_id: str, concept: str) -> str | None:
    """The warmed card text for a concept, or None when it is not ready (the click streams)."""
    key_concept = _concept_key(concept)
    if not key_concept:
        return None
    key: CardKey = (str(user_id), str(session_id), str(view_id), key_concept)
    now = time.monotonic()
    with _lock:
        _purge_locked(now)
        entry = _cards.get(key)
        if (
            entry is None
            or not entry.done.is_set()
            or entry.error is not None
            or not entry.text
            or now - entry.stored_at >= CARD_TTL
        ):
            return None
        return entry.text


def _prediction_params(candidate: dict[str, Any], session_id: str, view_id: str) -> Any:
    kind = candidate.get("kind")
    gesture = "ghost" if kind == "ghost" else "deeper"
    piece = candidate.get("piece") if kind != "ghost" else None
    ghost = candidate.get("ghost") if kind == "ghost" else None
    if ghost is not None:
        ghost = {**ghost, "from": ghost.get("from") or view_id}
    return SimpleNamespace(
        session_id=session_id,
        from_view_id=view_id,
        gesture=gesture,
        piece=piece,
        ghost=ghost,
        text=None,
        compare_with=None,
        answer=None,
        dwell_ms=None,
        skipped_by_back=None,
    )


def _run_predictions(
    run: Any,
    snapshot: dict[str, Any],
    save_event: threading.Event | None,
) -> None:
    global _predictions_active
    session_id = str(run.session.get("id") or "")
    view_id = str(snapshot.get("id") or "")
    user_id = str(getattr(getattr(run, "ctx", None), "user_id", "") or "")
    try:
        history = run.store.click_history(limit=20)
        candidates = explore_predict.get_predictor().predict(
            snapshot, history, run.prefs or {}
        )
        if not candidates:
            return
        # Start every offered concept's card at once; cards are tiny and independent.
        for candidate in candidates:
            if candidate.get("kind") != "concept":
                continue
            start_card(
                user_id,
                session_id,
                view_id,
                candidate.get("key") or candidate.get("title") or "",
                candidate.get("context") or "",
                title=str(snapshot.get("title") or ""),
                language=str(getattr(run, "language", "en") or "en"),
            )
        # The view row must exist before logging (foreign keys) and before preparing a next step.
        if save_event is not None and not save_event.wait(PREDICT_WAIT_SAVE):
            log.info("explore predict session_id=%s skipped: view was not saved", session_id)
            return
        saved_view = run.store.get_view(view_id) if view_id else None
        if saved_view is None:
            return
        # The prediction started on the first concept link; the finished view may carry more
        # concepts/pieces. Warm their cards too and log every offered term, even unranked ones.
        known = {str(item.get("key") or "") for item in candidates}
        extra = []
        for item in explore_predict.offered(saved_view):
            if item.get("kind") == "concept":
                start_card(
                    user_id,
                    session_id,
                    view_id,
                    item.get("key") or item.get("title") or "",
                    item.get("context") or "",
                    title=str(saved_view.get("title") or snapshot.get("title") or ""),
                    language=str(getattr(run, "language", "en") or "en"),
                )
            if item["key"] not in known:
                known.add(item["key"])
                extra.append({**item, "score": 0.25, "reason": "offered after first prediction"})
        candidates = [*candidates, *extra]
        run.store.record_offerings(session_id, view_id, candidates)
        full = 0
        for candidate in candidates:
            if full >= PREDICT_FULL_VIEWS:
                break
            if candidate.get("kind") not in ("related", "ghost"):
                continue
            try:
                prepared = agent.prepare_step(
                    run.ctx, run.store, _prediction_params(candidate, session_id, view_id)
                )
                start(prepared)
                full += 1
            except Exception as exc:
                log.info(
                    "explore predicted prefetch for %s skipped: %s",
                    candidate.get("key"),
                    exc,
                )
    except BaseException as exc:
        log.info("explore prediction pass failed: %s", exc)
    finally:
        with _lock:
            _predictions_active = max(0, _predictions_active - 1)


def start_predictions(
    run: Any,
    snapshot: dict[str, Any],
    *,
    save_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Rank the view's candidates and warm their cards/full views in the background.

    Called as soon as a few view statements have streamed. Never blocks the stream, never calls
    Monid (the full-view prefetch is tool-free), and respects `EXPLORE_PREFETCH`.
    """
    global _predictions_active
    if not get_settings().explore_prefetch:
        return {"ok": False}
    session_id = str((run.session or {}).get("id") or "")
    view_id = str(snapshot.get("id") or "")
    if not session_id or not view_id:
        return {"ok": False}
    with _lock:
        _predictions_active += 1
    threading.Thread(
        target=_run_predictions,
        args=(run, snapshot, save_event),
        daemon=True,
        name="explore-predict",
    ).start()
    return {"ok": True, "session_id": session_id, "view_id": view_id}


def wait_idle(timeout: float = 5.0) -> bool:
    """Wait until no prefetch, card or prediction pass is in flight (tests and orderly shutdown)."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with _lock:
            busy = (
                _predictions_active > 0
                or any(not entry.done.is_set() for entry in _cache.values())
                or any(not card.done.is_set() for card in _cards.values())
            )
        if not busy:
            return True
        time.sleep(0.005)
    return False
