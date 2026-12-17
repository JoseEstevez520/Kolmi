"""Lesson videos: plan one from a page, render it, follow it.

Three actions, and none of them publishes: the MP4 is left in a private bucket for an admin to look
at. Planning is one model call (with corrections) and answers at once; rendering is the video
worker's job (`python -m app.video.worker`, its own container: it needs a browser and FFmpeg),
so `render_educational_video` only queues it and `get_video_job` follows it.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field, ValidationError

from ..agents.client import get_llm
from ..agents.video import PlanFailed, plan_video
from ..auth import Context
from ..video import jobs
from .registry import action

MAX_PAGE_CHARS = 50000


class PlanVideoParams(BaseModel):
    node_id: int = Field(..., description="ID of the page whose material the video should explain.")
    instruction: str = Field("", max_length=1000, description="Optional teaching goal or emphasis for the video.")
    subject: Literal["general", "educational", "programming", "maths"] = Field(
        "general",
        description="The page's subject: `programming` adds array transforms; `maths` adds equations and plots; `educational` and `general` use the base pieces.",
    )


class JobParams(BaseModel):
    job_id: int = Field(..., description="The video job, from plan_educational_video.")


@action(
    name="plan_educational_video",
    description=(
        "Draft a narrated lesson video from a course page: the model writes the narration and what is "
        "drawn as an OpenUI Lang plan, checked against the video catalogue (corrected up to twice). "
        "Returns a job in `planned` with the plan; nothing is spoken or rendered yet (render_educational_video "
        "does that). Costs one to three model calls. Admin only."
    ),
    params=PlanVideoParams,
    min_role="admin",
    tool=True,
    mcp=True,
)
def plan_educational_video(ctx: Context, params: PlanVideoParams):
    rows = ctx.client.table("nodes").select("id, kind, title, content_md").eq("id", params.node_id).limit(1).execute().data
    if not rows:
        raise HTTPException(404, "Page not found; use list_nodes to find it")
    row = rows[0]
    content = row.get("content_md") or ""
    if row.get("kind") != "page" or not content.strip():
        raise HTTPException(422, "Choose a page with Markdown course material")
    if len(content) > MAX_PAGE_CHARS:
        raise HTTPException(422, "The page is too long to draft a video; choose a shorter page")
    try:
        plan = plan_video(get_llm(), title=row["title"], content=content, instruction=params.instruction, subject=params.subject)
    except PlanFailed as exc:
        problems = "; ".join(f"{e['where']}: {e['message']}" for e in exc.errors[:5])
        raise HTTPException(502, f"The model's plan did not pass the checks after {exc.attempts} tries ({problems}). Try again, or say more in `instruction`") from exc
    except (ValidationError, ValueError) as exc:
        raise HTTPException(502, "The video model failed; try again") from exc
    job = jobs.create(
        ctx.client,
        user_id=ctx.user_id,
        node_id=row["id"],
        subject=plan.subject,
        title=plan.title,
        instruction=params.instruction,
        source=plan.source,
        status="planned",
        stage="plan",
        usage={**plan.usage, "attempts": plan.attempts},
    )
    return {**jobs.view(ctx.client, job, with_source=True), "narrations": plan.narrations, "estimated_seconds": plan.seconds}


@action(
    name="render_educational_video",
    description=(
        "Queue the render of a planned video: the worker speaks each scene, checks that everything fits "
        "the frame, renders the MP4 and leaves it in a private bucket. It does not publish it. Takes a few "
        "minutes and costs voice and compute; at most 3 jobs wait at once (409). Admin only."
    ),
    params=JobParams,
    min_role="admin",
    requires_confirmation=True,
    tool=True,
    mcp=True,
)
def render_educational_video(ctx: Context, params: JobParams):
    job = jobs.get(ctx.client, params.job_id)
    if not job:
        raise HTTPException(404, "There is no such video job")
    if job["status"] not in ("planned", "failed"):
        raise HTTPException(409, f"This job is {job['status']}: only a planned or failed one can be queued")
    if jobs.busy(ctx.client) >= jobs.MAX_QUEUE:
        raise HTTPException(409, "The video worker has a full line; try again when one finishes")
    queued = jobs.queue(ctx.client, params.job_id)
    if not queued:
        raise HTTPException(409, "This job changed while it was being queued; look at it again")
    return jobs.view(ctx.client, queued)


@action(
    name="get_video_job",
    read_only=True,
    description="How a lesson video is going: its status and stage, what each stage measured (voice, layout, render), the error if it failed and, once done, a short-lived link to the MP4. Admin only.",
    params=JobParams,
    min_role="admin",
    method="GET",
    path="/video/job",
    tool=True,
    mcp=True,
)
def get_video_job(ctx: Context, params: JobParams):
    job = jobs.get(ctx.client, params.job_id)
    if not job:
        raise HTTPException(404, "There is no such video job")
    return jobs.view(ctx.client, job, with_source=True)
