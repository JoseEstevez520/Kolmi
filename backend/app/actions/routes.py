"""Routes: guided courses of topics, each with a theory and a practice page, a person's progress in
them and an opt-in leaderboard.

Every endpoint here is an action, so it takes its parameters from the query string (GET) or the
JSON body, never from the path.
"""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field

from ..auth import Context, forget_profile
from ..config import get_settings
from ..avatars import with_avatar
from .. import files as filelib
from .. import route_videos as rv
from .. import route_exercises
from .. import route_store as rs
from .registry import action


class RouteIdParams(BaseModel):
    route_id: int = Field(..., description="The Route's id, from list_routes.")


class PageIdParams(BaseModel):
    page_id: int = Field(..., description="The Route page's id, from get_route.")


class ExerciseParams(BaseModel):
    exercise: str = Field(
        ...,
        min_length=1,
        max_length=80,
        description="The exercise's key, as the lesson's prompt gives it, e.g. spring-boot/primer-proyecto.",
    )


class ResultParams(BaseModel):
    page_id: int
    exercise_id: str = Field(..., min_length=1, max_length=80)
    correct: bool
    used_assistant: bool = False


class LeaderboardParams(BaseModel):
    enabled: bool


def _load(ctx: Context):
    """The Route nodes this person sees: all but the courses generated for someone else. Without
    their Route, those pages are found by no one else either (`route_of` comes back empty)."""
    hidden = rs.others_courses(ctx.client, ctx.user_id)
    nodes = [n for n in rs.route_nodes(ctx.client) if n["id"] not in hidden]
    return nodes, {n["id"]: n for n in nodes}, rs.by_parent(nodes)


def _page_context(ctx: Context, page_id: int):
    """A page of a Route, its Route, the pages in order and this person's states. 404 if it is not
    a Route page."""
    nodes, by_id, kids = _load(ctx)
    page = by_id.get(page_id)
    if not page or page.get("route_kind") not in rs.PAGE_KINDS:
        raise HTTPException(404, "Page not found")
    route = rs.route_of(by_id, page_id)
    if not route:
        raise HTTPException(404, "Page not found")
    pages = rs.route_pages(kids, route["id"])
    done = rs.completed(ctx.client, ctx.user_id, [p["id"] for p in pages])
    states = rs.page_states(pages, set(done), unlock_all=get_settings().routes_unlock_all)
    return nodes, by_id, kids, page, route, pages, done, states


@action(
    name="list_routes",
    read_only=True,
    description="The Routes (guided courses) of the class, with this person's progress in each: pages done, the next one to open and when it was last worked on.",
    method="GET",
    path="/routes",
)
def list_routes(ctx: Context, params: None):
    nodes, _, kids = _load(ctx)
    routes = [n for n in nodes if n["route_kind"] == "route"]
    pages_by_route = {r["id"]: rs.route_pages(kids, r["id"]) for r in routes}
    all_ids = [p["id"] for pages in pages_by_route.values() for p in pages]
    done = rs.completed(ctx.client, ctx.user_id, all_ids)
    activity = rs.last_activity(ctx.client, ctx.user_id, all_ids, done)
    out = []
    for route in sorted(routes, key=lambda n: (n.get("position") or 0, n["id"])):
        route_pages = pages_by_route[route["id"]]
        states = rs.page_states(route_pages, set(done), unlock_all=get_settings().routes_unlock_all)
        pages = rs.main_path(route_pages)
        topics = [t for t in _topics(kids, route["id"]) if not t["_extra"]]
        finished = [(done[p["id"]], p["id"]) for p in pages if p["id"] in done]
        times = [activity[p["id"]] for p in route_pages if activity.get(p["id"])]
        out.append(
            {
                "id": route["id"],
                "title": route["title"],
                "description": route.get("description") or "",
                "topics": len(topics),
                "pages_total": len(pages),
                "pages_done": len(finished),
                "next_page_id": next((p["id"] for p in pages if states[p["id"]] == "open"), None),
                "last_page_id": max(finished)[1] if finished else None,
                "last_activity_at": max(times) if times else None,
            }
        )
    return {"routes": out}


def _topics(kids: dict[int | None, list[dict[str, Any]]], route_id: int):
    """The topics of a Route in order, each with its group's name and id, if it has one, and
    whether that group is extra."""
    for child in kids.get(route_id, []):
        if child.get("route_kind") == "group":
            for topic in kids.get(child["id"], []):
                if topic.get("route_kind") == "topic":
                    yield {**topic, "_group": child["title"], "_group_id": child["id"], "_extra": bool(child.get("extra"))}
        elif child.get("route_kind") == "topic":
            yield {**child, "_group": None, "_group_id": None, "_extra": False}


@action(
    name="get_route",
    read_only=True,
    description="One Route: its topics, in order, each with its theory and practice pages and whether each is locked, open or done for this person. A topic marked extra is optional: always open, outside the path and its progress.",
    params=RouteIdParams,
    method="GET",
    path="/route",
)
def get_route(ctx: Context, params: RouteIdParams):
    nodes, by_id, kids = _load(ctx)
    route = by_id.get(params.route_id)
    if not route or route.get("route_kind") != "route":
        raise HTTPException(404, "Route not found")
    pages = rs.route_pages(kids, route["id"])
    done = rs.completed(ctx.client, ctx.user_id, [p["id"] for p in pages])
    states = rs.page_states(pages, set(done), unlock_all=get_settings().routes_unlock_all)
    topic_rows = list(_topics(kids, route["id"]))
    groups = [c for c in kids.get(route["id"], []) if c.get("route_kind") == "group"]
    node_ids = [route["id"], *[g["id"] for g in groups], *[t["id"] for t in topic_rows]]
    videos = rv.videos_for_nodes(ctx.client, node_ids)
    topics = []
    for topic in topic_rows:
        topics.append(
            {
                "id": topic["id"],
                "title": topic["title"],
                "description": topic.get("description") or "",
                "group": topic["_group"],
                "group_id": topic["_group_id"],
                "extra": topic["_extra"],
                "pages": [
                    {
                        "id": p["id"],
                        "kind": p["route_kind"],
                        "title": p["title"],
                        "key": p.get("route_key") or "",
                        "state": states[p["id"]],
                        "minutes": None,
                    }
                    for p in rs.route_pages(kids, topic["id"])
                ],
            }
        )
    return {
        "id": route["id"],
        "title": route["title"],
        "description": route.get("description") or "",
        "groups": [{"id": g["id"], "title": g["title"], "extra": bool(g.get("extra"))} for g in groups],
        "topics": topics,
        "videos": videos,
    }


class AddRouteVideoParams(BaseModel):
    node_id: int = Field(..., description="The Route, group or topic the video belongs to.")
    file_id: int = Field(..., description="The stored video file, already uploaded to that node.")
    title: str | None = Field(None, max_length=200, description="Its title; the file name by default.")
    duration_seconds: float | None = Field(None, ge=0, description="How long it lasts, in seconds.")


@action(
    name="add_route_video",
    description="Place a stored video on a Route: the whole course, a group or a topic. Admin only. Upload the video to that node first with the files upload route.",
    params=AddRouteVideoParams,
    path="/route/videos/add",
    min_role="admin",
)
def add_route_video(ctx: Context, params: AddRouteVideoParams):
    with filelib.files_guard():
        nodes = (
            ctx.client.table("nodes")
            .select("id, route_kind")
            .eq("id", params.node_id)
            .limit(1)
            .execute()
            .data
        )
        if not nodes or nodes[0].get("route_kind") not in ("route", "group", "topic"):
            raise HTTPException(404, "There is no course, group or topic with that id")
        rows = (
            ctx.client.table("files")
            .select("id, node_id, name, mime, path")
            .eq("id", params.file_id)
            .limit(1)
            .execute()
            .data
        )
        if not rows:
            raise HTTPException(404, "File not found")
        file = rows[0]
        if file.get("node_id") != params.node_id:
            raise HTTPException(422, "The video must be attached to that node first")
        if filelib.kind_of(file["name"]) != "video":
            raise HTTPException(415, "Only a video can be placed on a course")
        return rv.add(
            ctx.client,
            node_id=params.node_id,
            file_id=params.file_id,
            title=params.title,
            duration_seconds=params.duration_seconds,
        )


@action(
    name="get_route_page",
    read_only=True,
    description="One page of a Route: its state, the exercises this person has done in it and the previous and next pages. A locked page is refused with 403.",
    params=PageIdParams,
    method="GET",
    path="/route/page",
)
def get_route_page(ctx: Context, params: PageIdParams):
    _, _, _, page, route, pages, _, states = _page_context(ctx, params.page_id)
    if states[page["id"]] == "locked":
        raise HTTPException(403, "This page is locked: finish the one before it first")
    prev, nxt = rs.neighbours(pages, page["id"])
    return {
        "id": page["id"],
        "route_id": route["id"],
        "topic_id": page.get("parent_id"),
        "kind": page["route_kind"],
        "title": page["title"],
        "key": page.get("route_key") or "",
        "state": states[page["id"]],
        # The page's text as data, read only now that the page is known to be open. None for a page
        # that is still a component of the app.
        "blocks": rs.page_blocks(ctx.client, page["id"]),
        "exercises": [
            {
                "exercise_id": r["exercise_id"],
                "solved": bool(r.get("solved_at")),
                "attempts": r["attempts"],
                "first_try": bool(r["first_try"]),
            }
            for r in rs.exercise_rows(ctx.client, ctx.user_id, page["id"])
        ],
        "prev_page_id": prev["id"] if prev else None,
        "next_page_id": nxt["id"] if nxt else None,
        "next_state": states[nxt["id"]] if nxt else None,
    }


@action(
    name="get_route_exercise",
    read_only=True,
    tool=True,
    mcp=True,
    description=(
        "The starter project of a long exercise of a Kolmi Route, to set up on the person's own "
        "computer: its statement and TODOs, how to set it up, how to know it is done, and every file "
        "with its path and content. Use it when someone asks to start an exercise from a Kolmi lesson. "
        "Write the files exactly as they come and let the person write the TODOs themselves."
    ),
    params=ExerciseParams,
    method="GET",
    path="/route/exercise",
)
def get_route_exercise(ctx: Context, params: ExerciseParams):
    found = route_exercises.load(ctx.client, params.exercise)
    if found is None:
        known = ", ".join(route_exercises.keys(ctx.client)) or "none"
        raise HTTPException(404, f"There is no exercise {params.exercise}. The exercises are: {known}.")
    return found


@action(
    name="post_route_result",
    description="Record an attempt at an exercise of a Route page. The browser says whether it was right; used_assistant is true if the person asked the assistant or revealed the solution while the exercise was open. A locked page is refused with 403.",
    params=ResultParams,
    path="/route/result",
)
def post_route_result(ctx: Context, params: ResultParams):
    _, _, _, page, _, _, _, states = _page_context(ctx, params.page_id)
    if states[page["id"]] == "locked":
        raise HTTPException(403, "This page is locked: finish the one before it first")
    result = rs.record_result(
        ctx.client, ctx.user_id, page["id"], params.exercise_id, params.correct, params.used_assistant
    )
    return {"ok": True, **result}


@action(
    name="complete_route_page",
    description="Mark a Route page as done and say which page opens next. Repeating it changes nothing. A locked page is refused with 403.",
    params=PageIdParams,
    path="/route/complete",
)
def complete_route_page(ctx: Context, params: PageIdParams):
    _, _, _, page, _, pages, _, states = _page_context(ctx, params.page_id)
    if states[page["id"]] == "locked":
        raise HTTPException(403, "This page is locked: finish the one before it first")
    rs.mark_done(ctx.client, ctx.user_id, page["id"])
    _, nxt = rs.neighbours(pages, page["id"])
    return {"page_id": page["id"], "state": "done", "next_page_id": nxt["id"] if nxt else None}


@action(
    name="set_leaderboard",
    description="Choose whether this person shows in the Routes leaderboards. Off by default.",
    params=LeaderboardParams,
    method="PUT",
    path="/profile/leaderboard",
)
def set_leaderboard(ctx: Context, params: LeaderboardParams):
    ctx.client.table("profiles").update({"leaderboard_enabled": params.enabled}).eq("id", ctx.user_id).execute()
    # The cached profile carries the setting: forget it so the next read shows the change.
    forget_profile(ctx.user_id)
    return {"enabled": params.enabled}


@action(
    name="get_route_leaderboard",
    read_only=True,
    description="The leaderboard of a Route: only people who chose to show in it, and only to someone who does too.",
    params=RouteIdParams,
    method="GET",
    path="/route/leaderboard",
)
def get_route_leaderboard(ctx: Context, params: RouteIdParams):
    nodes, by_id, kids = _load(ctx)
    route = by_id.get(params.route_id)
    if not route or route.get("route_kind") != "route":
        raise HTTPException(404, "Route not found")
    mine = bool((ctx.profile or {}).get("leaderboard_enabled"))
    if not mine:
        return {"enabled": False, "entries": []}
    # Filtered before anything is added up: those who didn't opt in never reach the arithmetic.
    people = (
        ctx.client.table("profiles")
        .select("id, name, avatar_path")
        .eq("leaderboard_enabled", True)
        .eq("status", "active")
        .execute()
        .data
    )
    page_ids = [p["id"] for p in rs.main_path(rs.route_pages(kids, route["id"]))]
    topics = [t for t in _topics(kids, route["id"]) if not t["_extra"]]
    topic_pages = {t["id"]: [p["id"] for p in rs.route_pages(kids, t["id"])] for t in topics}
    if not people or not page_ids:
        return {"enabled": True, "entries": []}
    user_ids = [p["id"] for p in people]
    progress = (
        ctx.client.table("route_page_progress")
        .select("user_id, page_id")
        .in_("user_id", user_ids)
        .in_("page_id", page_ids)
        .execute()
        .data
    )
    results = (
        ctx.client.table("route_exercise_results")
        .select("user_id, page_id, first_try, solved_at")
        .in_("user_id", user_ids)
        .in_("page_id", page_ids)
        .execute()
        .data
    )
    done_by: dict[str, set[int]] = {u: set() for u in user_ids}
    for r in progress:
        done_by[r["user_id"]].add(r["page_id"])
    solved: dict[str, int] = {u: 0 for u in user_ids}
    first: dict[str, int] = {u: 0 for u in user_ids}
    for r in results:
        if r.get("solved_at"):
            solved[r["user_id"]] += 1
            first[r["user_id"]] += 1 if r["first_try"] else 0
    entries = []
    for person in people:
        u = person["id"]
        shown = with_avatar(person)
        entries.append(
            {
                "user_id": u,
                "name": person["name"],
                "avatar_url": shown["avatar_url"],
                "topics_done": sum(1 for ids in topic_pages.values() if ids and set(ids) <= done_by[u]),
                "pages_done": len(done_by[u]),
                "first_try_count": first[u],
                "exercise_count": solved[u],
                "is_me": u == ctx.user_id,
            }
        )
    entries.sort(key=lambda e: (-e["topics_done"], -e["first_try_count"], e["name"].lower(), e["user_id"]))
    return {"enabled": True, "entries": entries}
