"""Videos on a Route's nodes: the whole course, a group or a topic.

The bytes live in the `files` bucket and the `files` table, like every uploaded file. This small
table links each video file to the node it belongs to, with its order and its duration; the
migration is `supabase/migrations/20261216150000_route_videos.sql`.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

from fastapi import HTTPException
from postgrest.exceptions import APIError

from . import files as filelib

COLUMNS = "id, node_id, file_id, title, duration_seconds, position, created_at"
NOT_SET_UP = "Course videos are not set up on this server yet: the route videos migration hasn't been applied"


@contextmanager
def route_videos_guard() -> Iterator[None]:
    """Turn a missing table into a clear 503, like `files_guard`."""
    try:
        yield
    except APIError as exc:
        if filelib.is_missing(exc):
            raise HTTPException(503, NOT_SET_UP) from exc
        raise


def _file_rows(client, file_ids: list[int]) -> dict[int, dict[str, Any]]:
    if not file_ids:
        return {}
    try:
        rows = (
            client.table("files")
            .select("id, name, size, mime, node_id")
            .in_("id", list(file_ids))
            .execute()
            .data
        )
    except APIError as exc:
        if filelib.is_missing(exc):
            return {}
        raise
    return {row["id"]: row for row in rows}


def _shape(row: dict[str, Any], file: dict[str, Any] | None = None) -> dict[str, Any]:
    file = file or {}
    return {
        "id": row["id"],
        "node_id": row.get("node_id"),
        "file_id": row["file_id"],
        "name": file.get("name", ""),
        "title": row.get("title") or file.get("name", ""),
        "size": file.get("size", 0),
        "mime": file.get("mime", ""),
        "duration_seconds": row.get("duration_seconds"),
        "position": row.get("position", 0),
        "created_at": row.get("created_at"),
    }


def videos_for_nodes(client, node_ids: list[int]) -> dict[int, list[dict[str, Any]]]:
    """Every node's videos, in their order, keyed by node id; none until the migration is applied."""
    if not node_ids:
        return {}
    try:
        rows = (
            client.table("route_videos")
            .select(COLUMNS)
            .in_("node_id", list(node_ids))
            .execute()
            .data
        )
    except APIError as exc:
        if filelib.is_missing(exc):
            return {}
        raise
    if not rows:
        return {}
    files = _file_rows(client, list({row["file_id"] for row in rows}))
    out: dict[int, list[dict[str, Any]]] = {}
    for row in sorted(rows, key=lambda r: (r.get("position") or 0, r.get("id") or 0)):
        out.setdefault(row["node_id"], []).append(_shape(row, files.get(row["file_id"])))
    return out


def add(client, *, node_id: int, file_id: int, title: str | None = None, duration_seconds: float | None = None) -> dict[str, Any]:
    """Place a stored video on a Route node, at the end of its videos."""
    with route_videos_guard():
        rows = (
            client.table("route_videos")
            .select("position")
            .eq("node_id", node_id)
            .execute()
            .data
        )
        position = max((row.get("position") or 0 for row in rows), default=-1) + 1
        saved = (
            client.table("route_videos")
            .insert(
                {
                    "node_id": node_id,
                    "file_id": file_id,
                    "title": title or None,
                    "duration_seconds": duration_seconds,
                    "position": position,
                }
            )
            .execute()
            .data[0]
        )
    files = _file_rows(client, [file_id])
    return _shape({**saved, "position": saved.get("position", position), "title": saved.get("title") or title}, files.get(file_id))
