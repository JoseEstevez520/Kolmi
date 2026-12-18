"""Turn a plan and its narration clips into an MP4, with HyperFrames.

The page is video/'s build (`video/dist`: the real OpenUI renderer over elastic-ui); this module
copies it into a work folder, writes the plan and its timings next to it as `video-data.js`, puts the
clips in as `<audio>` and runs two things: the layout check (the page lays itself out in headless
Chrome and reports what does not fit) and the render. Both run as child processes, bounded in time.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

HYPERFRAMES_VERSION = "0.10.46"  # the one the output was verified with; bump it deliberately
REPO = Path(__file__).resolve().parents[3]
FPS = 24
LAYOUT_TIMEOUT = 90
RENDER_TIMEOUT = 40 * 60
SNAPSHOT_TIMEOUT = 900


class RenderError(RuntimeError):
    pass


def dist_dir() -> Path:
    return Path(os.environ.get("VIDEO_DIST", REPO / "video" / "dist"))


def measure_script() -> Path:
    return Path(os.environ.get("VIDEO_MEASURE", REPO / "video" / "scripts" / "measure.mjs"))


def hyperframes_command() -> list[str]:
    return os.environ.get("HYPERFRAMES", f"npx --yes hyperframes@{HYPERFRAMES_VERSION}").split()


def _env() -> dict[str, str]:
    # HyperFrames reports usage unless told not to; a class's lessons are not its business.
    return {**os.environ, "DO_NOT_TRACK": "1"}


def prepare(work: Path, *, source: str, subject: str, starts: list[float], total: float, mix: Path | None = None, subtitles: bool = False, lead: float = 0.0, images: dict[str, dict[str, Any]] | None = None) -> None:
    """Write the folder HyperFrames renders: the page, the plan, when each beat starts, and the audio
    track (one file, already mixed and levelled) when there is one.

    `images` maps an id to `{path, credit, width, height}`; each file is copied into
    `work/images/<n>.<ext>` and handed to the page as `{"src": "images/<n>.<ext>", ...}` so the
    engine's `Image` piece can show it with the credit on screen."""
    dist = dist_dir()
    if not (dist / "index.html").exists():
        raise RenderError(f"The video page is not built ({dist}); run `npm run build` in video/")
    if work.exists():
        shutil.rmtree(work)
    shutil.copytree(dist, work)
    data: dict[str, Any] = {"source": source, "subject": subject, "starts": starts, "total": total, "subtitles": subtitles, "lead": lead}
    if images:
        image_assets: dict[str, dict[str, Any]] = {}
        image_dir = work / "images"
        image_dir.mkdir(parents=True, exist_ok=True)
        for n, (image_id, image) in enumerate(images.items(), start=1):
            path = Path(image["path"])
            name = f"{n}{path.suffix.lower() or '.jpg'}"
            shutil.copyfile(path, image_dir / name)
            image_assets[image_id] = {
                "src": f"images/{name}",
                "credit": image.get("credit") or "",
                "width": int(image.get("width") or 0),
                "height": int(image.get("height") or 0),
            }
        data["images"] = image_assets
    (work / "video-data.js").write_text(
        "window.__VIDEO__ = " + json.dumps(data) + ";", encoding="utf-8"
    )
    audio = ""
    if mix is not None:
        shutil.copyfile(mix, work / "mix.wav")
        audio = f'<audio id="mix" src="mix.wav" data-start="0" data-duration="{total:.6f}" data-track-index="1"></audio>'
    index = work / "index.html"
    index.write_text(index.read_text(encoding="utf-8").replace("<!--AUDIO-->", audio), encoding="utf-8")


def visual_starts(voice_starts: list[float]) -> list[float]:
    """Beat 0 is drawn from the first frame; each later beat changes when its voice starts."""
    return [0.0, *voice_starts[1:]]


def layout(work: Path) -> dict[str, Any]:
    """`{errors, overflow: [{scene, part, reason}], duration}` from the page's own measurement."""
    try:
        done = subprocess.run(
            ["node", str(measure_script()), str(work)], capture_output=True, text=True, timeout=LAYOUT_TIMEOUT, env=_env()
        )
    except subprocess.TimeoutExpired as exc:
        raise RenderError("The layout check did not finish") from exc
    if done.returncode != 0:
        raise RenderError(f"The layout check failed: {done.stderr.strip().splitlines()[-1:]}")
    return json.loads(done.stdout)


def overflow_lines(report: dict[str, Any]) -> list[str]:
    lines = [f"the page reported: {e}" for e in report.get("errors", [])]
    lines += [str(p) for p in report.get("problems", [])]
    for o in report.get("overflow", []):
        lines.append(f"Beat {o['beat']}: \"{o['text']}\" {o['reason']}")
    for o in [*report.get("overlaps", []), *report.get("small", [])]:
        lines.append(f"Beat {o['beat']}: \"{o['text']}\" {o['reason']}")
    return lines


def render(work: Path, out: Path) -> None:
    """One worker, so a render's memory is a single Chrome's; `DO_NOT_TRACK` keeps it quiet."""
    command = [*hyperframes_command(), "render", str(work), "--output", str(out), "--fps", str(FPS), "--workers", "1", "--quiet"]
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=RENDER_TIMEOUT, env=_env())
    except subprocess.TimeoutExpired as exc:
        raise RenderError(f"The render took more than {RENDER_TIMEOUT // 60} minutes and was stopped") from exc
    if done.returncode != 0 or not out.exists():
        tail = " ".join((done.stderr or done.stdout).strip().splitlines()[-3:])
        raise RenderError(f"HyperFrames failed: {tail[:400]}")


def snapshot(work: Path, times: list[float], out_dir: Path) -> Path:
    """A contact sheet of the given moments (the end of each scene, every part shown): what a
    reviewer looks at before trusting the video. Returns the sheet's path."""
    command = [*hyperframes_command(), "snapshot", str(work), "--at", ",".join(f"{t:.2f}" for t in times), "--no-end", "--out", str(out_dir)]
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=SNAPSHOT_TIMEOUT, env=_env())
    except subprocess.TimeoutExpired as exc:
        raise RenderError(f"the contact sheet took more than {SNAPSHOT_TIMEOUT}s") from exc
    sheets = sorted(out_dir.glob("contact-sheet*.jpg"))
    if done.returncode != 0 or not sheets:
        raise RenderError("the contact sheet could not be made: " + " ".join((done.stderr or done.stdout).strip().splitlines()[-2:])[:300])
    return sheets[0]
