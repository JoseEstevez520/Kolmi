# Lesson videos

An admin turns a course page into a narrated video. The model writes the **plan** (narration and
what is drawn) in OpenUI Lang; everything after that is code, so the cost of a video is one short
model call, a voice and a render.

```
course page ──► plan_educational_video ──► video_jobs (planned) ──► render_educational_video ──► queued
                  model + catalogue prompt                                     │
                  real OpenUI parser + limits                                  ▼
                  (errors go back to the model)              video worker (own container)
                                                             1. plan re-checked
                                                             2. layout in headless Chrome   ← fails before any voice is paid for
                                                             3. voice, sentence by sentence (provider by config)
                                                             4. render with HyperFrames
                                                             5. mix mastered to -16 LUFS, file gate
                                                             6. MP4 into the private `videos` bucket
                                                                           │
                                          get_video_job ◄── done: short-lived link   (nothing is published by itself)
```

## Layers

| Layer | Where | What it owns |
|---|---|---|
| Plan | `video/src/catalog`, `backend/app/agents/video.py` | The OpenUI Lang catalogue (a `Video` of `Scene`s; base parts and per-subject sets), its limits, the prompt generated from it, the retry loop |
| Check | `video/src/validate.js` → `backend/app/video/validator.js` | OpenUI's own parser plus the limits, run in the API with MiniRacer (no Node there) |
| Voice | `backend/app/video/voice.py` and providers | One interface, chosen by `video_voice_provider`: `piper` (local), `google`, `monid`, `fake`. See [video-voice.md](video-voice.md) |
| Draw | `video/` (Vue + elastic-ui + the OpenUI renderer) | The page HyperFrames captures; theme tokens in `video/src/theme.css` |
| Render | `backend/app/video/render.py`, `worker.py` | Layout check, HyperFrames (pinned 0.10.46), audio mastering and gate, upload |
| Kolmi | `backend/app/actions/video.py`, `video_jobs`, `video/material.py` | Four actions, the job table, the private bucket |

Subjects add parts without touching the core (`programming`: Array, Transform; `maths`:
Equation, Plot). Nothing in the video is required: a scene may be a single heading.

## Actions

All admin only, all offered to the chat and the MCP. None publishes.

- `plan_educational_video` — reads a page, or the pages under a course, a group or a topic, and saves a `planned` job.
- `render_educational_video` — queues it (needs confirmation in the chat; at most 3 jobs wait, else 409).
- `get_video_job` — status, stage, what each stage measured, the error, and a link once done.
- `publish_educational_video` — the one explicit step that places a done job's MP4 on a course, a group or a topic (needs confirmation in the chat; copies it into the `files` bucket like an uploaded course video).

Planning, rendering and following never publish a video. Uploading a course video by hand is the
existing `add_route_video` flow (Admin → Content).

## Running the worker

The API container is small on purpose (384 MB); a render needs a browser, FFmpeg and a voice.
The worker is its own opt-in service: `docker compose --profile video up -d video-worker`
(`deploy/video.Dockerfile`; **never built in CI or by the author, no Docker was available: the
first build is the test**). Apply `supabase/migrations/20261217130000_video_jobs.sql` first.
Outside Docker: `npm ci && npm run build` in `video/`, then `python -m app.video.worker` with FFmpeg,
Node and Chrome (`hyperframes browser ensure`) on the machine.

## What was verified, and how

Run on the author's VM (no GPU, shared CPU, Piper voice, Nebius-hosted DeepSeek for the plan):

- A page → plan → job → worker → MP4 with the real model, the real parser, Piper and HyperFrames:
  a 62.5 s video from a ~250-word page, plan in one attempt (1,546 input / 2,359 output tokens
  billed by the API), render 181 s (3x real time, while another job was running), 0 silences,
  A/V lengths within 7 ms, loudness −16.05 LUFS, true peak −3.5 dBTP, file decodes cleanly.
- Two renders of the same composition produce identical frames (`ffmpeg -f framemd5`).
- The layout check caught a real bug (every plan reported an overflow because the renderer's
  wrapper had no height) and rejects plans that do not fit before voice is paid for.
- The renderer's own mix measured −13.7 LUFS from clips at −16: the level is set last, on the
  real file.
- Tests: `backend` 855+ (FFmpeg-backed worker and gate tests included), `video` `npm test`.

**Not verified:** nobody has listened to the narration or judged the Piper voice's quality; the
Google and Monid voice providers were never called live; Docker image; the worker under load or
with several renders; subtitles; videos longer than ~2 minutes; `hyperframes lint` reports
library-internal `Date.now`/`requestAnimationFrame` findings in the bundled page (the render
ignores them; determinism is shown by the frame comparison above, not by lint).

## Known gaps

- elastic-ui has no static code block (its copy button and caption are web chrome) and no
  math typesetting; the video theme hides the button. They belong in elastic-ui.
- Plans can repeat their narration as bullets (the redundancy principle); the planner prompt
  and the educational criteria discourage it, nothing enforces it.
- Language: the voice speaks the class language; a page in another language is read in it.

## Model cost: the same video four ways (baseline, old catalogue)

Measured with the API's own `usage` (Nebius Token Factory, `deepseek-ai/DeepSeek-V4.1-Flash-1017`, temperature 0, 2
repetitions per cell, `video/bench`). Money at DeepSeek's list price for its flash model ($0.30 / $1.20 per 1M tokens, cached
input $0.006; Nebius' own price could not be read, so it is not used). Retries are billed. **The OpenUI arm was measured with the
earlier scenes-and-parts catalogue, which has since been replaced by beats and stable pieces: repeat arm (a) before quoting it.**

| Lesson | (a) OpenUI Lang | (b) same plan as JSON | (c) HyperFrames HTML by hand | (d) Remotion TSX |
|---|--:|--:|--:|--:|
| programming-map, total tokens | 4,665 | 5,847 (1.25x) | 144,223 (31x), 0% valid | 36,592 (7.8x) |
| programming-map, money | $0.0027 | $0.0026 (0.99x) | $0.113 (42x) | $0.040 (15x) |
| maths, total tokens | 3,074 | 3,847 (1.25x) | 135,095 (44x), 0% valid | 26,641 (8.7x) |
| maths, money | $0.0019 | $0.0022 (1.17x) | $0.109 (57x) | $0.027 (14x) |

What it says, and does not: against writing HyperFrames HTML or Remotion code by hand the compact plan is 8x to 44x cheaper in model
tokens, and the hand-written HyperFrames arm never produced a file that passed `hyperframes lint` in 3 tries. Against the same plan as
JSON the advantage is small (1.25x in tokens, about 1x in money, because the JSON arm needed fewer retries): the gain over JSON is
not the headline. The headline "about 1/5" holds against hand-written code, not against JSON. Caveats: one model, a reasoning model
(output tokens include its reasoning, 40-55%), temperature 0 so repetitions barely vary, two lessons, two repetitions. Voice and render
costs are separate (Piper is free; the render is CPU time, about 4x real time on a small VM). Generative-video models bill per second
and are priced apart in the report (`node bench/report.mjs`), with cited prices.
