"""The video worker's job: layout before voice, level-matched narration, a gate on the finished
file, upload. Chrome and HyperFrames are stubbed (a test video made by FFmpeg stands in for the
render); everything else, including FFmpeg's loudness maths, runs for real."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from app.video import audio, jobs, render, worker
from app.video.voice import ffmpeg_available
from tests.test_video_plan import Store

pytestmark = pytest.mark.skipif(not ffmpeg_available(), reason="FFmpeg is needed")

PLAN = (
    'root = Video("Map", [s])\n'
    's = Screen("map", [a, b])\n'
    'cells = Cells(["1", "2"], "in")\n'
    'a = Beat("Map transforms every element of an array.", [cells])\n'
    'b = Beat("Each number is doubled. The original array does not change.", [cells], [], {"cells.0": "solid"})'
)


class ToneVoice:
    """An audible stand-in for a voice: a sine tone as long as the sentence is long."""

    name = "tone"

    def synth_sentence(self, text: str, out: Path, *, language: str) -> None:
        seconds = max(0.5, len(text) * 0.06)
        subprocess.run([audio.ffmpeg(), "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency=220:duration={seconds}", "-f", "wav", str(out)], check=True)


class Bucket:
    def __init__(self): self.uploaded = {}
    def upload(self, path, data, options): self.uploaded[path] = data
    def create_signed_url(self, path, seconds): return {"signedURL": f"https://storage/{path}"}


def store_with_job(source=PLAN):
    store = Store()
    store.tables["settings"] = [{"id": 1, "class_language": "en"}]
    store.bucket = Bucket()
    store.storage = type("S", (), {"from_": lambda _s, _n: store.bucket})()
    jobs.create(store, user_id="u", node_id=1, subject="programming", title="Map", source=source, status="queued", stage="queued", queued_at="2026-12-17T00:00:00+00:00")
    return store, jobs.claim(store)


@pytest.fixture
def stubs(monkeypatch):
    """No browser, no HyperFrames: `render` writes a test video of the narration's length."""
    seen = {"layout": 0, "starts": None, "total": None}
    monkeypatch.setattr(render, "prepare", lambda work, **kw: seen.update(starts=kw["starts"], total=kw["total"]))
    monkeypatch.setattr(render, "layout", lambda work: seen.__setitem__("layout", seen["layout"] + 1) or seen.get("report", {"errors": [], "problems": [], "overflow": [], "sounds": [None, "tick"]}))

    def fake_render(work, out):
        total = seen["total"]
        subprocess.run(
            [audio.ffmpeg(), "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=size=320x180:rate=24:duration={total}", "-f", "lavfi", "-i", f"sine=frequency=330:duration={total}",
             "-af", "volume=0.9", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(out)],
            check=True,
        )

    monkeypatch.setattr(render, "render", fake_render)

    def fake_snapshot(work, times, out_dir):
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "contact-sheet.jpg").write_bytes(b"jpeg")
        seen["snapshot_times"] = times
        return out_dir / "contact-sheet.jpg"

    monkeypatch.setattr(render, "snapshot", fake_snapshot)
    return seen


def test_a_plan_becomes_a_checked_video_in_the_bucket(stubs, tmp_path):
    store, job = store_with_job()
    worker.run_job(store, job, ToneVoice(), tmp_path)
    row = jobs.get(store, job["id"])
    assert row["status"] == "done", row.get("error")
    assert row["video_path"] == f"jobs/{job['id']}/lesson.mp4" and store.bucket.uploaded[row["video_path"]]
    gate = row["stages"]["gate"]
    assert abs(gate["integrated_lufs"] - audio.TARGET_LUFS) <= audio.LUFS_TOLERANCE and gate["true_peak_dbtp"] <= audio.MAX_TRUE_PEAK
    assert row["stages"]["contact_sheet"] == f"jobs/{job['id']}/contact-sheet.jpg" and len(stubs["snapshot_times"]) == 2
    assert row["stages"]["voice"]["provider"] == "tone" and len(stubs["starts"]) == 2
    # The first beat is drawn from the start; the second changes when its voice begins, after the
    # first voice, its pause and the lead-in.
    assert stubs["starts"][0] == 0.0 and stubs["starts"][1] > audio.LEAD + audio.PAUSE
    assert row["stages"]["timing"]["total"] == pytest.approx(stubs["total"], abs=1e-2)


def test_a_plan_that_does_not_fit_fails_before_any_voice_is_paid_for(stubs, tmp_path):
    stubs["report"] = {"errors": [], "problems": ["Beat 2: the pieces need 804px of the 790px available"], "overflow": [{"beat": 2, "text": "li.plato", "reason": "its text is wider than its box"}]}

    class Counting(ToneVoice):
        calls = 0
        def synth_sentence(self, *a, **k):
            Counting.calls += 1
            super().synth_sentence(*a, **k)

    store, job = store_with_job()
    worker.run_job(store, job, Counting(), tmp_path)
    row = jobs.get(store, job["id"])
    assert row["status"] == "failed" and "Beat 2" in row["error"] and "wider than its box" in row["error"] and "Plan it again" in row["error"]
    assert Counting.calls == 0 and not store.bucket.uploaded


def test_a_plan_that_no_longer_passes_the_parser_fails_with_its_errors(stubs, tmp_path):
    store, job = store_with_job('root = Video("x", [s])\ns = Screen("x", [b])\nb = Beat("Hi.", [Image("x")])')
    worker.run_job(store, job, ToneVoice(), tmp_path)
    row = jobs.get(store, job["id"])
    assert row["status"] == "failed" and "Image" in row["error"]


def test_the_gate_names_what_is_wrong_with_a_file(tmp_path):
    quiet = tmp_path / "quiet.mp4"
    subprocess.run(
        [audio.ffmpeg(), "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=160x90:rate=24:duration=3", "-f", "lavfi", "-i", "sine=frequency=330:duration=3",
         "-af", "volume=0.01", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(quiet)],
        check=True,
    )
    problems = audio.gate(quiet, expected=5.0)["problems"]
    assert any("LUFS" in p for p in problems) and any("narration adds up to" in p for p in problems)
    fixed = tmp_path / "fixed.mp4"
    audio.master(quiet, fixed)
    assert not [p for p in audio.gate(fixed, expected=3.0)["problems"] if "LUFS" in p or "peak" in p]


def test_a_silent_hole_in_the_narration_fails_the_gate(tmp_path):
    holey = tmp_path / "holey.mp4"
    subprocess.run(
        [audio.ffmpeg(), "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=160x90:rate=24:duration=6", "-f", "lavfi", "-i",
         "sine=frequency=330:duration=2[a];anullsrc=d=2[s];sine=frequency=330:duration=2[b];[a][s][b]concat=n=3:v=0:a=1",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(holey)],
        check=True,
    )
    assert any("silence" in p for p in audio.gate(holey, expected=6.0)["problems"])


def test_silence_at_the_very_end_is_the_tail_not_a_hole(tmp_path):
    tail = tmp_path / "tail.mp4"
    subprocess.run(
        [audio.ffmpeg(), "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=160x90:rate=24:duration=5", "-f", "lavfi", "-i",
         "sine=frequency=330:duration=3[a];anullsrc=d=2[s];[a][s]concat=n=2:v=0:a=1",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(tail)],
        check=True,
    )
    assert not any("silence" in p for p in audio.gate(tail, expected=5.0)["problems"])
