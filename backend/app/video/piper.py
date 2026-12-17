"""Piper TTS: a local neural voice (default provider).

Optional dependency: `piper-tts` (install with `pip install -r requirements-video.txt`). The
engine (OHF-Voice/piper1-gpl) is GPL-3.0 and embeds espeak-ng; the Spanish voice
es_ES-davefx-medium is CC0. Both are licenced separately from this repo — see
docs/video-voice.md.
"""

from __future__ import annotations

import wave
from pathlib import Path


class PiperProvider:
    name = "piper"

    def __init__(self, settings) -> None:
        if not settings.piper_voice_dir:
            raise ValueError(
                "the piper voice provider needs piper_voice_dir "
                "(the directory that holds the voice's .onnx model)"
            )
        self._voice_name = settings.piper_voice_name or "es_ES-davefx-medium"
        self._model_path = Path(settings.piper_voice_dir) / f"{self._voice_name}.onnx"
        if not self._model_path.exists():
            raise ValueError(
                f"piper voice model not found at {self._model_path}; "
                "run backend/scripts/fetch_voice.py or set piper_voice_dir"
            )
        self._voice = None  # loaded lazily, on the first sentence

    def _load(self) -> None:
        from piper_tts import PiperVoice

        self._voice = PiperVoice.load(str(self._model_path))

    def synth_sentence(self, text: str, out: Path, *, language: str) -> None:
        if self._voice is None:
            self._load()
        with wave.open(str(out), "wb") as wav_file:
            self._voice.synthesize_wav(text, wav_file)
