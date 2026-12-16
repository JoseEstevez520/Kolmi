"""Routes: the tree of a course, the order it is walked in and what a person has done in it.

A Route is a section (`route_kind = 'route'`) holding topics, optionally grouped. Each topic has
a theory page and a practice page. The pages are walked in tree order, and a page is open only
once the one before it is done: the server decides, never the browser.

A group whose `route_data` says `{"extra": true}` is off that path: its pages are always open, the
path goes on without them and they count for no progress.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Iterable

log = logging.getLogger(__name__)

PAGE_KINDS = ("theory", "practice")
NODE_COLUMNS = "id, parent_id, kind, title, description, route_kind, route_key, position"


def route_nodes(client) -> list[dict[str, Any]]:
    """Every Route node, read once and built into a tree in memory: there are few. Extra groups
    come marked `extra`."""
    nodes = (
        client.table("nodes")
        .select(NODE_COLUMNS)
        .not_.is_("route_kind", "null")
        .order("position")
        .execute()
        .data
    )
    extra = extra_groups(client)
    return [{**n, "extra": True} if n["id"] in extra else n for n in nodes]


def others_courses(client, user_id: str) -> set[int]:
    """The Routes the course generator made for someone else: a generated course is its author's.
    Empty before the course generator's migration is applied."""
    try:
        rows = (
            client.table("course_runs")
            .select("route_id")
            .neq("user_id", user_id)
            .not_.is_("route_id", "null")
            .execute()
            .data
        )
    except Exception as exc:  # no course_runs table yet: there are no generated courses either
        log.debug("could not read the course runs: %s", exc)
        return set()
    return {r["route_id"] for r in rows if r.get("route_id")}


def extra_groups(client) -> set[int]:
    """The groups marked as extra. Only groups are asked for their `route_data`: a page's holds
    its whole text."""
    rows = client.table("nodes").select("id, route_data").eq("route_kind", "group").execute().data
    return {r["id"] for r in rows if isinstance(r.get("route_data"), dict) and r["route_data"].get("extra") is True}


def by_parent(nodes: Iterable[dict[str, Any]]) -> dict[int | None, list[dict[str, Any]]]:
    """The children of each node, in the order they are shown (position, then id)."""
    kids: dict[int | None, list[dict[str, Any]]] = defaultdict(list)
    for node in nodes:
        kids[node.get("parent_id")].append(node)
    for siblings in kids.values():
        siblings.sort(key=lambda n: (n.get("position") or 0, n["id"]))
    return kids


def route_pages(kids: dict[int | None, list[dict[str, Any]]], route_id: int) -> list[dict[str, Any]]:
    """The pages of a Route in tree order, depth first. Those under an extra group come marked
    `extra`."""
    out: list[dict[str, Any]] = []

    def walk(node_id: int, extra: bool) -> None:
        for child in kids.get(node_id, []):
            if child.get("kind") == "page" and child.get("route_kind") in PAGE_KINDS:
                out.append({**child, "extra": True} if extra else child)
            else:
                walk(child["id"], extra or bool(child.get("extra")))

    walk(route_id, False)
    return out


def main_path(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The pages that are walked one after another and count as progress."""
    return [p for p in pages if not p.get("extra")]


def neighbours(pages: list[dict[str, Any]], page_id: int) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """The page before and the page after one, without crossing between the path and the extras."""
    extra = next(bool(p.get("extra")) for p in pages if p["id"] == page_id)
    side = [p for p in pages if bool(p.get("extra")) == extra]
    at = next(i for i, p in enumerate(side) if p["id"] == page_id)
    return (side[at - 1] if at > 0 else None, side[at + 1] if at + 1 < len(side) else None)


def page_states(pages: list[dict[str, Any]], done: set[int], unlock_all: bool = False) -> dict[int, str]:
    """locked, open or done for each page. The first page is open; every other one opens when the
    one before it is done. Extra pages are never locked, and the path is walked as if they were
    not there. When unlock_all is True, every page on the path is open unless already done."""
    states: dict[int, str] = {}
    previous_done = True
    for page in pages:
        if unlock_all or page.get("extra"):
            states[page["id"]] = "done" if page["id"] in done else "open"
        elif page["id"] in done:
            states[page["id"]] = "done"
            previous_done = True
        elif previous_done:
            states[page["id"]] = "open"
            previous_done = False
        else:
            states[page["id"]] = "locked"
    return states


def route_of(by_id: dict[int, dict[str, Any]], node_id: int) -> dict[str, Any] | None:
    """The Route a node belongs to, climbing the tree."""
    seen = set()
    node = by_id.get(node_id)
    while node and node["id"] not in seen:
        if node.get("route_kind") == "route":
            return node
        seen.add(node["id"])
        node = by_id.get(node.get("parent_id")) if node.get("parent_id") else None
    return None


def completed(client, user_id: str, page_ids: list[int]) -> dict[int, str]:
    """The pages a person has done and when: {page_id: completed_at}."""
    if not page_ids:
        return {}
    rows = (
        client.table("route_page_progress")
        .select("page_id, completed_at")
        .eq("user_id", user_id)
        .in_("page_id", page_ids)
        .execute()
        .data
    )
    return {r["page_id"]: r.get("completed_at") or "" for r in rows}


def last_activity(
    client, user_id: str, page_ids: list[int], done: dict[int, str] | None = None
) -> dict[int, str]:
    """When this person last worked on each page: the latest page completion or solved exercise."""
    activity = {
        page_id: when
        for page_id, when in (completed(client, user_id, page_ids) if done is None else done).items()
        if when
    }
    if not page_ids:
        return activity
    rows = (
        client.table("route_exercise_results")
        .select("page_id, solved_at")
        .eq("user_id", user_id)
        .in_("page_id", page_ids)
        .execute()
        .data
    )
    for row in rows:
        solved_at = row.get("solved_at")
        if solved_at:
            page_id = row["page_id"]
            activity[page_id] = max(activity.get(page_id, ""), solved_at)
    return activity


def exercise_rows(client, user_id: str, page_id: int) -> list[dict[str, Any]]:
    return (
        client.table("route_exercise_results")
        .select("exercise_id, attempts, first_try, used_assistant, solved_at")
        .eq("user_id", user_id)
        .eq("page_id", page_id)
        .execute()
        .data
    )


def record_result(
    client, user_id: str, page_id: int, exercise_id: str, correct: bool, used_assistant: bool
) -> dict[str, Any]:
    """Count an attempt. It is first-try only when it is the first attempt, is right and was made
    without the assistant; a solved exercise stays solved."""
    rows = (
        client.table("route_exercise_results")
        .select("*")
        .eq("user_id", user_id)
        .eq("page_id", page_id)
        .eq("exercise_id", exercise_id)
        .limit(1)
        .execute()
        .data
    )
    before = rows[0] if rows else None
    attempts = (before["attempts"] if before else 0) + 1
    solved = bool(before and before.get("solved_at")) or correct
    first_try = bool(before and before.get("first_try")) or (
        attempts == 1 and correct and not used_assistant
    )
    row = {
        "user_id": user_id,
        "page_id": page_id,
        "exercise_id": exercise_id,
        "attempts": attempts,
        "first_try": first_try,
        "used_assistant": bool(before and before.get("used_assistant")) or used_assistant,
    }
    if solved and not (before and before.get("solved_at")):
        row["solved_at"] = datetime.now(timezone.utc).isoformat()
    client.table("route_exercise_results").upsert(row, on_conflict="user_id,page_id,exercise_id").execute()
    return {"attempts": attempts, "solved": solved, "first_try": first_try}


def mark_done(client, user_id: str, page_id: int) -> None:
    """Idempotent: a page done stays done, with its first date."""
    already = (
        client.table("route_page_progress")
        .select("page_id")
        .eq("user_id", user_id)
        .eq("page_id", page_id)
        .limit(1)
        .execute()
        .data
    )
    if not already:
        client.table("route_page_progress").insert({"user_id": user_id, "page_id": page_id}).execute()


def page_blocks(client, page_id: int) -> list[dict[str, Any]] | None:
    """The blocks of a page written as data, or None. It is read apart from the tree so that the
    text of a page never travels with the list of them."""
    rows = client.table("nodes").select("route_data").eq("id", page_id).limit(1).execute().data
    data = rows[0]["route_data"] if rows else None
    return data.get("blocks") if isinstance(data, dict) else None
