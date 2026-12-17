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
                                                             3. voice, beat by beat (provider by config), one mixed track with light effects
                                                             4. render with HyperFrames
                                                             5. mix mastered to -16 LUFS, file gate
                                                             6. MP4 into the private `videos` bucket
                                                                           │
                                          get_video_job ◄── done: short-lived link   (nothing is published by itself)
```

## Status and open decisions (written 2026-12-17, branch `t3/openui-hyperframes-videos`)

Done and tested here: the plan format and its checks, the engine (layout, motion, focus, identity, composition), the base and engine pieces
(`Chart`, `Timeline`, `Compare`, `Diagram`), the worker (voice, layout gate, render, audio gate, contact sheet, upload), the actions, the web
flow (against a mocked API), the `Image` piece with its sourcing of free-licence images, and 15 generated videos in `video/examples/gallery`.
The image path was run end to end twice (a Rome page and a cell page, below). **Not done:** a Docker build of the worker, a run against a real Supabase,
listening to any voice, the web flow on a real server.

Decisions that are Jose's, not taken by the agent:
1. **Where video pieces live.** AGENTS.md says UI pieces belong to elastic-ui; the stage's pieces (cells, charts, timelines...) are drawn
   by the video engine in `video/`, not by elastic-ui, because a moving stage is not the web app's UI. If they should become an elastic-ui
   package instead, that is a separate piece of work.
2. **Which voice goes to production** (local Piper, Google, Monid): nobody has listened to any of them.
3. **Name of the standalone package** (research: `reelbake`, then `scenepress`, `stagereel`; `wagglereel` is free in the registries but the
   "Waggle" prefix is a crowded brand). Nothing was created.
4. **A test environment** (Supabase project plus Docker) to run the flow end to end before it touches the production one.
5. **A listening pass and a design pass** on the gallery before announcing anything.

## Layers

| Layer | Where | What it owns |
|---|---|---|
| Plan | `video/src/catalog`, `backend/app/agents/video.py` | The OpenUI Lang catalogue (a `Video` of screens of beats; base pieces, engine pieces and per-subject sets), its limits, the prompt generated from it, the retry loop |
| Check | `video/src/validate.js` → `backend/app/video/validator.js` | OpenUI's own parser plus the limits, run in the API with MiniRacer (no Node there) |
| Voice | `backend/app/video/voice.py` and providers | One interface, chosen by `video_voice_provider`: `piper` (local), `google`, `monid`, `fake`. See [video-voice.md](video-voice.md) |
| Draw | `video/src/engine` (plain DOM + GSAP, no UI framework) | Lays out and animates the plan's pieces on the page HyperFrames captures; theme tokens in `video/src/theme.css`. Video pieces are not elastic-ui parts: a moving stage is not the web app's UI (decided by the owner) |
| Render | `backend/app/video/render.py`, `worker.py` | Layout check, HyperFrames (pinned 0.10.46), audio mastering and gate, upload |
| Kolmi | `backend/app/actions/video.py`, `video_jobs`, `video/material.py` | Four actions, the job table, the private bucket |

Subjects add pieces without touching the engine (`programming`: Transform; `maths`: Equation, Plot). Nothing in a video is required.

## Images

A video may show real images where they help (a photo, a map, a diagram, a screenshot), never as
filler. Sources, in order: (1) images attached to the course material — `files` rows with an image
mime on the node or its pages, read from the `files` bucket; (2) Wikimedia Commons; (3) Openverse.
Only free licences are kept — CC0, public domain, CC BY, CC BY-SA; anything NC, ND or unknown is
dropped, and images are never AI-generated for real facts. The author and licence are kept and
shown on screen ("Photo: …, CC BY-SA 4.0, Wikimedia Commons").

The planning model is asked for up to 3 search queries (in the page's language and in English) for
images that would genuinely help understand this page, or none; candidates are gathered from the
three sources (deduplicated, capped at about 12), and the optional configured vision model keeps
only the accurate and useful ones (at most 6). If no vision model is set, the licence-filtered
candidates are kept by their title and description. The plan references an image as
`Image("<id>", "<short caption>")` with an id it was given (`file:<id>`, `commons:<title>`,
`openverse:<uuid>`), and an invented id fails the validator like any error. Failing to find images
never fails the plan.

What is stored on the job: for each id the plan actually uses, `stages.images` holds its title,
description, size, licence, author, origin and where to download it; the worker downloads it into
the private `videos` bucket under `jobs/<id>/images/<n>.<ext>` (or reuses that stored copy, so a
re-render is offline and reproducible) and hands the file and its credit to `render.prepare`, which
copies it into the page as `images/<n>.<ext>`. Downloads are bounded (8 MB, JPEG/PNG/WebP by magic
bytes, and a pixel limit from the header), and a failed download fails the job naming the id.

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

## What the engine does by itself

The plan says what is told, shown and lit; the engine decides how it looks and moves. Rules every piece inherits, including those of
future sets (`video/src/engine`): a **stable identity** (a piece keeps its place by its statement name; inside a piece its elements are
compared by identity, so cells swap and hop, an inserted one enters, a removed one leaves and numbers count to the new value); a
**composition** per screen (code on the left and pieces beside it; otherwise one piece centred and scaled up, or two pieces in two columns);
**construction by nature** (code and console text are written, lines and strokes are drawn, bars grow, elements of a piece enter one after
another); **focus** (when a beat lights something in a piece, the rest of that piece dims); the first sentence's pieces enter when its
voice starts, not at frame 0. Pieces: `Cells`, `Vars`, `Table`, `Tree`, `Browser`, `List`, `Console`, `Note` and `Code` (base) and, for the
educational domain, `Chart`, `Timeline`, `Compare`, `Diagram`, plus the `programming` and `maths` sets. **Not built: an `Image` piece** (a
screenshot or photo with zones that light and zoom): a model cannot name a zone without guessing coordinates, and an image needs an asset
path from the course's files into the worker; only whole-image highlighting would be reliable.

## What was verified, and how

Run on the author's VM (no GPU, shared CPU, Piper voice, Nebius-hosted DeepSeek for the plans). Not run against any Supabase project or server.

- A page, then a plan from the model, a job, the worker and an MP4, with the real parser, Piper and HyperFrames: 14 videos of 27 to 90 s in
  `video/examples/gallery` (open `index.html`). Each passes the gates (level -16 LUFS, no silence over 1 s, audio and video within 20 ms).
  Render time is about 3 to 4 times the video's length at 1080p.
- A reference study video recreated from OpenUI Lang and compared beat by beat with the original (mean SSIM 0.965): `video/examples/dom-leer`.
- Two renders of the same composition give identical frames. The layout is validated twice: the engine's own layout without a browser (inside
  the validator, so the model can correct it) and the page measured in headless Chrome before any voice is paid for.
- **Plans from a cheap model, no hand edits** (DeepSeek V4.1 Flash on Nebius; `backend/scripts/gen_check.py`): over 20 course and general
  pages x 2 repetitions, **33 of 40 (82%) passed the validator on the first attempt and all 40 passed within three**; the browser layout was
  clean in every first-attempt pass. After the engine and prompt fixes of that session, on pages not used to tune them, 9 of 10 passed the
  first time. With Gemini (the app's production model, 5 pages, 1 repetition each) 4 of 5 passed the first time, with a third of the tokens.
  Adding the four generic pieces lowered first-attempt success (about 40 to 60% on 5 pages x 2 over four rounds) while the model learned
  to use them (it used a new piece in every video); the failures are mostly text limits that the next prompt/limits round tunes.
- **Images, end to end** (`backend/scripts/render_page.py`; DeepSeek V4.1 Flash plans, Gemini 3.8 Flash as the vision check, Wikimedia
  Commons): the model chose queries, Commons returned candidates, Gemini looked at each image (it rejected a Holy Roman Empire map for the
  Roman Empire and a plant-cell diagram for an animal-cell lesson), the plan used the kept images, the worker stored the credit with the
  job and the video shows the photo, a short caption and "Photo: author, licence, Wikimedia Commons". Rome used a public-domain statue of
  Augustus; the cell video a public-domain diagram. Things the run exposed and fixed: the validator got the image list as an object instead
  of JSON text (every plan with images failed, and the unit test used a fake that hid it); the provider could not fetch Commons URLs, so the
  judge sends the bytes inline; Commons' author field can be a paragraph, now cut to one line. Known rough edges: Openverse answered 429
  (rate limit) during the runs, so Commons carried both; a diagram's credit still reads "Photo:"; the cell diagram's labels are English in a
  Spanish video; a screen whose first beats show only the image keeps the space of the pieces added later, leaving the right half empty at
  first; sourcing is a model-chosen query, so a page may end with no image (the cell run once found none) and the video is then made
  without one, as designed.
- Tests: `backend` 910, `video` 71, bench 25; the web flow was run only against a mocked API (screenshots in `docs/video-ui`).

**Not verified:** nobody has listened to a voice (levels and silences are measured, quality is not judged); the Google and Monid voices
were never called; the worker image (`deploy/video.Dockerfile`) was never built (no Docker here); no run against a real Supabase (buckets,
`files` and `video_jobs` rows, signed links); mobile legibility was designed (type scaled up for a lone piece) but not measured on a
phone; the web flow's Spanish strings were not screenshotted.

## To switch it on (nothing of this has been done)

1. Review and merge the branch (`t3/openui-hyperframes-videos`); it does not touch `main` until you do.
2. Apply `supabase/migrations/20261217130000_video_jobs.sql` (creates `video_jobs` and the private `videos` bucket).
3. Set the voice in `backend/.env` (`VIDEO_VOICE_PROVIDER=piper`, `PIPER_VOICE_DIR`, after `python backend/scripts/fetch_voice.py`), or Google/Monid keys.
4. `docker compose --profile video build video-worker && docker compose --profile video up -d video-worker` (first build untested).
5. In Admin → Content, open a course's videos dialog: make, confirm the render, then place the video on the node.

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
