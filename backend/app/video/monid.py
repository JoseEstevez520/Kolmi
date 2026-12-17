"""Monid provider: one speech tool through Monid's REST API (https://monid.ai).

Monid is a pay-per-call tool layer for agents. This runs one TTS tool (by default
`elevenlabs` / `text-to-speech`, MP3 output) through `POST /v1/run`, and downloads the audio
artifact the run returns. See https://monid.ai/docs and https://monid.ai/tools/speech.

NOTE: this was implemented against the documented API shape and tested with a mocked HTTP
transport only — no Monid key is available here, so it is UNVERIFIED against the live API.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import httpx

BASE_URL = "https://api.monid.ai"


def _find_artifact(output: Any) -> str:
    """The first downloadable file's signed URL inside a run's ``output``, recursively."""
    if isinstance(output, dict):
        if not output.get("expired") and isinstance(output.get("download_link"), str):
            return output["download_link"]
        for value in output.values():
            found = _find_artifact(value)
            if found:
                return found
    elif isinstance(output, list):
        for item in output:
            found = _find_artifact(item)
            if found:
                return found
    raise ValueError("Monid run returned no downloadable audio")


class MonidProvider:
    name = "monid"

    def __init__(self, settings, *, client: httpx.Client | None = None) -> None:
        if not settings.monid_api_key:
            raise ValueError("the monid voice provider needs monid_api_key")
        self._api_key = settings.monid_api_key
        self._provider = settings.monid_provider or "elevenlabs"
        self._endpoint = settings.monid_endpoint or "text-to-speech"
        self._voice_id = settings.monid_voice_id
        self._client = client or httpx.Client()

    def _auth(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._api_key}"}

    def synth_sentence(self, text: str, out: Path, *, language: str) -> None:
        body_fields: dict[str, Any] = {"text": text}
        if self._voice_id:
            body_fields["voice_id"] = self._voice_id
        run = self._client.post(
            f"{BASE_URL}/v1/run",
            headers=self._auth(),
            json={
                "provider": self._provider,
                "endpoint": self._endpoint,
                "input": {"body": body_fields},
            },
        )
        run.raise_for_status()
        data = run.json()
        if data.get("status") == "BLOCKED":
            raise ValueError(f"Monid blocked the run: {data.get('reason')}")
        if data.get("status") != "COMPLETED":
            # Accepted asynchronously: poll until terminal, then read its output.
            data = self._wait(data["runId"])
        self._download(_find_artifact(data.get("output")), out)

    def _wait(self, run_id: str) -> dict[str, Any]:
        while True:
            response = self._client.get(f"{BASE_URL}/v1/runs/{run_id}", headers=self._auth())
            response.raise_for_status()
            data = response.json()
            if data.get("status") in ("COMPLETED", "FAILED", "BLOCKED", "STOPPED", "TIMED_OUT"):
                return data
            time.sleep(0.5)

    def _download(self, url: str, out: Path) -> None:
        response = self._client.get(url)
        response.raise_for_status()
        out.write_bytes(response.content)
