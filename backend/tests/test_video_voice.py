"""Tests for the video voice layer: sentence splitting, timing, and provider selection/shaping."""

from __future__ import annotations

import base64
import json
from types import SimpleNamespace

import httpx
import pytest

from app.config import Settings
from app.video import fake, google, monid, voice


def settings(**overrides) -> SimpleNamespace:
    """A stand-in for ``config.Settings`` carrying the voice fields a provider reads."""
    base = dict(
        video_voice_provider="piper",
        piper_voice_dir="",
        piper_voice_name="es_ES-davefx-medium",
        google_tts_api_key="",
        google_tts_voice="",
        monid_api_key="",
        monid_provider="elevenlabs",
        monid_endpoint="text-to-speech",
        monid_voice_id="",
    )
    base.update(overrides)
    return SimpleNamespace(**base)


# --- sentence splitting ----------------------------------------------------------------

@pytest.mark.parametrize(
    "text, expected",
    [
        ("Hola mundo. Segunda frase.", ["Hola mundo.", "Segunda frase."]),
        ("Hola. ¿Cómo estás? ¡Muy bien!", ["Hola.", "¿Cómo estás?", "¡Muy bien!"]),
        ("One. Two? Three!", ["One.", "Two?", "Three!"]),
        ("No trailing punctuation", ["No trailing punctuation"]),
        (
            "El Dr. García llegó. La Sra. López también.",
            ["El Dr. García llegó.", "La Sra. López también."],
        ),
        (
            "Usamos frutas, e.g. manzanas. Luego seguimos.",
            ["Usamos frutas, e.g. manzanas.", "Luego seguimos."],
        ),
        ("El valor es 3.14. Eso es pi.", ["El valor es 3.14.", "Eso es pi."]),
    ],
)
def test_split_sentences(text, expected):
    assert voice.split_sentences(text) == expected


def test_split_sentences_never_returns_empty():
    assert voice.split_sentences("") == []
    assert voice.split_sentences("   \n\t ") == []
    for sentence in voice.split_sentences("Uno.  Dos.   Tres."):
        assert sentence != ""
        assert sentence == sentence.strip()


# --- speak() cue arithmetic with the fake provider -------------------------------------

@pytest.mark.skipif(not (voice.ffmpeg_available() and voice.ffprobe_available()),
                    reason="ffmpeg/ffprobe not available")
def test_speak_cue_arithmetic(tmp_path):
    text = "Hola, mundo. ¿Cómo estás hoy? ¡Muy bien, gracias!"
    speech = voice.speak(fake.FakeProvider(), text, tmp_path, language="es", gap=0.25)

    sentences = voice.split_sentences(text)
    durations = [fake.duration_of(s) for s in sentences]

    expected_cues = [0.0]
    for i in range(len(sentences) - 1):
        expected_cues.append(expected_cues[-1] + durations[i] + 0.25)

    assert len(speech.cues) == len(sentences)
    assert speech.cues == pytest.approx(expected_cues, abs=1e-3)

    total = sum(durations) + 0.25 * (len(sentences) - 1)
    assert speech.duration == pytest.approx(total, abs=1e-2)
    assert speech.path.exists()
    assert speech.path.suffix == ".wav"


@pytest.mark.skipif(not (voice.ffmpeg_available() and voice.ffprobe_available()),
                    reason="ffmpeg/ffprobe not available")
def test_speak_no_sentences_raises(tmp_path):
    with pytest.raises(ValueError):
        voice.speak(fake.FakeProvider(), "   ", tmp_path)


# --- provider selection ----------------------------------------------------------------

def test_get_voice_default_provider_is_piper():
    assert Settings.model_fields["video_voice_provider"].default == "piper"


def test_get_voice_fake():
    provider = voice.get_voice(settings(video_voice_provider="fake"))
    assert isinstance(provider, fake.FakeProvider)


def test_get_voice_unknown_provider():
    with pytest.raises(ValueError, match="video_voice_provider"):
        voice.get_voice(settings(video_voice_provider="edge"))


def test_get_voice_google_missing_key():
    with pytest.raises(ValueError, match="google_tts_api_key"):
        voice.get_voice(settings(video_voice_provider="google"))


def test_get_voice_monid_missing_key():
    with pytest.raises(ValueError, match="monid_api_key"):
        voice.get_voice(settings(video_voice_provider="monid"))


def test_get_voice_piper_missing_dir():
    with pytest.raises(ValueError, match="piper_voice_dir"):
        voice.get_voice(settings(video_voice_provider="piper"))


def test_get_voice_piper_missing_model(tmp_path):
    with pytest.raises(ValueError, match="piper"):
        voice.get_voice(settings(piper_voice_dir=str(tmp_path)))


# --- google request shaping ------------------------------------------------------------

def test_google_request_shape(tmp_path):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["key"] = request.headers["x-goog-api-key"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"audioContent": base64.b64encode(b"MP3DATA").decode()})

    provider = google.GoogleProvider(
        settings(google_tts_api_key="KEY", google_tts_voice="es-ES-Standard-A"),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    out = tmp_path / "clip"
    provider.synth_sentence("Hola.", out, language="es")

    assert seen["url"] == "https://texttospeech.googleapis.com/v1/text:synthesize"
    assert seen["key"] == "KEY"
    assert seen["body"]["input"] == {"text": "Hola."}
    assert seen["body"]["voice"] == {"languageCode": "es-ES", "name": "es-ES-Standard-A"}
    assert seen["body"]["audioConfig"] == {"audioEncoding": "MP3"}
    assert out.read_bytes() == b"MP3DATA"


def test_google_default_voice_from_language(tmp_path):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["voice"] = json.loads(request.content)["voice"]
        return httpx.Response(200, json={"audioContent": base64.b64encode(b"X").decode()})

    provider = google.GoogleProvider(
        settings(google_tts_api_key="KEY", google_tts_voice=""),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    provider.synth_sentence("Hi.", tmp_path / "clip", language="en")
    assert seen["voice"]["name"] == "en-US-Standard-A"


# --- monid request shaping -------------------------------------------------------------

def test_monid_request_shape_and_download(tmp_path):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/run":
            seen["auth"] = request.headers["authorization"]
            seen["run"] = json.loads(request.content)
            return httpx.Response(200, json={
                "runId": "01RUN",
                "status": "COMPLETED",
                "output": {"audio": {"download_link": "https://cdn.monid.ai/audio.mp3"}},
            })
        if request.url.path == "/audio.mp3":
            return httpx.Response(200, content=b"AUDIO")
        raise AssertionError(f"unexpected request {request.url}")

    provider = monid.MonidProvider(
        settings(monid_api_key="MKEY", monid_voice_id="voice-1"),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    out = tmp_path / "clip"
    provider.synth_sentence("Hola.", out, language="es")

    assert seen["auth"] == "Bearer MKEY"
    assert seen["run"]["provider"] == "elevenlabs"
    assert seen["run"]["endpoint"] == "text-to-speech"
    assert seen["run"]["input"] == {"body": {"text": "Hola.", "voice_id": "voice-1"}}
    assert out.read_bytes() == b"AUDIO"


def test_monid_blocked_run_raises(tmp_path):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"runId": "01", "status": "BLOCKED", "reason": "no funds"})

    provider = monid.MonidProvider(
        settings(monid_api_key="MKEY"),
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    with pytest.raises(ValueError, match="no funds"):
        provider.synth_sentence("Hola.", tmp_path / "clip", language="es")
