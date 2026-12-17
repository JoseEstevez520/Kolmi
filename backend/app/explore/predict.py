"""Explore's next-click predictor: rank the concepts and pieces a person is likely to open.

The interface is deliberately small: `predict(view, history, prefs)` returns ranked candidates
drawn only from what the view actually offers (concept links, related cards, ghosts). Today
`LLMPredictor` asks Explore's fast model to rank them; a per-person model can implement the same
method later without touching the stream, prefetch cache or logging.

History is the person's recent offered/clicked rows (see ExploreStore.click_history): it is
evidence for the ranker, never a hard gate. The predictor never invents a candidate that is not
in the view.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Protocol

from ..config import get_settings
from ..agents.client import get_explore_fast_llm, get_explore_llm

log = logging.getLogger(__name__)

_CONCEPT = re.compile(r"\[([^\]]+)\]\((?:<)?concept:([a-z0-9-]{1,60})(?:>)?\)", re.I)
_MAX_CANDIDATES = 12
_MAX_PROMPT_SOURCE = 7000


class Predictor(Protocol):
    """`(view, history, prefs) -> ranked candidates`; the only seam a personal model needs."""

    def predict(
        self,
        view: dict[str, Any],
        history: list[dict[str, Any]] | None = None,
        prefs: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]: ...


def _context_around(source: str, start: int, end: int) -> str:
    """The paragraph or list item around a concept link, as plain-ish text for its card."""
    left = max(source.rfind("\n\n", 0, start), source.rfind("\n- ", 0, start), 0)
    right_candidates = [source.find(sep, end) for sep in ("\n\n", "\n- ")]
    right_candidates = [value for value in right_candidates if value != -1]
    right = min(right_candidates) if right_candidates else len(source)
    text = source[left:right]
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[*_`#>]", "", text)
    return " ".join(text.split())[:1200]


def offered(view: dict[str, Any]) -> list[dict[str, Any]]:
    """Every clickable candidate a view offers, in source/related/ghost order."""
    source = str(view.get("source") or "")
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for match in _CONCEPT.finditer(source):
        label = " ".join(match.group(1).split())[:120]
        slug = match.group(2).strip().lower()
        if not slug:
            continue
        key = f"concept:{slug}"
        if key in seen:
            continue
        seen.add(key)
        out.append(
            {
                "kind": "concept",
                "key": key,
                "title": label or slug.replace("-", " "),
                "gesture": "deeper",
                "piece": {"kind": "span", "ref": slug, "text": _context_around(source, match.start(), match.end())},
                "context": _context_around(source, match.start(), match.end()),
                "score": 0.0,
                "reason": "",
            }
        )
    for item in view.get("related") or []:
        if not isinstance(item, dict):
            continue
        title = " ".join(str(item.get("title") or "").split())[:120]
        if not title:
            continue
        key = f"related:{title.casefold()}"
        if key in seen:
            continue
        seen.add(key)
        out.append(
            {
                "kind": "related",
                "key": key,
                "title": title,
                "gesture": "deeper",
                "piece": {"kind": "related", "ref": title, "text": title},
                "context": str(item.get("blurb") or "")[:300],
                "score": 0.0,
                "reason": "",
            }
        )
    for ghost in view.get("ghosts") or []:
        if not isinstance(ghost, dict):
            continue
        title = " ".join(str(ghost.get("title") or "").split())[:120]
        if not title:
            continue
        key = f"ghost:{title.casefold()}"
        if key in seen:
            continue
        seen.add(key)
        out.append(
            {
                "kind": "ghost",
                "key": key,
                "title": title,
                "gesture": "ghost",
                "ghost": {**ghost, "title": title},
                "context": str(ghost.get("relation") or "")[:120],
                "score": 0.0,
                "reason": "",
            }
        )
    return out


def _history_boost(candidate: dict[str, Any], history: list[dict[str, Any]] | None) -> float:
    key = candidate["key"]
    boost = 0.0
    for row in history or []:
        if not isinstance(row, dict):
            continue
        if row.get("offered_key") != key and row.get("key") != key:
            continue
        if row.get("clicked"):
            boost += 0.15
        else:
            boost -= 0.02
    return max(-0.2, min(0.3, boost))


def heuristic_rank(
    candidates: list[dict[str, Any]], history: list[dict[str, Any]] | None = None
) -> list[dict[str, Any]]:
    """A stable fallback when the fast model is unavailable: first concepts, then related/ghost."""
    ranked = []
    total = max(1, len(candidates))
    for index, candidate in enumerate(candidates):
        base = {"concept": 0.55, "related": 0.45, "ghost": 0.35}.get(candidate["kind"], 0.3)
        base += (total - index) / max(1, total) * 0.2
        ranked.append(
            {
                **candidate,
                "score": round(max(0.0, min(1.0, base + _history_boost(candidate, history))), 4),
                "reason": "fallback order",
            }
        )
    ranked.sort(key=lambda item: item["score"], reverse=True)
    return ranked[:_MAX_CANDIDATES]


def _history_text(history: list[dict[str, Any]] | None) -> str:
    rows = []
    for row in (history or [])[-20:]:
        if not isinstance(row, dict):
            continue
        state = "clicked" if row.get("clicked") else "offered"
        label = row.get("label") or row.get("offered_label") or row.get("offered_key") or row.get("key") or ""
        rows.append(f"- {state}: {label} ({row.get('offered_kind') or row.get('kind') or 'item'})")
    return "\n".join(rows) or "(no history yet)"


PREDICTOR_SYSTEM = """You rank the next clicks for one generated Explore view.
You are given the view's title and summary, the candidate concepts/related topics/ghosts it
offers, the person's preferences, and their recent offered/clicked history.
Return JSON only: {"candidates":[{"key":"<exact key from the list>","score":0.0,"reason":"<short reason>"}]}.
Rank only keys from the list, best first, at most 5. Prefer what helps this person now: what the
view leaves open, what they have not already clicked, and what fits their preferences. Do not
invent keys, titles, facts or URLs. A high score means the person is likely to click it next."""


class LLMPredictor:
    """The first predictor: Explore's fast model ranks the offered candidates."""

    def __init__(self, llm: Any = None) -> None:
        self._llm = llm

    def _client(self) -> Any:
        if self._llm is not None:
            return self._llm
        settings = get_settings()
        if settings.explore_fast_model:
            return get_explore_fast_llm()
        # Without a configured fast model, keep the deterministic fallback: no surprise model
        # call and no extra latency on a view that already has a writer.
        return None

    def predict(
        self,
        view: dict[str, Any],
        history: list[dict[str, Any]] | None = None,
        prefs: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        candidates = offered(view)
        if not candidates:
            return []
        fallback = heuristic_rank(candidates, history)
        by_key = {item["key"]: item for item in candidates}
        source = str(view.get("source") or "")[:_MAX_PROMPT_SOURCE]
        listed = "\n".join(f"- {item['key']} | {item['kind']} | {item['title']}" for item in candidates)
        user = (
            f"View: {view.get('title') or ''}\n"
            f"Summary: {view.get('summary') or ''}\n"
            f"Preferences: {json.dumps(prefs or {}, ensure_ascii=False)}\n"
            f"Recent history:\n{_history_text(history)}\n\n"
            f"Candidates:\n{listed}\n\n"
            f"View source (excerpt):\n<view>\n{source}\n</view>"
        )
        client = self._client()
        if client is None:
            return fallback
        try:
            raw = client.complete_json(PREDICTOR_SYSTEM, user)
        except Exception as exc:
            log.info("explore predictor failed; using fallback order: %s", exc)
            return fallback
        ranked: list[dict[str, Any]] = []
        seen: set[str] = set()
        rows = raw.get("candidates") if isinstance(raw, dict) else None
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict):
                continue
            key = str(row.get("key") or "").strip()
            if key not in by_key or key in seen:
                continue
            seen.add(key)
            try:
                score = float(row.get("score"))
            except (TypeError, ValueError):
                score = 0.5
            score = max(0.0, min(1.0, score + _history_boost(by_key[key], history)))
            ranked.append(
                {
                    **by_key[key],
                    "score": round(score, 4),
                    "reason": str(row.get("reason") or "")[:200],
                }
            )
        for item in fallback:
            if item["key"] in seen:
                continue
            seen.add(item["key"])
            ranked.append(item)
        ranked.sort(key=lambda item: item["score"], reverse=True)
        return ranked[:_MAX_CANDIDATES]


def get_predictor() -> Predictor:
    """The predictor the app uses today; swap this for a per-person model later."""
    return LLMPredictor()
