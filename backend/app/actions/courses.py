"""The course generator: a student says what they want to study and four agents make it a Route.

`create_course` starts the chain in a thread and answers at once with the run; `get_course_run`
is how the screen follows it, stage by stage. A generated course is its author's: the Routes
list shows it only to them.
"""

from __future__ import annotations

import threading
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel, Field

from ..agents.client import COURSE_AGENTS, get_course_llm
from ..auth import Context
from ..courses import Agents, CourseSettings, run_course
from ..courses.store import SupabaseCourseStore
from .registry import action, has_role

# A run older than this that still says it is running died with its server: it no longer
# stops a new one.
STALE_MINUTES = 30
RUN_COLUMNS = "id, user_id, status, stage, request, settings, stages, route_id, error, started_at, finished_at"


class CreateCourseParams(BaseModel):
    request: str = Field(
        "",
        max_length=4000,
        description="What the student wants, in their own words, passed on as it is. May be empty.",
    )
    settings: CourseSettings = Field(
        default_factory=CourseSettings,
        description="The settings the student chose; each one left null is for the agents to decide.",
    )


class RunParams(BaseModel):
    run_id: int | None = Field(
        None, description="The run, from create_course. Left out, the person's own course still being made, if any."
    )


def agents() -> Agents:
    return Agents(**{name: get_course_llm(name) for name in COURSE_AGENTS})


def start_course(client, **kwargs: Any) -> None:
    """Run the chain in the background, as write_page does with a page."""
    threading.Thread(
        target=lambda: run_course(SupabaseCourseStore(client), agents(), **kwargs), daemon=True
    ).start()


def _fresh(row: dict[str, Any]) -> bool:
    started = row.get("started_at")
    if not started:
        return True
    when = datetime.fromisoformat(str(started).replace("Z", "+00:00"))
    return datetime.now(UTC) - when < timedelta(minutes=STALE_MINUTES)


@action(
    name="create_course",
    description=(
        "Make a short course (a Route) for the person from what they ask for and the class's notes. "
        "Pass their words as they are in `request`; leave each setting null for Kolmi to decide. "
        "It runs in the background (a few minutes) and answers at once with the run's id; "
        "get_course_run follows it. One at a time per person: a second one while the first is "
        "being made is refused with 409."
    ),
    params=CreateCourseParams,
    path="/course/create",
    tool=True,
    mcp=True,
)
def create_course(ctx: Context, params: CreateCourseParams):
    running = (
        ctx.client.table("course_runs")
        .select("id, started_at")
        .eq("user_id", ctx.user_id)
        .eq("status", "running")
        .execute()
        .data
    )
    if any(_fresh(r) for r in running):
        raise HTTPException(409, "A course is already being made for you: wait for it to finish")
    row = (
        ctx.client.table("course_runs")
        .insert(
            {
                "user_id": ctx.user_id,
                "request": params.request,
                "settings": params.settings.model_dump(),
                "status": "running",
                "stage": "config",
            }
        )
        .execute()
        .data[0]
    )
    start_course(
        ctx.client, run_id=row["id"], user_id=ctx.user_id, request=params.request, settings=params.settings
    )
    return {"run_id": row["id"], "status": "running"}


def run_view(row: dict[str, Any], *, debug: bool = False) -> dict[str, Any]:
    """What the screen shows of a run: the settings (and which ones the agents filled in), the
    steps and how each is going, and the course when it is ready."""
    stages = row.get("stages") or {}
    config = stages.get("config") or {}
    plan = stages.get("plan") or {}
    saved = stages.get("saved") or {}
    review = stages.get("review") or {}
    screens = stages.get("screens") or [{"title": s.get("title"), "status": "waiting"} for s in plan.get("steps") or []]
    view = {
        "id": row["id"],
        "status": row["status"],
        "stage": row.get("stage") or "config",
        "request": row.get("request") or "",
        "settings": config.get("settings") or row.get("settings") or {},
        "filled": config.get("filled") or [],
        "title": plan.get("title") or config.get("title") or "",
        "steps": [{"title": s.get("title") or "", "status": s.get("status") or "waiting", "redone": bool(s.get("note"))} for s in screens],
        "sent_back": len(review.get("redo") or []),
        "route_id": row.get("route_id"),
        "first_page_id": saved.get("first_page_id"),
        "error": row.get("error"),
    }
    if debug:
        view["stages"] = stages
    return view


@action(
    name="get_course_run",
    read_only=True,
    tool=True,
    mcp=True,
    description="How a course being made is going: its stage, the settings, the steps and, once done, the Route. Without a run_id, the person's own course still being made (404 if there is none). Only the person who asked for it (or an admin) sees it; an admin also gets each stage's output.",
    params=RunParams,
    method="GET",
    path="/course/run",
)
def get_course_run(ctx: Context, params: RunParams):
    if params.run_id is None:
        # Coming back to the screen: the course this person left being made.
        running = (
            ctx.client.table("course_runs")
            .select(RUN_COLUMNS)
            .eq("user_id", ctx.user_id)
            .eq("status", "running")
            .order("id", desc=True)
            .execute()
            .data
        )
        rows = [r for r in running if _fresh(r)][:1]
    else:
        rows = ctx.client.table("course_runs").select(RUN_COLUMNS).eq("id", params.run_id).limit(1).execute().data
    admin = has_role(ctx, "admin")
    if not rows or (rows[0]["user_id"] != ctx.user_id and not admin):
        raise HTTPException(404, "There is no such course run")
    return run_view(rows[0], debug=admin)
