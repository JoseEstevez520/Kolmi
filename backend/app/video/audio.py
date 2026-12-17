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
    try:
        m = _json_block(first.stderr)
    except ValueError as exc:
        tail = " ".join(first.stderr.strip().splitlines()[-3:])[:300]
        raise ValueError(f"the rendered file's sound could not be measured ({tail})") from exc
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
    # A silence that runs to the end of the file is the video's tail, not a broken take.
    holes = [
        float(d)
        for end, d in re.findall(r"silence_end: ([0-9.]+) \| silence_duration: ([0-9.]+)", silence.stderr)
        if float(end) < audio - 0.15
    ]
    if holes:
        problems.append(f"{len(holes)} silence(s) of at least {MAX_SILENCE:.0f}s (longest {max(holes):.1f}s)")
    return {"video_seconds": video, "audio_seconds": audio, "integrated_lufs": lufs, "true_peak_dbtp": peak, "silences": holes, "problems": problems}


RATE = 48000
LEAD = 0.7  # seconds of silence before the first word
PAUSE = 0.55  # after every beat's voice (the catalogue's limits.js pause)
TAIL = 1.2  # after the last beat


def _pcm(src: Path) -> bytes:
    """A clip as mono s16le at RATE, its leading and trailing silence trimmed so beats start on the first word."""
    q = "silenceremove=start_periods=1:start_threshold=-50dB"
    done = subprocess.run(
        [ffmpeg(), "-v", "error", "-i", str(src), "-af", f"{q},areverse,{q},areverse", "-f", "s16le", "-ac", "1", "-ar", str(RATE), "-"],
        capture_output=True, timeout=300,
    )
    if done.returncode != 0 or not done.stdout:
        raise ValueError(f"cannot read the voice clip {src.name}")
    return done.stdout


def _wav(pcm: bytes) -> bytes:
    import struct

    return b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, RATE, RATE * 2, 2, 16) + b"data" + struct.pack("<I", len(pcm)) + pcm


def mix(clips: list[Path], events: list[str | None], out: Path, tmp: Path) -> dict[str, Any]:
    """One level-matched audio track for the whole video, and when each beat's voice starts.

    The voice clips are laid end to end (LEAD of silence first, PAUSE after each), the effects go on a
    track of their own, and a sidechain compressor keyed by the voice pushes any effect that overlaps
    speech further down; then both are normalised together to -16 LUFS / -1.5 dBTP. Doing it here, on
    the real samples, keeps the level exact: HyperFrames' own mix of several clips was measured 2 dB hot."""
    from . import sfx

    tmp.mkdir(parents=True, exist_ok=True)
    silence = lambda s: bytes(round(s * RATE) * 2)  # noqa: E731
    voice = silence(LEAD)
    starts, lengths = [], []
    for clip in clips:
        pcm = _pcm(clip)
        starts.append(len(voice) / 2 / RATE)
        lengths.append(len(pcm) / 2 / RATE)
        voice += pcm + silence(PAUSE)
    voice += silence(TAIL - PAUSE)
    samples = len(voice) // 2
    effects = sfx.track(events, starts, lengths, sfx.load(ffmpeg(), RATE, tmp), RATE, samples)
    (tmp / "voice.wav").write_bytes(_wav(voice))
    (tmp / "sfx.wav").write_bytes(_wav(effects))
    done = _run([
        ffmpeg(), "-hide_banner", "-y", "-i", str(tmp / "voice.wav"), "-i", str(tmp / "sfx.wav"), "-filter_complex",
        "[0:a]asplit[v][k];[1:a][k]sidechaincompress=threshold=0.02:ratio=6:attack=4:release=180[s];"
        f"[v][s]amix=inputs=2:normalize=0:duration=first,loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}[a]",
        "-map", "[a]", "-ar", str(RATE), str(out),
    ])
    if done.returncode != 0:
        raise ValueError(f"mixing the audio failed: {done.stderr.strip().splitlines()[-1:]}")
    return {"starts": starts, "lengths": lengths, "total": samples / RATE}
