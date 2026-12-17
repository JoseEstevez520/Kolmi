"""Sound: level every narration clip the same way and check the finished file.

The voice is normalised with a linear two-pass `loudnorm` (-16 LUFS integrated, true peak at most
-1.5 dBFS) and the gate measures the final MP4 again, so a clip a provider returned too quiet or
too hot, or cut short, fails here with a reason instead of reaching a person.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

TARGET_LUFS = -16.0
TARGET_TP = -1.5
LUFS_TOLERANCE = 1.5  # LU either side of the target on the finished file
MAX_TRUE_PEAK = -1.0  # dBTP; the target is -1.5, this leaves room for the encoder
MAX_SILENCE = 1.0  # seconds; a longer hole inside the narration is a broken take
DURATION_TOLERANCE = 0.3  # seconds between audio and video, and between the plan and the file


def ffmpeg() -> str:
    return os.environ.get("FFMPEG", "ffmpeg")


def ffprobe() -> str:
    return os.environ.get("FFPROBE", "ffprobe")


def _run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, timeout=300)


def _json_block(text: str) -> dict[str, Any]:
    match = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", text, re.DOTALL)
    if not match:
        raise ValueError("ffmpeg's loudnorm printed no measurement")
    return json.loads(match.group(0))


def normalize(src: Path, dst: Path) -> dict[str, Any]:
    """Two-pass linear loudnorm of one clip into `dst` (an mp3). Returns the first pass's
    measurement, which says how far the provider's clip was from the target."""
    filt = f"loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA=11"
    first = _run([ffmpeg(), "-hide_banner", "-nostats", "-i", str(src), "-af", f"{filt}:print_format=json", "-f", "null", "-"])
    if first.returncode != 0:
        raise ValueError(f"ffmpeg could not read the voice clip: {first.stderr.strip().splitlines()[-1:]}")
    m = _json_block(first.stderr)
    second = (
        f"{filt}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
        f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    )
    done = _run([ffmpeg(), "-hide_banner", "-y", "-i", str(src), "-af", second, "-ar", "44100", "-ac", "1", "-b:a", "128k", str(dst)])
    if done.returncode != 0:
        raise ValueError(f"loudness normalisation failed: {done.stderr.strip().splitlines()[-1:]}")
    return {"input_lufs": float(m["input_i"]), "input_true_peak": float(m["input_tp"])}


def master(src: Path, dst: Path) -> dict[str, Any]:
    """Level the finished file's audio to the target and remux it, video untouched.

    The renderer mixes the clips itself, and what it writes was measured at -13.7 LUFS from clips
    that were -16 each, so the level the person hears is set here, last, on the real mix."""
    filt = f"loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA=11"
    first = _run([ffmpeg(), "-hide_banner", "-nostats", "-i", str(src), "-vn", "-af", f"{filt}:print_format=json", "-f", "null", "-"])
    m = _json_block(first.stderr)
    second = (
        f"{filt}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
        f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    )
    done = _run([ffmpeg(), "-hide_banner", "-y", "-i", str(src), "-c:v", "copy", "-af", second, "-ar", "44100", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(dst)])
    if done.returncode != 0:
        raise ValueError(f"mastering the audio failed: {done.stderr.strip().splitlines()[-1:]}")
    return {"mix_lufs": float(m["input_i"]), "mix_true_peak": float(m["input_tp"])}


def duration(path: Path) -> float:
    out = _run([ffprobe(), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    if out.returncode != 0 or not out.stdout.strip():
        raise ValueError(f"cannot read the length of {path.name}")
    return float(out.stdout)


def gate(mp4: Path, expected: float) -> dict[str, Any]:
    """The finished file's checks. Returns the measurements and `problems`, words for a person."""
    problems: list[str] = []
    probe = _run([ffprobe(), "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "json", str(mp4)])
    streams = json.loads(probe.stdout or "{}").get("streams", []) if probe.returncode == 0 else []
    by_kind = {s["codec_type"]: float(s.get("duration") or 0) for s in streams}
    if "video" not in by_kind or "audio" not in by_kind:
        return {"problems": [f"the file has {sorted(by_kind) or 'no'} streams; it needs one video and one audio"]}
    video, audio = by_kind["video"], by_kind["audio"]
    if abs(video - audio) > DURATION_TOLERANCE:
        problems.append(f"audio is {audio:.2f}s and video {video:.2f}s")
    if abs(video - expected) > DURATION_TOLERANCE:
        problems.append(f"the video is {video:.2f}s but the narration adds up to {expected:.2f}s")
    # Decoding the whole file proves it is not truncated.
    decode = _run([ffmpeg(), "-v", "error", "-i", str(mp4), "-f", "null", "-"])
    if decode.returncode != 0 or decode.stderr.strip():
        problems.append(f"the file does not decode cleanly: {decode.stderr.strip().splitlines()[:1]}")
    loud = _run([ffmpeg(), "-hide_banner", "-nostats", "-i", str(mp4), "-vn", "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    lufs = peak = None
    try:
        m = _json_block(loud.stderr)
        lufs, peak = float(m["input_i"]), float(m["input_tp"])
        if abs(lufs - TARGET_LUFS) > LUFS_TOLERANCE:
            problems.append(f"loudness is {lufs:.1f} LUFS; it should be {TARGET_LUFS:.0f} ± {LUFS_TOLERANCE}")
        if peak > MAX_TRUE_PEAK:
            problems.append(f"true peak is {peak:.1f} dBTP; at most {MAX_TRUE_PEAK}")
    except (ValueError, KeyError):
        problems.append("the loudness of the file could not be measured")
    silence = _run([ffmpeg(), "-hide_banner", "-nostats", "-i", str(mp4), "-vn", "-af", f"silencedetect=noise=-45dB:d={MAX_SILENCE}", "-f", "null", "-"])
    holes = [float(x) for x in re.findall(r"silence_duration: ([0-9.]+)", silence.stderr)]
    if holes:
        problems.append(f"{len(holes)} silence(s) of at least {MAX_SILENCE:.0f}s (longest {max(holes):.1f}s)")
    return {"video_seconds": video, "audio_seconds": audio, "integrated_lufs": lufs, "true_peak_dbtp": peak, "silences": holes, "problems": problems}
