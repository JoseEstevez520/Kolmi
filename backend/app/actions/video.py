"""Lesson videos: plan one from a page or a course node, render it, follow it, place it.

`plan_educational_video` reads a page or a Route node (the whole course, a group, a topic) and
asks the model for the plan; `render_educational_video` queues the video worker; `get_video_job`
follows it; `publish_educational_video` is the one explicit step that places a finished MP4 on a
course, group or topic. Nothing publishes by itself.
"""

from __future__ import annotations

import logging
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field, ValidationError

from .. import files as filelib
from .. import route_videos as rv
from ..agents.client import get_llm
from ..agents.video import PlanFailed, find_images, plan_video
from ..auth import Context
from ..video import drawings, images, jobs
from ..video.material import material_of
from .registry import action

log = logging.getLogger(__name__)


class PlanVideoParams(BaseModel):
    node_id: int = Field(
        ..., description="ID of the page, course, group or topic whose material the video should explain."
    )
    instruction: str = Field("", max_length=1000, description="Optional teaching goal or emphasis for the video.")
    subject: Literal["general", "educational", "programming", "maths", "history", "biology"] = Field(
        "general",
        description="The page's subject: `programming` adds array transforms; `maths` adds equations and plots; `history` adds eras, people, chronicles and sources with large photos; `biology` adds a drawn cell, processes, comparisons and species cards; `educational` and `general` use the base pieces.",
    )
    images: bool = Field(
        True,
        description="Look for course and free-licence images that help explain the page, chosen with context and credited on screen.",
    )


class JobParams(BaseModel):
    job_id: int = Field(..., description="The video job, from plan_educational_video.")


class PublishVideoParams(BaseModel):
    job_id: int = Field(..., description="The finished video job, from plan_educational_video.")
    node_id: int = Field(..., description="The course, group or topic the video is placed on.")


def _image_stages(candidates: list) -> dict[str, dict]:
    """The metadata of the images the plan uses, as stored on the job for the worker."""
    out: dict[str, dict] = {}
    for candidate in candidates:
        out[candidate.id] = {
            "title": candidate.title,
            "description": candidate.description,
            "width": candidate.width,
            "height": candidate.height,
            "mime": candidate.mime,
            "license": candidate.license,
            "author": candidate.author,
            "page_url": candidate.page_url,
            # Course images are read from their bucket key; the others download their thumbnail.
            "download_url": candidate.page_url if candidate.origin == "course" else candidate.thumb_url,
            "origin": candidate.origin,
            **({"svg": candidate.svg} if candidate.origin == "page" else {}),
        }
    return out


@action(
    name="plan_educational_video",
    description=(
        "Draft a narrated lesson video from a page, a course, a group or a topic: the model writes the "
        "narration and what is drawn as an OpenUI Lang plan, checked against the video catalogue "
        "(corrected up to twice). Returns a job in `planned` with the plan; nothing is spoken or rendered "
        "yet (render_educational_video does that). Costs one to three model calls. Admin only."
    ),
    params=PlanVideoParams,
    min_role="admin",
    tool=True,
    mcp=True,
)
def plan_educational_video(ctx: Context, params: PlanVideoParams):
    material = material_of(ctx.client, params.node_id)
    approved = None
    if params.images:
        try:
            approved = find_images(
                get_llm(), images.judge_image, ctx.client, params.node_id, material["title"], material["text"],
                subject=params.subject,
            )
        except Exception as exc:  # images never fail the plan: log and plan without them
            log.warning("could not find images for node %s: %s", params.node_id, exc)
            approved = None
    # The figures the page already draws are offered as pictures too (they need no search or judge).
    try:
        drawn = drawings.page_drawings(ctx.client, params.node_id)
    except Exception as exc:  # a figure that cannot be read is simply not offered
        log.warning("could not read the page's figures for node %s: %s", params.node_id, exc)
        drawn = []
    if drawn:
        approved = [*drawn, *(approved or [])]
    try:
        plan = plan_video(
            get_llm(),
            title=material["title"],
            content=material["text"],
            instruction=params.instruction,
            subject=params.subject,
            images=approved,
        )
    except PlanFailed as exc:
        problems = "; ".join(f"{e['where']}: {e['message']}" for e in exc.errors[:5])
        raise HTTPException(502, f"The model's plan did not pass the checks after {exc.attempts} tries ({problems}). Try again, or say more in `instruction`") from exc
    except (ValidationError, ValueError) as exc:
        raise HTTPException(502, "The video model failed; try again") from exc
    stages = {"images": _image_stages(plan.images)} if plan.images else {}
    job = jobs.create(
        ctx.client,
        user_id=ctx.user_id,
        node_id=params.node_id,
        subject=plan.subject,
        title=plan.title,
        instruction=params.instruction,
        source=plan.source,
        status="planned",
        stage="plan",
        usage={**plan.usage, "attempts": plan.attempts},
        stages=stages,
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


def _video_name(job: dict) -> str:
    raw = str(job.get("title") or "").strip()
    clean = "".join(ch if ch.isalnum() or ch in " ._-" else " " for ch in raw)
    clean = " ".join(clean.split())[:120].strip(" .")
    if not clean:
        clean = f"lesson-{job['id']}"
    return f"{clean}.mp4"


@action(
    name="publish_educational_video",
    description=(
        "Place a finished lesson video on a course, a group or a topic: the MP4 is copied from the "
        "private videos bucket into the files bucket and shown there like any course video. Needs a "
        "done job from plan_educational_video and render_educational_video; the node must be a course, "
        "a group or a topic. Admin only."
    ),
    params=PublishVideoParams,
    min_role="admin",
    requires_confirmation=True,
    tool=True,
    mcp=True,
)
def publish_educational_video(ctx: Context, params: PublishVideoParams):
    job = jobs.get(ctx.client, params.job_id)
    if not job:
        raise HTTPException(404, "There is no such video job")
    if job["status"] != "done" or not job.get("video_path"):
        raise HTTPException(
            409, f"This job is {job['status']}: only a finished video can be placed on a course"
        )
    nodes = (
        ctx.client.table("nodes")
        .select("id, route_kind")
        .eq("id", params.node_id)
        .limit(1)
        .execute()
        .data
    )
    if not nodes or nodes[0].get("route_kind") not in filelib.ROUTE_VIDEO_KINDS:
        raise HTTPException(422, "Choose a course, a group or a topic to place the video on")
    size = int(job.get("size_bytes") or 0)
    limit_mb = filelib.MAX_FILE_BYTES // (1024 * 1024)
    if size > filelib.MAX_FILE_BYTES:
        raise HTTPException(413, f"The video is larger than {limit_mb} MB; course videos can be up to that")
    try:
        data = ctx.client.storage.from_(jobs.BUCKET).download(job["video_path"])
    except Exception as exc:
        raise HTTPException(502, "The finished video could not be read from its bucket; render it again") from exc
    if len(data) > filelib.MAX_FILE_BYTES:
        raise HTTPException(413, f"The video is larger than {limit_mb} MB; course videos can be up to that")
    name = _video_name({**job, "id": params.job_id})
    with filelib.files_guard():
        path = filelib.object_key(f"nodes/{params.node_id}", name)
        bucket = ctx.client.storage.from_(filelib.BUCKET)
        bucket.upload(path, data, {"content-type": "video/mp4", "upsert": "false"})
        saved = None
        try:
            saved = (
                ctx.client.table("files")
                .insert(
                    {
                        "node_id": params.node_id,
                        "note_id": None,
                        "name": name,
                        "size": len(data),
                        "mime": "video/mp4",
                        "path": path,
                        "user_id": ctx.user_id,
                    }
                )
                .execute()
                .data[0]
            )
            return rv.add(
                ctx.client,
                node_id=params.node_id,
                file_id=saved["id"],
                title=(job.get("title") or "").strip() or name,
                duration_seconds=job.get("duration_seconds"),
            )
        except Exception:
            if saved is not None:
                ctx.client.table("files").delete().eq("id", saved["id"]).execute()
            bucket.remove([path])
            raise
