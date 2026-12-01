"""The long exercises of a Route: a starter project the person's own AI writes on their computer.

Each one is kept in the database, on its Route's node (`route_data.exercises`): its statement, how to
set it up and how to know it is done, and the project's files. They are put there by the seed from
the course folder, so a lesson and its project change together and none of it is in the app.
"""

from __future__ import annotations

from typing import Any


def _all(client) -> dict[str, dict[str, Any]]:
    rows = client.table("nodes").select("route_data").eq("route_kind", "route").execute().data
    found: dict[str, dict[str, Any]] = {}
    for row in rows:
        data = row.get("route_data")
        if isinstance(data, dict) and isinstance(data.get("exercises"), dict):
            found.update(data["exercises"])
    return found


def keys(client) -> list[str]:
    return sorted(_all(client))


def load(client, key: str) -> dict[str, Any] | None:
    """One exercise with its files, or None. The key is only looked up, never made into a path."""
    found = _all(client).get(key)
    return None if found is None else {"exercise": key, **found}
