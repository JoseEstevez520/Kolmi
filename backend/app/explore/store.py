"""Explore sessions and views in Supabase, always scoped to one person."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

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
    "what_ifs",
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
        "what_ifs": row.get("what_ifs") or [],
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
        what_ifs: list[dict[str, Any]] | None = None,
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
            "what_ifs": list(what_ifs or []),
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
