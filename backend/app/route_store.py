"""Routes: the tree of a course, the order it is walked in and what a person has done in it.

A Route is a section (`route_kind = 'route'`) holding topics, optionally grouped. Each topic has
a theory page and a practice page. The pages are walked in tree order, and a page is open only
once the one before it is done: the server decides, never the browser.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Iterable

PAGE_KINDS = ("theory", "practice")
NODE_COLUMNS = "id, parent_id, kind, title, description, route_kind, route_key, position"


def route_nodes(client) -> list[dict[str, Any]]:
    """Every Route node, in one read: there are few, and the tree is built in memory."""
    return (
        client.table("nodes")
        .select(NODE_COLUMNS)
        .not_.is_("route_kind", "null")
        .order("position")
        .execute()
        .data
    )


def by_parent(nodes: Iterable[dict[str, Any]]) -> dict[int | None, list[dict[str, Any]]]:
    """The children of each node, in the order they are shown (position, then id)."""
    kids: dict[int | None, list[dict[str, Any]]] = defaultdict(list)
    for node in nodes:
        kids[node.get("parent_id")].append(node)
    for siblings in kids.values():
        siblings.sort(key=lambda n: (n.get("position") or 0, n["id"]))
    return kids


def route_pages(kids: dict[int | None, list[dict[str, Any]]], route_id: int) -> list[dict[str, Any]]:
    """The pages of a Route in the order they are walked: its tree, depth first."""
    out: list[dict[str, Any]] = []

    def walk(node_id: int) -> None:
        for child in kids.get(node_id, []):
            if child.get("kind") == "page" and child.get("route_kind") in PAGE_KINDS:
                out.append(child)
            else:
                walk(child["id"])

    walk(route_id)
    return out


def page_states(pages: list[dict[str, Any]], done: set[int]) -> dict[int, str]:
    """locked, open or done for each page. The first page is open; every other one opens when the
    one before it is done."""
    states: dict[int, str] = {}
    previous_done = True
    for page in pages:
        if page["id"] in done:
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
