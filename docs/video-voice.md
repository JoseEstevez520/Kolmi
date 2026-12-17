# Video voice (text-to-speech)

The narrated-video generator reads its narration out loud with a pluggable voice provider, picked
by `VIDEO_VOICE_PROVIDER`. `backend/app/video/voice.py` splits the narration into sentences,
synthesizes each one separately, measures every clip's length with ffprobe, joins them with a
short silence between sentences (ffmpeg), and returns `cues` — the start second of each sentence —
from those **measured** durations. Sync never depends on a provider's own timestamps.

## Picking a provider

| Provider | Where it runs | Cost | Voice |
|---|---|---|---|
| `piper` (default) | Local CPU | Free | es_ES-davefx-medium |
| `google` | Google Cloud API | ~US$4 / 1M chars (Standard) | es-ES Standard / Neural2 |
| `monid` | Monid pay-per-call API | per tool (e.g. ~$0.04–$0.08 / 1K chars) | ElevenLabs etc. |
| `fake` | Local | Free | silent, deterministic (tests) |

`piper` is the default because it is free, local and privacy-preserving; it needs the voice model
downloaded and the optional `piper-tts` package installed. `google` and `monid` are for classes
that prefer a cloud voice. `fake` is for tests only.

## Settings

All optional; empty keys leave a provider unconfigured. Picking an unconfigured provider raises a
`ValueError` that names the missing setting.

| Variable | Default | Meaning |
|---|---|---|
| `VIDEO_VOICE_PROVIDER` | `piper` | `piper`, `google`, `monid` or `fake` |
| `PIPER_VOICE_DIR` | *(empty)* | Directory holding the voice's `.onnx` and `.onnx.json` |
| `PIPER_VOICE_NAME` | `es_ES-davefx-medium` | The voice in that directory |
| `GOOGLE_TTS_API_KEY` | *(empty)* | Google Cloud TTS API key |
| `GOOGLE_TTS_VOICE` | *(empty)* | Voice name; empty picks one from the narration language |
| `MONID_API_KEY` | *(empty)* | Monid Bearer key |
| `MONID_PROVIDER` | `elevenlabs` | The Monid tool provider |
| `MONID_ENDPOINT` | `text-to-speech` | The Monid tool endpoint |
| `MONID_VOICE_ID` | *(empty)* | Voice id for the tool; empty uses the tool's default |

The ffmpeg/ffprobe binaries come from the `FFMPEG`/`FFPROBE` environment variables, or `PATH`.

```bash
# Piper (local): install the engine, then the voice, then set the directory.
pip install -r requirements-video.txt
python scripts/fetch_voice.py voices/
# .env: VIDEO_VOICE_PROVIDER=piper  PIPER_VOICE_DIR=voices
```

## Licences

- **Piper engine** ([OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl)): GPL-3.0-or-later,
  and it embeds [espeak-ng](https://github.com/espeak-ng/espeak-ng) (also GPL-3.0). This is a
  copyleft caveat to keep in mind before distributing a bundled build.
- **Piper voice** `es_ES-davefx-medium`: CC0, per its
  [model card](https://huggingface.co/rhasspy/piper-voices/blob/main/es/es_ES/davefx/medium/MODEL_CARD)
  (dataset [OHF-Voice/voice-datasets](https://github.com/OHF-Voice/voice-datasets), CC0).
- **Google / Monid**: services — no code ships. Voice output is governed by each provider's own
  terms of service.

## Measured (Piper, on this build VM)

Measured with `piper-tts` 1.9.2 and the `es_ES-davefx-medium` voice, 3 real Spanish sentences
(60 / 50 / 55 characters):

- **Install size**: ~211 MB of site-packages (onnxruntime 78 MB, `piper_tts` 49 MB including
  espeak-ng data, numpy 43 MB + 23 MB).
- **Voice model**: 63.2 MB (`.onnx`) + 6.2 KB (`.onnx.json`).
- **Load time**: ~1.0 s.
- **Peak RSS**: ~657 MB.
- **Real-time factor**: ~0.33 (9.65 s of audio in 3.2 s — about 3× faster than real time).
- **Output**: 22,050 Hz mono PCM wav; non-silent (mean −17.2 dB, max −0.0 dB). Duration is
  plausible (~16 characters/s). There is no local transcription tool on the VM, so **speech
  intelligibility was not judged**.

## Costs

- **Piper**: free; the only cost is CPU/RAM and the ~64 MB voice download.
- **Google**: Standard voices US$4 per 1M characters (first 4M free/month); Neural2 US$16 per 1M
  (first 1M free/month) — <https://cloud.google.com/text-to-speech/pricing>.
- **Monid**: `elevenlabs/text-to-speech` is listed at $0.04–$0.08 per 1K characters, from one
  Monid balance — <https://monid.ai/tools/speech>.

## Verified vs not

- **Verified on this VM**: sentence splitting; `speak()` cue arithmetic (fake provider, measured
  with ffprobe/ffmpeg); Piper real synthesis (RTF, RAM, duration, non-silence); Google and Monid
  request/response shaping against a mocked httpx transport.
- **Not verified**: Google and Monid live calls (no keys available). The Monid client is written
  against the documented API shape only and is **UNVERIFIED against the live API** — its tool
  input schema may need adjusting to what `monid inspect` returns for the chosen endpoint.
- **Not judged**: Piper output intelligibility (no local transcription tool).
