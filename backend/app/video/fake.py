"""A deterministic, silent voice for tests: no network, no optional dependency.

Each clip's length is proportional to the sentence's character count, so tests can predict
the measured durations and check ``speak``'s cue arithmetic exactly.
"""

from __future__ import annotations

import wave
from pathlib import Path

SAMPLE_RATE = 22050
SECONDS_PER_CHAR = 0.1


def _frames(text: str) -> int:
    return max(1, int(round(len(text) * SECONDS_PER_CHAR * SAMPLE_RATE)))


def duration_of(text: str) -> float:
    """The exact measured duration of a clip for ``text`` (frames / sample rate)."""
    return _frames(text) / SAMPLE_RATE


class FakeProvider:
    name = "fake"

    def synth_sentence(self, text: str, out: Path, *, language: str) -> None:
        with wave.open(str(out), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(SAMPLE_RATE)
            wav_file.writeframes(b"\x00\x00" * _frames(text))
