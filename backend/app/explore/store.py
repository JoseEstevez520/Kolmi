"""Explore sessions and views in Supabase, always scoped to one person."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any
from uuid import uuid4

log = logging.getLogger(__name__)

VIEW_FIELDS = (
    "id",
    "session_id",
    "parent_id",
    "edge",
    "title",
    "icon",
    "region",
    "summary",
    "source",
    "sources",
    "related",
    "ghosts",
    "known",
    "position",
    "embedding",
    "ask",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def merge_prefs(current: dict[str, Any] | None, partial: dict[str, Any] | None) -> dict[str, Any]:
    """A partial preference update, merged recursively into the current values."""
    merged = dict(current or {})
    for key, value in (partial or {}).items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = merge_prefs(merged[key], value)
        else:
            merged[key] = value
    return merged


def session_to_web(row: dict[str, Any]) -> dict[str, Any]:
    """The Session shape the web contract uses."""
    return {
        "id": row.get("id"),
        "topic": row.get("topic") or "",
        "regions": row.get("regions") or [],
        "prefs": row.get("prefs") or {},
        "trail": row.get("trail") or [],
        "links": row.get("links") or [],
        "created_at": row.get("created_at"),
    }


def view_to_web(row: dict[str, Any]) -> dict[str, Any]:
    """The View shape the web contract uses."""
    related = [
        {**item, "blurb": item.get("blurb") or ""}
        for item in (row.get("related") or [])
        if isinstance(item, dict)
    ]
    return {
        "id": row.get("id"),
        "session_id": row.get("session_id"),
        "parent_id": row.get("parent_id"),
        "edge": row.get("edge") or "start",
        "title": row.get("title") or "",
        "icon": row.get("icon") or "",
        "region": row.get("region") or "",
        "summary": row.get("summary") or "",
        "source": row.get("source") or "",
        "sources": row.get("sources") or [],
        "related": related,
        "ghosts": row.get("ghosts") or [],
        "known": bool(row.get("known")),
        "position": row.get("position"),
        "ask": row.get("ask") or None,
    }


class ExploreStore:
    """One person's Explore data. Every query touches only their own rows."""

    def __init__(self, client, user_id: str) -> None:
        self.client = client
        self.user_id = user_id

    # -- preferences ------------------------------------------------------------------------

    def get_prefs(self) -> dict[str, Any]:
        rows = (
            self.client.table("explore_prefs")
            .select("prefs")
            .eq("user_id", self.user_id)
            .limit(1)
            .execute()
            .data
        )
        return dict((rows[0].get("prefs") or {}) if rows else {})

    def has_prefs(self) -> bool:
        rows = (
            self.client.table("explore_prefs")
            .select("prefs")
            .eq("user_id", self.user_id)
            .limit(1)
            .execute()
            .data
        )
        return bool(rows)

    def save_prefs(self, prefs: dict[str, Any]) -> dict[str, Any]:
        rows = (
            self.client.table("explore_prefs")
            .select("prefs")
            .eq("user_id", self.user_id)
            .limit(1)
            .execute()
            .data
        )
        fields = {"prefs": prefs, "updated_at": _now()}
        if rows:
            self.client.table("explore_prefs").update(fields).eq("user_id", self.user_id).execute()
        else:
            self.client.table("explore_prefs").insert({"user_id": self.user_id, **fields}).execute()
        return prefs

    # -- sessions ---------------------------------------------------------------------------

    def list_sessions(self) -> list[dict[str, Any]]:
        rows = (
            self.client.table("explore_sessions")
            .select("*")
            .eq("user_id", self.user_id)
            .order("created_at", desc=True)
            .execute()
            .data
        )
        rows = sorted(rows, key=lambda row: str(row.get("created_at") or ""), reverse=True)
        ids = [row["id"] for row in rows]
        counts: dict[str, int] = {}
        if ids:
            views = (
                self.client.table("explore_views")
                .select("session_id")
                .in_("session_id", ids)
                .execute()
                .data
            )
            for view in views:
                counts[view["session_id"]] = counts.get(view["session_id"], 0) + 1
        return [
            {
                "id": row["id"],
                "topic": row.get("topic") or "",
                "created_at": row.get("created_at"),
                "views": counts[row["id"]],
            }
            for row in rows
            if counts.get(row["id"], 0) > 0
        ]

    def get_session(self, session_id: str) -> dict[str, Any] | None:
        rows = (
            self.client.table("explore_sessions")
            .select("*")
            .eq("id", session_id)
            .eq("user_id", self.user_id)
            .limit(1)
            .execute()
            .data
        )
        return rows[0] if rows else None

    def create_session(
        self,
        *,
        topic: str,
        prefs: dict[str, Any] | None = None,
        regions: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        now = _now()
        row = {
            "id": str(uuid4()),
            "user_id": self.user_id,
            "topic": topic,
            "regions": list(regions or []),
            "prefs": dict(prefs or {}),
            "trail": [],
            "links": [],
            "asks": {"asks_shown": 0, "asks_answered": 0},
            "signals": {},
            "cost_usd": 0,
            "created_at": now,
            "updated_at": now,
        }
        return self.client.table("explore_sessions").insert(row).execute().data[0]

    def update_session(self, session_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
        rows = (
            self.client.table("explore_sessions")
            .update({**fields, "updated_at": _now()})
            .eq("id", session_id)
            .eq("user_id", self.user_id)
            .execute()
            .data
        )
        return rows[0] if rows else None

    def _rpc_value(self, name: str, params: dict[str, Any]) -> Any:
        data = self.client.rpc(name, params).execute().data
        if isinstance(data, list):
            return data[0] if data else None
        return data

    def reserve_cost(self, session_id: str, amount: float, budget: float) -> bool:
        """Atomically reserve `amount` of the session budget; false when it no longer fits."""
        value = self._rpc_value(
            "explore_reserve_cost",
            {
                "p_session": session_id,
                "p_user": self.user_id,
                "p_amount": float(amount),
                "p_budget": float(budget),
            },
        )
        return bool(value)

    def adjust_cost(self, session_id: str, delta: float) -> float | None:
        """Reconcile a reservation with the amount Monid actually billed."""
        value = self._rpc_value(
            "explore_adjust_cost",
            {
                "p_session": session_id,
                "p_user": self.user_id,
                "p_delta": float(delta),
            },
        )
        if value is None:
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def append_trail(self, session_id: str, view_id: str) -> dict[str, Any] | None:
        session = self.get_session(session_id)
        if session is None:
            return None
        trail = list(session.get("trail") or [])
        if not trail or trail[-1] != view_id:
            trail.append(view_id)
        return self.update_session(session_id, {"trail": trail}) or {**session, "trail": trail}

    def append_link(self, session_id: str, link: dict[str, Any]) -> dict[str, Any] | None:
        session = self.get_session(session_id)
        if session is None:
            return None
        links = list(session.get("links") or [])
        links.append(link)
        return self.update_session(session_id, {"links": links}) or {**session, "links": links}

    def delete_session(self, session_id: str) -> bool:
        session = self.get_session(session_id)
        if session is None:
            return False
        try:
            self.client.table("explore_clicks").delete().eq("session_id", session_id).execute()
        except Exception as exc:
            log.debug("explore_clicks not available while deleting a session: %s", exc)
        self.client.table("explore_views").delete().eq("session_id", session_id).execute()
        rows = (
            self.client.table("explore_sessions")
            .delete()
            .eq("id", session_id)
            .eq("user_id", self.user_id)
            .execute()
            .data
        )
        return bool(rows)

    # -- prediction log ---------------------------------------------------------------------

    def record_offerings(
        self, session_id: str, view_id: str, candidates: list[dict[str, Any]]
    ) -> int:
        """Log what a view offered, best ranked first. Works without the migration applied."""
        if not candidates:
            return 0
        try:
            existing = (
                self.client.table("explore_clicks")
                .select("offered_key")
                .eq("session_id", session_id)
                .eq("view_id", view_id)
                .execute()
                .data
            )
            seen = {str(row.get("offered_key") or "") for row in existing}
            rows: list[dict[str, Any]] = []
            for rank, item in enumerate(candidates):
                key = str(item.get("key") or "").strip()
                if not key or key in seen:
                    continue
                seen.add(key)
                rows.append(
                    {
                        "user_id": self.user_id,
                        "session_id": session_id,
                        "view_id": view_id,
                        "offered_key": key,
                        "offered_kind": str(item.get("kind") or "concept")[:40],
                        "offered_label": str(item.get("title") or item.get("label") or key)[:200],
                        "rank": rank,
                        "score": float(item.get("score") or 0.0),
                        "reason": str(item.get("reason") or "")[:200],
                        "source": str(item.get("source") or "predictor")[:40],
                        "clicked": False,
                        "created_at": _now(),
                    }
                )
            if rows:
                self.client.table("explore_clicks").insert(rows).execute()
            log.info(
                "explore predict session_id=%s view_id=%s offered=%d",
                session_id,
                view_id,
                len(rows),
            )
            return len(rows)
        except Exception as exc:
            log.warning("couldn't record Explore offerings (is the migration applied?): %s", exc)
            return 0

    def record_click(
        self,
        session_id: str,
        view_id: str,
        key: str,
        *,
        kind: str = "",
        label: str = "",
    ) -> dict[str, Any]:
        """Mark an offered item clicked (or add an unoffered click), then return the hit rate."""
        clean_key = str(key or "").strip()[:240]
        if not clean_key:
            return self.click_stats()
        now = _now()
        try:
            rows = (
                self.client.table("explore_clicks")
                .select("*")
                .eq("user_id", self.user_id)
                .eq("session_id", session_id)
                .eq("view_id", view_id)
                .eq("offered_key", clean_key)
                .limit(1)
                .execute()
                .data
            )
            if rows:
                self.client.table("explore_clicks").update(
                    {"clicked": True, "clicked_at": now}
                ).eq("id", rows[0].get("id")).execute()
            else:
                self.client.table("explore_clicks").insert(
                    {
                        "user_id": self.user_id,
                        "session_id": session_id,
                        "view_id": view_id,
                        "offered_key": clean_key,
                        "offered_kind": str(kind or "click")[:40],
                        "offered_label": str(label or clean_key)[:200],
                        "rank": 0,
                        "score": 0.0,
                        "reason": "",
                        "source": "click",
                        "clicked": True,
                        "clicked_at": now,
                        "created_at": now,
                    }
                ).execute()
        except Exception as exc:
            log.warning("couldn't record an Explore click (is the migration applied?): %s", exc)
            return self.click_stats()
        stats = self.click_stats()
        log.info(
            "explore predict session_id=%s clicked=%s offered=%d hit_rate=%.3f",
            session_id,
            clean_key,
            stats.get("offered", 0),
            stats.get("hit_rate", 0.0),
        )
        return stats

    def click_stats(self, session_id: str | None = None) -> dict[str, Any]:
        """Offered, clicked and hit rate for this person (or one of their sessions)."""
        try:
            query = (
                self.client.table("explore_clicks")
                .select("offered_key, clicked")
                .eq("user_id", self.user_id)
            )
            if session_id:
                query = query.eq("session_id", session_id)
            rows = query.execute().data
        except Exception as exc:
            log.debug("explore_clicks not available for stats: %s", exc)
            return {"offered": 0, "clicked": 0, "hit_rate": 0.0}
        offered = len(rows)
        clicked = sum(1 for row in rows if row.get("clicked"))
        return {
            "offered": offered,
            "clicked": clicked,
            "hit_rate": round(clicked / offered, 4) if offered else 0.0,
        }

    def click_history(self, limit: int = 20) -> list[dict[str, Any]]:
        """Recent offered/clicked rows for the predictor, newest first; empty if not migrated."""
        try:
            rows = (
                self.client.table("explore_clicks")
                .select("*")
                .eq("user_id", self.user_id)
                .order("created_at", desc=True)
                .limit(max(1, min(int(limit), 100)))
                .execute()
                .data
            )
        except Exception as exc:
            log.debug("explore_clicks not available for history: %s", exc)
            return []
        return sorted(rows, key=lambda row: str(row.get("created_at") or ""), reverse=True)[
            : max(1, min(int(limit), 100))
        ]

    # -- views ------------------------------------------------------------------------------

    def views_for(self, session_id: str) -> list[dict[str, Any]]:
        if self.get_session(session_id) is None:
            return []
        rows = (
            self.client.table("explore_views")
            .select("*")
            .eq("session_id", session_id)
            .order("created_at")
            .execute()
            .data
        )
        return sorted(rows, key=lambda row: str(row.get("created_at") or ""))

    def get_view(self, view_id: str) -> dict[str, Any] | None:
        rows = (
            self.client.table("explore_views")
            .select("*")
            .eq("id", view_id)
            .limit(1)
            .execute()
            .data
        )
        if not rows:
            return None
        row = rows[0]
        if self.get_session(row.get("session_id")) is None:
            return None
        return row

    def create_view(
        self,
        session_id: str,
        *,
        view_id: str | None = None,
        parent_id: str | None = None,
        edge: str = "start",
        title: str = "",
        icon: str = "",
        region: str = "",
        summary: str = "",
        source: str = "",
        sources: list[dict[str, Any]] | None = None,
        related: list[dict[str, Any]] | None = None,
        ghosts: list[dict[str, Any]] | None = None,
        known: bool = False,
        position: dict[str, Any] | None = None,
        ask: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if self.get_session(session_id) is None:
            raise ValueError("explore session not found")
        row = {
            "id": view_id or str(uuid4()),
            "session_id": session_id,
            "parent_id": parent_id,
            "edge": edge,
            "title": title,
            "icon": icon,
            "region": region,
            "summary": summary,
            "source": source,
            "sources": list(sources or []),
            "related": list(related or []),
            "ghosts": list(ghosts or []),
            "known": bool(known),
            "position": position,
            "ask": ask,
            "created_at": _now(),
        }
        return self.client.table("explore_views").insert(row).execute().data[0]

    def update_view(self, view_id: str, fields: dict[str, Any]) -> dict[str, Any] | None:
        existing = self.get_view(view_id)
        if existing is None:
            return None
        allowed = {key: value for key, value in fields.items() if key in VIEW_FIELDS and key not in ("id", "session_id")}
        rows = (
            self.client.table("explore_views")
            .update(allowed)
            .eq("id", view_id)
            .execute()
            .data
        )
        if rows:
            return rows[0]
        return {**existing, **allowed}
