# Video adapter experiment

This is a local feasibility experiment, not a Kolmi feature. It reuses Kolmi's existing
OpenUI subset parser to compile `Page([Title(...), Code(...), Array(...)])` into one
six-second HyperFrames composition. `map.openui` is a programming example. The catalogue
is intentionally small; other subjects need their own validated parts. It does not use
elastic-ui and is not a product UI or a replacement for the course catalogue.

Run from the repository root with Python 3, Node 22+, FFmpeg and FFprobe:

```sh
mkdir -p /tmp/kolmi-video
python3 experiments/video/adapter.py experiments/video/map.openui /tmp/kolmi-video/index.html
npx --yes hyperframes@0.10.46 lint /tmp/kolmi-video
npx --yes hyperframes@0.10.46 render /tmp/kolmi-video --output /tmp/kolmi-video/map.mp4 --fps 24
python3 -m unittest discover -s experiments/video -v
```

The composition loads GSAP from a CDN, so rendering requires network access. The adapter
escapes text and rejects unrecognised parts but is not hardened for untrusted input or
production use. Optionally pass measured durations after the output path, one per part, with matching
`voice0.mp3`, `voice1.mp3`, etc. beside the output. Each part fades in as its clip starts;
this tests phrase boundaries, not word alignment. A separate Kolmi action drafts scenes
from one Markdown page; it does not call this compiler. There is no integrated speech,
render job, storage, or publishing flow. Do not expose this
compiler as an endpoint. Model and TTS usage would incur provider charges, while rendering
requires CPU, browser, disk and time; no end-to-end cost has been measured. HyperFrames
reports optional usage telemetry; consult its CLI settings before running it.

OpenUI's official parser is used by Kolmi's frontend; this experiment reuses the backend's
existing limited parser, not the official parser. OpenUI documents component libraries and
model prompts at https://www.openui.com/docs/openui-lang/overview. HyperFrames documents
its CLI at https://github.com/heygen-com/hyperframes/blob/main/docs/developers/cli.mdx.
A production integration still needs a validated catalogue, real course context, measured
speech durations, reliable audio/scene synchronization, isolated bounded render workers,
a registered action with appropriate roles and tests, and an explicit publication step.

The local narrated trial used Microsoft Edge TTS on a public example, then measured each MP3
with ffprobe. It is not a configured production voice provider. The rendered 14.583-second
MP4 contains 350 video frames and AAC audio. Visual transitions were reviewed at 1 and 12
seconds; precise word-level synchronization and listening review are not verified.

## Narrated pipeline (`pipeline.py`)

`plan.example.json` has the shape `plan_educational_video` returns (written by hand: no
model key was configured, so that action was only exercised with a fake model in
`backend/tests/test_video_plan.py`). Needs `edge-tts`, FFmpeg/FFprobe and network:

```sh
python3 experiments/video/pipeline.py experiments/video/plan.example.json /tmp/kolmi-video2
npx --yes hyperframes@0.10.46 lint /tmp/kolmi-video2
npx --yes hyperframes@0.10.46 render /tmp/kolmi-video2 --output /tmp/kolmi-video2/plan.mp4 --fps 24
```

Measured on the example (3 scenes, programming: `map`, code, arrays): 20.4 s of narration,
render 45 s on a software-GL VM (about 2x real time), 508 KB MP4, 490 video frames and AAC
audio of the same length. Frames at 1, 4, 9, 11, 14 and 19 s were reviewed: each part
appears at its sentence boundary (Edge TTS `SentenceBoundary`), so sync is per sentence,
not per word. Lint reports 0 errors and 3 style warnings (scenes should be sub-compositions).
Not verified: listening quality, long videos, concurrent renders, and any Kolmi action that
runs the pipeline. Edge TTS is an unofficial endpoint of Microsoft Edge: a production
voice needs a supported provider.
