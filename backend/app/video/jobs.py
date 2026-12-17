"""The lesson-video jobs table: what the actions and the worker both read and write.

A job is planned (the plan, in OpenUI Lang), queued by an admin, taken by the worker, and ends done
(an MP4 in the private `videos` bucket) or failed (with the reason, in words a person can act on).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

BUCKET = "videos"
COLUMNS = (
    "id, user_id, node_id, status, stage, subject, title, instruction, source, usage, stages, "
    "video_path, duration_seconds, size_bytes, error, created_at, queued_at, started_at, finished_at"
)
# Jobs waiting or being rendered. The worker renders one at a time, so a longer line only makes
# people wait; past this the action refuses and says so.
MAX_QUEUE = 3
# A job still `rendering` for this long lost its worker (a restart, a crash): it no longer counts.
STALE_MINUTES = 30
VIDEO_URL_SECONDS = 3600


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _fresh(row: dict[str, Any]) -> bool:
    started = row.get("started_at") or row.get("queued_at")
    if not started:
        return True
    when = datetime.fromisoformat(str(started).replace("Z", "+00:00"))
    return datetime.now(UTC) - when < timedelta(minutes=STALE_MINUTES)


def create(client, **values: Any) -> dict[str, Any]:
    return client.table("video_jobs").insert(values).execute().data[0]


def get(client, job_id: int) -> dict[str, Any] | None:
    rows = client.table("video_jobs").select(COLUMNS).eq("id", job_id).limit(1).execute().data
    return rows[0] if rows else None


def busy(client) -> int:
    """How many jobs are waiting for the worker or being rendered by it."""
    rows = (
        client.table("video_jobs")
        .select("id, status, queued_at, started_at")
        .in_("status", ["queued", "rendering"])
        .execute()
        .data
    )
    return sum(1 for r in rows if _fresh(r))


def queue(client, job_id: int) -> dict[str, Any] | None:
    """planned or failed -> queued. None when the job is not in a state that can be queued."""
    rows = (
        client.table("video_jobs")
        .update({"status": "queued", "stage": "queued", "error": None, "queued_at": _now(), "finished_at": None})
        .eq("id", job_id)
        .in_("status", ["planned", "failed"])
        .execute()
        .data
    )
    return rows[0] if rows else None


def claim(client) -> dict[str, Any] | None:
    """The oldest queued job, marked rendering, or None. The update names the status it expects,
    so two workers can never take the same job."""
    waiting = (
        client.table("video_jobs").select("id").eq("status", "queued").order("queued_at").limit(1).execute().data
    )
    if not waiting:
        return None
    rows = (
        client.table("video_jobs")
        .update({"status": "rendering", "stage": "layout", "started_at": _now()})
        .eq("id", waiting[0]["id"])
        .eq("status", "queued")
        .execute()
        .data
    )
    return get(client, rows[0]["id"]) if rows else None


def progress(client, job_id: int, stage: str, stages: dict[str, Any] | None = None) -> None:
    values: dict[str, Any] = {"stage": stage}
    if stages is not None:
        values["stages"] = stages
    client.table("video_jobs").update(values).eq("id", job_id).execute()


def finish(client, job_id: int, *, video_path: str, duration: float, size: int, stages: dict[str, Any]) -> None:
    client.table("video_jobs").update(
        {
            "status": "done",
            "stage": "done",
            "video_path": video_path,
            "duration_seconds": duration,
            "size_bytes": size,
            "stages": stages,
            "error": None,
            "finished_at": _now(),
        }
    ).eq("id", job_id).execute()


def fail(client, job_id: int, error: str, stages: dict[str, Any] | None = None) -> None:
    values: dict[str, Any] = {"status": "failed", "error": error[:1000], "finished_at": _now()}
    if stages is not None:
        values["stages"] = stages
    client.table("video_jobs").update(values).eq("id", job_id).execute()


def view(client, row: dict[str, Any], *, with_source: bool = False) -> dict[str, Any]:
    """What a person or a model sees of a job; a finished one carries a short-lived link."""
    out = {
        "id": row["id"],
        "node_id": row.get("node_id"),
        "status": row["status"],
        "stage": row.get("stage"),
        "subject": row.get("subject"),
        "title": row.get("title"),
        "usage": row.get("usage") or {},
        "stages": row.get("stages") or {},
        "duration_seconds": row.get("duration_seconds"),
        "size_bytes": row.get("size_bytes"),
        "error": row.get("error"),
    }
    if with_source:
        out["source"] = row.get("source")
    if row["status"] == "done" and row.get("video_path"):
        signed = client.storage.from_(BUCKET).create_signed_url(row["video_path"], VIDEO_URL_SECONDS)
        out["url"] = signed.get("signedURL") or signed.get("signedUrl")
        sheet = (row.get("stages") or {}).get("contact_sheet")
        if sheet:
            signed = client.storage.from_(BUCKET).create_signed_url(sheet, VIDEO_URL_SECONDS)
            out["contact_sheet_url"] = signed.get("signedURL") or signed.get("signedUrl")
    return out
