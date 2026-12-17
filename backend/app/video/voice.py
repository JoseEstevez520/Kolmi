"""Text-to-speech for narrated videos.

A ``VoiceProvider`` turns one sentence into an audio file; the provider picks the format
(wav or mp3). ``speak`` synthesizes each sentence separately, measures every clip with
ffprobe, joins them with ``gap`` seconds of silence between sentences with ffmpeg, and
returns the timing (``cues``) from the measured durations, so synchronization never depends
on a provider's own timestamps.

The ffmpeg/ffprobe binaries are read from the ``FFMPEG``/``FFPROBE`` environment variables
or, failing that, from ``PATH``.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

#: Replaces the dot inside an abbreviation while splitting, then is restored. A control
#: character that never appears in narration text.
_SENTINEL = "\x00"

#: Common abbreviations whose trailing dot is not a sentence end, in Spanish and English.
#: Lowercased; matched case-insensitively. "Conservative" means: when a dot could be either an
#: abbreviation or a sentence end, we keep the text together rather than over-split.
_ABBREVIATIONS = (
    # Multi-dot abbreviations (every dot is protected).
    "e.g", "i.e", "p.ej", "p.e", "a.m", "p.m",
    # Spanish.
    "sr", "sra", "srta", "dr", "dra", "prof", "profa", "ud", "uds", "vd", "vds",
    "excmo", "ilmo", "dña", "av", "avda", "núm", "art", "pág", "págs", "cap", "ej",
    # English.
    "mr", "mrs", "ms", "st", "capt", "col", "gen", "jr", "mt", "dept", "inc", "ltd",
    "co", "corp", "fig", "vs", "etc", "cf", "viz",
)

# Longest first so "sra." wins over "sr." and "p.ej." over "p.e".
_ABBR_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(a) for a in sorted(_ABBREVIATIONS, key=len, reverse=True)) + r")\.?",
    re.IGNORECASE,
)

#: A terminator ([.!?…]) followed by whitespace and then an uppercase letter, a digit, or a
#: Spanish opening mark / opening quote. A dot between two digits ("3.14") has no space after it,
#: so it is not a boundary; abbreviations are protected before this runs.
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?…])\s+(?=[A-ZÁÉÍÓÚÑ0-9¿¡\u201C])")


@dataclass
class Speech:
    """An audio clip and its timing.

    ``path`` is the concatenated clip (a wav). ``duration`` is its measured length in seconds.
    ``cues`` holds the start second of each sentence inside the clip, from the measured
    per-sentence durations, so a renderer can line each scene up with its narration.
    """

    path: Path
    duration: float
    cues: list[float]


class VoiceProvider(Protocol):
    """The bit of a TTS engine that ``speak`` needs. Swapped for a fake in tests."""

    name: str

    def synth_sentence(self, text: str, out: Path, *, language: str) -> None:
        """Write ONE sentence's audio to ``out`` (the provider picks the format: wav or mp3)."""
        ...


def _binary(env_name: str, name: str) -> str:
    path = os.environ.get(env_name) or shutil.which(name)
    if not path:
        raise RuntimeError(
            f"{name} not found; set the {env_name} environment variable or put it on PATH"
        )
    return path


def ffmpeg_available() -> bool:
    return bool(os.environ.get("FFMPEG") or shutil.which("ffmpeg"))


def ffprobe_available() -> bool:
    return bool(os.environ.get("FFPROBE") or shutil.which("ffprobe"))


def _ffmpeg() -> str:
    return _binary("FFMPEG", "ffmpeg")


def _ffprobe() -> str:
    return _binary("FFPROBE", "ffprobe")


def _duration(path: Path) -> float:
    out = subprocess.run(
        [
            _ffprobe(), "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ],
        check=True, capture_output=True, text=True,
    )
    return float(out.stdout.strip())


def _silence(path: Path, seconds: float) -> None:
    subprocess.run(
        [
            _ffmpeg(), "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
            "-t", f"{seconds:.6f}", "-c:a", "pcm_s16le", str(path),
        ],
        check=True, capture_output=True, text=True,
    )


def _trim(src: Path, dst: Path) -> None:
    """Copy `src` to `dst` without the silence a provider leaves at both ends of a sentence, so the
    gap between sentences is the one `speak` puts there and not the providers' own padding."""
    q = "silenceremove=start_periods=1:start_threshold=-50dB"
    done = subprocess.run(
        [_ffmpeg(), "-v", "error", "-y", "-i", str(src), "-af", f"{q},areverse,{q},areverse", "-f", "wav", str(dst)],
        capture_output=True, text=True,
    )
    if done.returncode != 0:
        raise RuntimeError(f"ffmpeg could not trim {src.name}: {done.stderr.strip()}")


def _concat(paths: list[Path], out: Path) -> None:
    """Concatenate audio clips into one mono 44.1kHz wav, resampling each as needed."""
    n = len(paths)
    cmd = [_ffmpeg(), "-y"]
    for p in paths:
        cmd += ["-i", str(p)]
    filters = [
        f"[{i}:a]aformat=sample_fmts=s16:channel_layouts=mono,aresample=44100[a{i}]"
        for i in range(n)
    ]
    filters.append("".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[out]")
    cmd += ["-filter_complex", ";".join(filters), "-map", "[out]", str(out)]
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def _protect_abbreviations(text: str) -> str:
    return _ABBR_RE.sub(lambda m: m.group(0).replace(".", _SENTINEL), text)


def split_sentences(text: str) -> list[str]:
    """Split ``text`` into sentences for Spanish and English narration.

    Handles the Spanish inverted marks (¿ ¡) as ordinary sentence delimiters and keeps a dot
    from splitting known abbreviations ("Dr.", "Sr.", "e.g.", "etc.") and decimals ("3.14").
    Never returns empty strings; an empty or blank input returns ``[]``.
    """
    if not text:
        return []
    protected = _protect_abbreviations(text)
    parts = _SENTENCE_SPLIT.split(protected)
    return [p.replace(_SENTINEL, ".").strip() for p in parts if p.strip()]


def speak(
    provider: VoiceProvider,
    text: str,
    out_dir: Path | str,
    *,
    language: str = "es",
    gap: float = 0.25,
) -> Speech:
    """Narrate ``text`` with ``provider`` into one clip in ``out_dir``, returning its timing."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sentences = split_sentences(text)
    if not sentences:
        raise ValueError("nothing to speak: the text has no sentences")

    clips: list[Path] = []
    durations: list[float] = []
    for i, sentence in enumerate(sentences):
        clip = out_dir / f"sentence_{i:04d}"
        provider.synth_sentence(sentence, clip, language=language)
        tight = out_dir / f"sentence_{i:04d}.trim.wav"
        try:
            _trim(clip, tight)
            durations.append(_duration(tight))
            clips.append(tight)
        except (ValueError, RuntimeError):
            # An all-silent clip (a test voice) has nothing to trim to: keep it as it is.
            durations.append(_duration(clip))
            clips.append(clip)

    gap_path = out_dir / "_gap.wav"
    _silence(gap_path, gap)

    ordered: list[Path] = []
    for i, clip in enumerate(clips):
        if i:
            ordered.append(gap_path)
        ordered.append(clip)

    final = out_dir / "speech.wav"
    _concat(ordered, final)

    cues = [0.0]
    for i in range(len(clips) - 1):
        cues.append(cues[-1] + durations[i] + gap)
    return Speech(path=final, duration=_duration(final), cues=cues)


def get_voice(settings) -> VoiceProvider:
    """Pick the voice provider named by ``settings.video_voice_provider``.

    Imports each provider lazily so the API starts without piper-tts (the one optional
    dependency) or an API key. A missing or misconfigured provider raises ``ValueError``.
    """
    provider = settings.video_voice_provider
    if provider == "piper":
        from . import piper as module

        return module.PiperProvider(settings)
    if provider == "google":
        from . import google as module

        return module.GoogleProvider(settings)
    if provider == "monid":
        from . import monid as module

        return module.MonidProvider(settings)
    if provider == "fake":
        from . import fake as module

        return module.FakeProvider()
    raise ValueError(
        f"unknown video_voice_provider {provider!r}; expected one of piper, google, monid, fake"
    )
