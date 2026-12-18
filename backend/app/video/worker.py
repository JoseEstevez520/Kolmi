"""The video worker: `python -m app.video.worker`. It lives in its own container (a browser, FFmpeg
and a voice need room the API does not have) and renders one queued job at a time.

A job goes: plan checked again -> layout (before any voice is paid for) -> voice, level-matched
-> render -> audio and file gate -> upload to the private `videos` bucket. A job that fails says why
in words an admin or a model can act on (the plan is the thing to change, and it can be planned again).
"""

from __future__ import annotations

import logging
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any

from ..class_settings import class_language
from ..config import get_settings
from ..supabase_client import get_client
from . import audio, images, jobs, render
from .pronunciation import for_speech
from .validate import validate_plan
from .voice import get_voice, speak

log = logging.getLogger(__name__)
POLL_SECONDS = 10
CHARS_PER_SECOND = 15  # the validator's own estimate: enough to lay the page out before there is audio


class JobFailed(Exception):
    """A reason for the job's `error`, already written for a person."""


def _images_for_render(client, job_id: int, images_meta: dict[str, Any], work: Path) -> dict[str, dict[str, Any]]:
    """Download (or reuse) the plan's images and return what `render.prepare` takes.

    Each image is kept in the private bucket under `jobs/<job_id>/images/<n>.<ext>` so a re-render
    is offline and reproducible. `images_meta` is updated in place with the file's extension and
    credit, so the final `stages` carry them. A failed download fails the whole job: the plan
    references the image, so rendering without it is wrong.
    """
    bucket = client.storage.from_(jobs.BUCKET)
    files_bucket = client.storage.from_("files")
    dest = work / "images"
    dest.mkdir(parents=True, exist_ok=True)
    local: dict[str, dict[str, Any]] = {}
    for n, (image_id, meta) in enumerate(images_meta.items(), start=1):
        try:
            ext = (meta.get("ext") or "").lstrip(".")
            path: Path | None = None
            if ext:
                key = f"jobs/{job_id}/images/{n}.{ext}"
                try:
                    data = bucket.download(key)
                    path = dest / f"{n}.{ext}"
                    path.write_bytes(data)
                except Exception:
                    path = None
            if path is None:
                if meta.get("origin") == "page":
                    # The page's own figure: its SVG travels with the plan; kept like any picture.
                    ext = "svg"
                    path = dest / f"{n}.svg"
                    path.write_text(str(meta["svg"]), encoding="utf-8")
                elif meta.get("origin") == "course":
                    data = files_bucket.download(meta["download_url"])
                    mime, _ = images.validate_image(data)
                    ext = images.MIME_TO_EXT[mime].lstrip(".")
                    path = dest / f"{n}.{ext}"
                    path.write_bytes(data)
                else:
                    fetched, _, _ = images.download(meta["download_url"], dest)
                    ext = fetched.suffix.lstrip(".")
                    path = dest / f"{n}.{ext}"
                    fetched.replace(path)
                bucket.upload(
                    f"jobs/{job_id}/images/{n}.{ext}",
                    path.read_bytes(),
                    {"content-type": {**images.EXT_TO_MIME, ".svg": "image/svg+xml"}[f".{ext}"], "upsert": "true"},
                )
                meta["ext"] = ext
            meta["credit"] = images.credit(meta)
            local[image_id] = {
                "path": path,
                "credit": meta["credit"],
                "width": int(meta.get("width") or 0),
                "height": int(meta.get("height") or 0),
            }
        except Exception as exc:
            raise JobFailed(f"The image '{image_id}' could not be prepared: {exc}") from exc
    return local


def run_job(client, job: dict[str, Any], voice, work_root: Path) -> None:
    job_id, stages = job["id"], dict(job.get("stages") or {})
    work = work_root / f"job-{job_id}"
    try:
        image_ids = list((stages.get("images") or {}).keys()) or None
        checked = validate_plan(job["source"], job["subject"], images=image_ids)
        if not checked["ok"]:
            raise JobFailed("The plan no longer passes the checks: " + "; ".join(f"{e['where']}: {e['message']}" for e in checked["errors"][:5]))
        says: list[str] = checked["says"]

        # 0. The plan's images, downloaded before the layout: a missing one fails here, before any
        #    voice is paid for, with the id so the plan can be made again.
        images_meta = dict(stages.get("images") or {})
        local_images = _images_for_render(client, job_id, images_meta, work)
        if images_meta:
            stages["images"] = images_meta

        # 1. Layout in a real browser, with beat times estimated from the text: a plan that does not
        #    fit fails here, before any voice is paid for. The stage also says which sound goes where.
        estimate, at = [], audio.LEAD
        for text in says:
            estimate.append(at)
            at += len(text) / CHARS_PER_SECOND + audio.PAUSE
        render.prepare(work / "layout", source=job["source"], subject=job["subject"], starts=render.visual_starts(estimate), total=at, subtitles=checked.get("subtitles", False), lead=audio.LEAD, images=local_images)
        report = render.layout(work / "layout")
        lines = render.overflow_lines(report)
        stages["layout"] = {"problems": report.get("problems", []), "overflow": report.get("overflow", []), "errors": report.get("errors", []),
                           "legibility": report.get("legibility")}
        if lines:
            raise JobFailed("The plan does not fit the frame: " + "; ".join(lines) + ". Plan it again with less on those beats.")

        # 2. Voice: each beat's sentence, level-matched, then one mixed track with the light effects.
        jobs.progress(client, job_id, "voice", stages)
        language = class_language(client)
        clip_dir = work / "voice"
        clip_dir.mkdir(parents=True, exist_ok=True)
        clips, levels = [], []
        for i, text in enumerate(says):
            speech = speak(voice, for_speech(text, language), clip_dir / f"beat{i}", language=language)
            leveled = clip_dir / f"voice{i}.mp3"
            levels.append(audio.normalize(speech.path, leveled))
            clips.append(leveled)
        mixed = audio.mix(clips, report.get("sounds") or [None] * len(says), work / "mix.wav", work / "mixing")
        stages["voice"] = {"provider": getattr(voice, "name", "?"), "language": language, "seconds": round(sum(mixed["lengths"]), 2), "source_levels": levels, "sounds": sum(1 for x in report.get("sounds") or [] if x)}

        # 3. Render.
        jobs.progress(client, job_id, "render", stages)
        starts, total = render.visual_starts(mixed["starts"]), mixed["total"]
        render.prepare(work / "final", source=job["source"], subject=job["subject"], starts=starts, total=total, mix=work / "mix.wav", subtitles=checked.get("subtitles", False), lead=audio.LEAD, images=local_images)
        raw, out = work / "render.mp4", work / "lesson.mp4"
        started = time.monotonic()
        render.render(work / "final", raw)
        stages["timing"] = {"starts": [round(x, 3) for x in starts], "total": round(total, 3)}
        stages["render"] = {"seconds": round(time.monotonic() - started, 1), "fps": render.FPS}
        stages["master"] = audio.master(raw, out)

        # 4. Gate on the finished file.
        jobs.progress(client, job_id, "check", stages)
        gate = audio.gate(out, total)
        stages["gate"] = {k: v for k, v in gate.items() if k != "problems"}
        if gate["problems"]:
            raise JobFailed("The finished video failed its checks: " + "; ".join(gate["problems"]))

        # 5. A contact sheet to review it by (the end of each beat). Not worth failing a video over.
        try:
            sheet = render.snapshot(work / "final", [t + 0.9 for t in starts], work / "sheet")
            sheet_path = f"jobs/{job_id}/contact-sheet.jpg"
            client.storage.from_(jobs.BUCKET).upload(sheet_path, sheet.read_bytes(), {"content-type": "image/jpeg", "upsert": "true"})
            stages["contact_sheet"] = sheet_path
        except Exception as exc:
            log.warning("job %s: no contact sheet (%s)", job_id, exc)

        # 6. Upload.
        jobs.progress(client, job_id, "upload", stages)
        path = f"jobs/{job_id}/lesson.mp4"
        data = out.read_bytes()
        client.storage.from_(jobs.BUCKET).upload(path, data, {"content-type": "video/mp4", "upsert": "true"})
        jobs.finish(client, job_id, video_path=path, duration=gate["video_seconds"], size=len(data), stages=stages)
    except JobFailed as exc:
        jobs.fail(client, job_id, str(exc), stages)
    except Exception as exc:  # a provider, Chrome, the disk: the job says what, the log keeps the trace
        log.exception("video job %s failed", job_id)
        jobs.fail(client, job_id, f"{type(exc).__name__}: {str(exc)[:300]}", stages)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    client = get_client()
    get_settings()  # fail at once on a missing configuration
    voice = get_voice(get_settings())
    log.info("video worker ready (voice: %s)", getattr(voice, "name", "?"))
    with tempfile.TemporaryDirectory(prefix="kolmi-video-") as root:
        while True:
            job = jobs.claim(client)
            if job is None:
                time.sleep(POLL_SECONDS)
                continue
            log.info("rendering job %s", job["id"])
            run_job(client, job, voice, Path(root))


if __name__ == "__main__":
    main()
