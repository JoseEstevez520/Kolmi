"""Small learned pieces around Explore: embeddings, duplicate suppression, MMR ranking and
positions by meaning. Every part is optional at runtime: without an embeddings key the
embedder is None and Explore behaves exactly as it did before.
"""

from __future__ import annotations

import json
import logging
import math
import random
from functools import lru_cache
from typing import Any

from ..config import get_settings
from ..rag import embeddings as rag_embeddings
from ..rag.embeddings import Embedder

log = logging.getLogger(__name__)

# Gestures that can open a fresh view and therefore can repeat an existing one.
DEDUPE_GESTURES = frozenset({"deeper", "beside", "ghost", "asked"})

# Rank with a standard MMR blend: relevance to what is in focus minus redundancy with what has
# been seen (and with what was already picked), plus an explicit coverage bonus.
MMR_LAMBDA = 0.7
COVERAGE_WEIGHT = 0.15
GHOST_CAP = 4

# The map stores positions as offsets in [-1, 1] from the centre of the view's region box.
POSITION_SCALE = 0.9


def get_embedder() -> Embedder | None:
    """The app's embedder, looked up at call time so tests and settings can swap it."""
    return rag_embeddings.get_embedder()


def as_vector(value: Any) -> list[float] | None:
    """A stored vector as floats: lists from memory/fakes, or pgvector's text form."""
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            value = json.loads(text)
        except ValueError:
            return None
    if isinstance(value, (list, tuple)):
        try:
            vector = [float(item) for item in value]
        except (TypeError, ValueError):
            return None
        return vector or None
    return None


def cosine(a: list[float], b: list[float]) -> float:
    """Cosine similarity, 0 for empty or orthogonal vectors."""
    size = min(len(a), len(b))
    if size == 0:
        return 0.0
    dot = sum(a[index] * b[index] for index in range(size))
    norm_a = math.sqrt(sum(a[index] * a[index] for index in range(size)))
    norm_b = math.sqrt(sum(b[index] * b[index] for index in range(size)))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def view_text(title: str, summary: str) -> str:
    """What a view is embedded as: its title and summary."""
    title = " ".join(str(title or "").split())
    summary = " ".join(str(summary or "").split())
    if title and summary:
        return f"{title}\n{summary}"
    return title or summary


def candidate_text(title: str, piece: dict[str, Any] | None) -> str:
    """What a prospective view is embedded as: the provisional title plus the selected piece."""
    title = " ".join(str(title or "").split())
    piece_text = " ".join(str((piece or {}).get("text") or "").split())
    if piece_text and piece_text.casefold() != title.casefold():
        return f"{title}\n{piece_text}" if title else piece_text
    return title


def _view_vectors(embedder: Embedder, views: list[dict[str, Any]]) -> list[list[float]] | None:
    vectors: list[list[float] | None] = [as_vector(view.get("embedding")) for view in views]
    missing = [index for index, vector in enumerate(vectors) if vector is None]
    if missing:
        texts = [view_text(views[i].get("title") or "", views[i].get("summary") or "") for i in missing]
        try:
            embedded = embedder.embed(texts)
        except Exception as exc:
            log.warning("explore embeddings failed while reading views: %s", exc)
            return None
        if len(embedded) != len(missing):
            return None
        for index, vector in zip(missing, embedded):
            vectors[index] = as_vector(vector)
    if any(vector is None for vector in vectors):
        return None
    return [vector for vector in vectors if vector is not None]


def find_revisit(
    run: Any,
    preview: Any,
    *,
    embedder: Embedder | None = None,
    threshold: float | None = None,
) -> dict[str, Any] | None:
    """The existing view to reuse for this gesture, when it is close enough to repeat it."""
    gesture = getattr(run, "gesture", "")
    if gesture not in DEDUPE_GESTURES:
        return None
    if getattr(preview, "in_place", False) or getattr(preview, "one_statement", None):
        return None
    embedder = embedder if embedder is not None else get_embedder()
    if embedder is None:
        return None
    if threshold is None:
        threshold = get_settings().explore_dedupe_threshold

    views = list(getattr(run, "views", None) or [])
    if not views:
        return None
    text = candidate_text(getattr(preview, "title", ""), getattr(run, "piece", None))
    if not text.strip():
        return None

    vectors = _view_vectors(embedder, views)
    if vectors is None:
        return None
    try:
        [candidate] = embedder.embed([text])
    except Exception as exc:
        log.warning("explore embeddings failed while checking a repeat: %s", exc)
        return None
    candidate_vector = as_vector(candidate)
    if candidate_vector is None:
        return None

    best: dict[str, Any] | None = None
    best_score = -2.0
    for view, vector in zip(views, vectors):
        score = cosine(candidate_vector, vector)
        if score > best_score:
            best_score = score
            best = view
    if best is not None and best_score >= float(threshold):
        return best
    return None


def record_revisit(run: Any, existing: dict[str, Any]) -> dict[str, Any]:
    """Record a link from the current view to a reused view and put it back in the trail.

    The reused view keeps the parent and edge it was first saved with: a revisit adds an edge
    on the map through the session's links rather than rewriting how the view was first made.
    """
    store = run.store
    gesture = getattr(run, "gesture", "deeper")
    current = getattr(run, "current_view", None) or {}
    ghost = getattr(run, "ghost", None) or {}
    if gesture == "ghost":
        parent = str(ghost.get("from") or "").strip() or current.get("id")
    else:
        parent = current.get("id") if isinstance(current, dict) else None

    if parent and parent != existing.get("id"):
        updated = store.append_link(run.session["id"], {"from": parent, "to": existing["id"], "kind": gesture})
        if updated:
            run.session = updated

    updated_session = store.append_trail(run.session["id"], existing["id"])
    if updated_session:
        run.session = updated_session
    log_session_stats(store, run.session["id"])
    return existing


def revisit_plan_view(view: dict[str, Any]) -> dict[str, Any]:
    """The final plan shape for an existing view reused in place of a new one."""
    return {
        "id": view.get("id"),
        "title": view.get("title") or "",
        "icon": view.get("icon") or "",
        "region": view.get("region") or "",
        "parent_id": view.get("parent_id"),
        "edge": view.get("edge") or "deeper",
        "provisional": False,
    }


@lru_cache(maxsize=8)
def _projection_axes(dimensions: int) -> tuple[tuple[float, ...], tuple[float, ...]]:
    rng = random.Random(0xE1F10E)
    axes: list[tuple[float, ...]] = []
    for _ in range(2):
        raw = [rng.uniform(-1.0, 1.0) for _ in range(dimensions)]
        norm = math.sqrt(sum(value * value for value in raw)) or 1.0
        axes.append(tuple(value / norm for value in raw))
    return axes[0], axes[1]


def position_from_embedding(vector: Any) -> dict[str, float] | None:
    """A stable relative point inside the region box, projected from the view's embedding."""
    values = as_vector(vector)
    if not values:
        return None
    norm = math.sqrt(sum(value * value for value in values))
    if norm == 0:
        return {"x": 0.0, "y": 0.0}
    axis_x, axis_y = _projection_axes(len(values))
    scale = math.sqrt(len(values)) * POSITION_SCALE
    raw_x = sum(value * weight for value, weight in zip(values, axis_x)) / norm
    raw_y = sum(value * weight for value, weight in zip(values, axis_y)) / norm
    # tanh keeps every point inside (-1, 1) while spreading typical projections around the box.
    return {
        "x": round(math.tanh(raw_x * scale), 6),
        "y": round(math.tanh(raw_y * scale), 6),
    }


def enrich_view(store: Any, view: dict[str, Any], *, embedder: Embedder | None = None) -> dict[str, Any]:
    """Embed a saved view (title + summary) and store its vector and map position."""
    embedder = embedder if embedder is not None else get_embedder()
    if embedder is None:
        return view
    text = view_text(view.get("title") or "", view.get("summary") or "")
    if not text:
        return view
    try:
        [raw_vector] = embedder.embed([text])
    except Exception as exc:
        log.warning("explore embeddings failed for view %s: %s", view.get("id"), exc)
        return view
    vector = as_vector(raw_vector)
    if vector is None:
        return view
    position = position_from_embedding(vector)
    updated = store.update_view(str(view["id"]), {"embedding": vector, "position": position})
    row = updated if updated is not None else {**view, "embedding": vector, "position": position}
    log_session_stats(store, str(view.get("session_id") or ""))
    return row


def _coverage_key(item: dict[str, Any]) -> str | None:
    region = str(item.get("region") or "").strip()
    if region:
        return f"region:{region.casefold()}"
    relation = str(item.get("relation") or "").strip()
    if relation:
        return f"relation:{relation.casefold()}"
    return None


def rank_candidates(
    items: list[dict[str, Any]],
    vectors: list[list[float]],
    *,
    query_vector: list[float] | None = None,
    seen_vectors: list[list[float]] | None = None,
    seen_counts: dict[str, int] | None = None,
    lambda_: float = MMR_LAMBDA,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Order candidates with MMR against what is already seen, plus a coverage bonus."""
    if not items:
        return []
    seen = list(seen_vectors or [])
    counts = dict(seen_counts or {})
    remaining = list(range(len(items)))
    ordered: list[dict[str, Any]] = []

    while remaining:
        best_index = remaining[0]
        best_score = -float("inf")
        for index in remaining:
            vector = vectors[index]
            relevance = cosine(vector, query_vector) if query_vector is not None else 0.0
            redundancy = max((cosine(vector, other) for other in seen), default=0.0)
            key = _coverage_key(items[index])
            coverage = 0.0
            if key is not None:
                coverage = COVERAGE_WEIGHT / (1 + counts.get(key, 0))
            score = lambda_ * relevance - (1.0 - lambda_) * redundancy + coverage
            if score > best_score:
                best_score = score
                best_index = index
        remaining.remove(best_index)
        item = dict(items[best_index])
        ordered.append(item)
        seen.append(vectors[best_index])
        key = _coverage_key(item)
        if key is not None:
            counts[key] = counts.get(key, 0) + 1
        if limit is not None and len(ordered) >= limit:
            break
    return ordered


def _seen_counts(run: Any, current: dict[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for view in getattr(run, "views", None) or []:
        region = str(view.get("region") or "").strip()
        if region:
            key = f"region:{region.casefold()}"
            counts[key] = counts.get(key, 0) + 1
    for related in current.get("related") or []:
        if isinstance(related, dict):
            key = _coverage_key(related)
            if key and key.startswith("relation:"):
                counts[key] = counts.get(key, 0) + 1
    return counts


def _seen_vectors(run: Any) -> list[list[float]]:
    vectors: list[list[float]] = []
    for view in getattr(run, "views", None) or []:
        vector = as_vector(view.get("embedding"))
        if vector is not None:
            vectors.append(vector)
    return vectors


def rank_plan(run: Any, plan: Any, *, embedder: Embedder | None = None) -> Any:
    """Rank related and ghosts with MMR, unfiltered and optional; ghost cap 4."""
    embedder = embedder if embedder is not None else get_embedder()
    if embedder is None:
        return plan
    related = [dict(item) for item in (getattr(plan, "related", None) or [])]
    ghosts = [dict(item) for item in (getattr(plan, "ghosts", None) or [])]
    if not related and not ghosts:
        return plan

    seen_titles = {
        str(view.get("title") or "").strip().casefold()
        for view in getattr(run, "views", None) or []
        if str(view.get("title") or "").strip()
    }
    related = [item for item in related if str(item.get("title") or "").strip().casefold() not in seen_titles]
    ghosts = [item for item in ghosts if str(item.get("title") or "").strip().casefold() not in seen_titles]

    candidates = related + ghosts
    if not candidates:
        plan.related = []
        plan.ghosts = []
        return plan
    titles = [str(item.get("title") or "") for item in candidates]
    try:
        raw_vectors = embedder.embed(titles)
    except Exception as exc:
        log.warning("explore embeddings failed while ranking suggestions: %s", exc)
        return plan
    vectors: list[list[float]] = []
    for raw in raw_vectors:
        vector = as_vector(raw)
        if vector is None:
            return plan
        vectors.append(vector)
    if len(vectors) != len(candidates):
        return plan

    current = getattr(run, "current_view", None) or {}
    query_vector = as_vector(current.get("embedding"))
    if query_vector is None:
        current_id = current.get("id")
        for view in getattr(run, "views", None) or []:
            if current_id and view.get("id") == current_id:
                query_vector = as_vector(view.get("embedding"))
                break
    seen_vectors = _seen_vectors(run)
    seen_counts = _seen_counts(run, current)

    related_vectors = vectors[: len(related)]
    ghost_vectors = vectors[len(related) :]
    ranked_related = rank_candidates(
        related,
        related_vectors,
        query_vector=query_vector,
        seen_vectors=seen_vectors,
        seen_counts=seen_counts,
    )
    ranked_ghosts = rank_candidates(
        ghosts,
        ghost_vectors,
        query_vector=query_vector,
        seen_vectors=seen_vectors,
        seen_counts=seen_counts,
        limit=GHOST_CAP,
    )
    plan.related = ranked_related
    plan.ghosts = ranked_ghosts
    return plan


def log_session_stats(store: Any, session_id: str) -> None:
    """One structured line per session update: repeats avoided and distinct regions visited."""
    if not session_id:
        return
    try:
        session = store.get_session(session_id) or {}
        views = store.views_for(session_id)
    except Exception:
        return
    trail = list(session.get("trail") or [])
    repeats = max(0, len(trail) - len(set(trail)))
    regions = {
        str(view.get("region") or "").strip()
        for view in views
        if str(view.get("region") or "").strip()
    }
    log.info(
        "explore ml session_id=%s repeats_avoided=%d distinct_regions=%d",
        session_id,
        repeats,
        len(regions),
    )
