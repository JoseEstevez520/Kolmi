"""Google Cloud Text-to-Speech provider, over the REST API with an API key.

Uses `POST text:synthesize` (https://cloud.google.com/text-to-speech/docs) and returns MP3.
httpx is already a dependency through supabase, so no extra SDK is needed. Pricing: Standard
voices are US$4 per 1M characters, Neural2 US$16 — see https://cloud.google.com/text-to-speech/pricing.
"""

from __future__ import annotations

import base64
from pathlib import Path

import httpx

ENDPOINT = "https://texttospeech.googleapis.com/v1/text:synthesize"

#: narration language -> (languageCode, default Standard voice when none is configured).
_LANGUAGES = {
    "es": ("es-ES", "es-ES-Standard-A"),
    "en": ("en-US", "en-US-Standard-A"),
}


class GoogleProvider:
    name = "google"

    def __init__(self, settings, *, client: httpx.Client | None = None) -> None:
        if not settings.google_tts_api_key:
            raise ValueError("the google voice provider needs google_tts_api_key")
        self._api_key = settings.google_tts_api_key
        self._voice = settings.google_tts_voice
        self._client = client or httpx.Client()

    def synth_sentence(self, text: str, out: Path, *, language: str) -> None:
        language_code, default_voice = _LANGUAGES.get(language, _LANGUAGES["es"])
        body = {
            "input": {"text": text},
            "voice": {"languageCode": language_code, "name": self._voice or default_voice},
            "audioConfig": {"audioEncoding": "MP3"},
        }
        response = self._client.post(ENDPOINT, json=body, headers={"x-goog-api-key": self._api_key})
        response.raise_for_status()
        out.write_bytes(base64.b64decode(response.json()["audioContent"]))
