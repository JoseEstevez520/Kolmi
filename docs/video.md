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

## Model cost, measured with the API's own `usage`

Nebius Token Factory, `deepseek-ai/DeepSeek-V4.1-Flash-1017` (a reasoning model: output tokens include its thinking), temperature 0,
3 lessons x 3 repetitions per cell, validated by the real parser (OpenUI and JSON arms) or by the spec's own shape checks. Money at
DeepSeek's list price for its flash model ($0.30 / $1.20 per 1M tokens): Nebius' price could not be read. Retries are billed, and so is the reasoning: the figures are the API's `usage` (prompt + completion tokens, where completion
includes the thinking), summed over every attempt; the answer-only row is shown because it is the one that flatters a compact format.
Source: `video/bench` (`node bench/report.mjs`).

**With the current catalogue (beats and stable pieces), repeated 2026-12-17:**

| | (a) OpenUI Lang plan | (b) the same plan as JSON | (e) the reference series' `.mjs` spec |
|---|--:|--:|--:|
| **billed** tokens per video: input + output **including reasoning**, retries included | 7,627 | 10,980 (1.4x) | 26,718 (3.5x) |
| of which the model's answer only (output without reasoning) | 1,213 | 1,881 (1.6x) | 2,891 (2.4x) |
| reasoning as a share of the billed output | 76% | 69% | 86% |
| passed the gate on the first attempt | 8 / 9 | 6 / 9 | 5 / 9 |
| mean money per video | $0.0064 | $0.0073 (1.1x) | $0.0247 (3.9x) |

Static size of the same finished video (`dom-leer`, counted by the API as input): the series' own `05-dom-leer.mjs` 1,602 tokens (4,404
characters), this repo's first `.oui` 1,725 (4,913), and after compaction 1,419 (4,002): inherited pieces (a beat that lists none keeps the
previous beat's), a lit line as a plain number and bare element ids that light the same element in every piece (`"a"` instead of
`"tree.a"` and `"page.a"`). So the finished artifact is about as long as the series' format, 11% shorter once compacted. What costs
tokens is not the artifact but the writing of it (mostly the model thinking before it writes): with the series' format the model must also invent coordinates, sizes and helper calls
(3.5x the tokens in the same conditions), which the plan leaves to the engine. Caveats: one model, one provider, 9 runs per arm,
temperature 0; arm (e)'s gate only checks shape and bounds (weaker than ours); (e) and (a) were asked for a video of about a minute and a half.

**With the earlier scenes-and-parts catalogue (replaced since), against writing the video as code by hand (2 repetitions, 2 lessons):**

| | (a) OpenUI Lang | (c) HyperFrames HTML by hand | (d) Remotion TSX |
|---|--:|--:|--:|
| programming-map, tokens | 4,665 | 144,223 (31x), never passed `hyperframes lint` in 3 tries | 36,592 (7.8x) |
| maths, tokens | 3,074 | 135,095 (44x), same | 26,641 (8.7x) |

Those hand-written arms asked for a simpler deliverable (3 to 5 static scenes), so they understate what an animated video of beats would
cost them. Not repeated with the new catalogue. Voice and render costs are separate (Piper is free; the render is CPU time, about 4x real
time on a small VM). Generative-video models bill per second and are priced apart in the report, with cited prices.

**Related work on exactly this question.** Huang, *Shorter Is Not Cheaper: A Controlled Comparison of Declarative Animation
Specifications and Free-Form Code for LLM-Generated Explanations* (arXiv:2610.32129, 23 Oct 2026), compares a declarative animation format
with free-form HTML/JS pages across Claude models and Qwen3-14B. From its abstract (read at the source): the specifications were 25-48%
shorter in answer tokens (output excluding reasoning); the Claude models reasoned far more before writing specifications (for the two
larger ones, from 15-20% to 85-88% of generations); with reasoning on, total output fell significantly only for the largest Claude model;
specifications were valid on the first attempt in 85-95% of cases and free-form pages after one repair round in 95-100%. The per-model
tables were not checked here. Our numbers are one model (DeepSeek V4.1 Flash, which reasons in every call) and a different gap, but
point the same way on one thing: the answer-only saving (here 1.6x to 2.4x) is smaller once reasoning is billed (1.4x to 3.5x here,
because the free-form arm also reasons more), so count the total. First-attempt pass rate here: 8/9 plans, against 6/9 for the JSON form and 5/9 for
the series' format.
