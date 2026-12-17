# Video plan cost benchmark

A reproducible, measured comparison of what the **model** costs — in tokens and money — to turn
the same lesson into the same deliverable, four ways. It tests the hypothesis that Kolmi's compact
OpenUI Lang plan (arm a) produces a lesson video for about **1/5** of the usual cost. The hypothesis
is *not* assumed: the numbers are what they are, and the report says plainly when the advantage is
small or negative.

Every arm produces the same deliverable for 3–5 scenes of the same lesson, with the same
instruction: **the narration per scene + the visuals drawn while it is said**.

| arm | the model writes | system prompt | validated with |
|---|---|---|---|
| a | the plan in OpenUI Lang | `backend/app/agents/openui/video-<subject>.txt` (the real prompt the backend sends) | `validatePlan(source, subject)` — the real OpenUI parser |
| b | the same plan as JSON | a JSON schema derived from the same zod schemas, the same rules, an equivalent example | convert JSON → OpenUI, then the **same** `validatePlan` |
| c | a HyperFrames composition by hand | HyperFrames' own authoring guidance (`hyperframes@0.10.46`, vendored verbatim) | `npx hyperframes@0.10.46 lint <dir>` |
| d | a Remotion composition in TSX | Remotion's agent guidance (`remotion-markup` skill, vendored verbatim) | `tsc --noEmit` against real remotion types |

## Layout

- `run.mjs` — the runner (`--arms`, `--lessons`, `--reps`, `--model`, `--dry-run`, …).
- `report.mjs` — aggregates a results file and prints the markdown report.
- `lib/` — client, usage, arms, validation, JSON plan, aggregation, prices.
- `lessons/` — two real lessons of different shape (programming: map over an array; maths:
  completing the square), Spanish, ~200–300 words, plus `index.json` mapping each to its subject.
- `prices.json` — token prices (USD / 1M) and generative-video prices (USD / s), each with source
  URL and date checked. Unverifiable prices are `null` and print `n/a`.
- `prompts/` — the official HyperFrames and Remotion guidance, vendored verbatim (see
  `prompts/SOURCES.md`).
- `tests/` — `node --test`, with a fake in-process client; no API credits are spent.
- `results/`, `.work/`, `node_modules/` — git-ignored.

## Run it for real

```bash
cd video/bench
npm install                     # once: the `openai` client (the catalogue deps live in video/node_modules)

export BENCH_BASE_URL=https://api.deepseek.com   # any OpenAI-compatible base URL
export BENCH_API_KEY=sk-...                       # never committed; run.mjs never logs it
export BENCH_MODEL=deepseek-flash                 # or --model

node run.mjs --arms a,b,c,d --lessons programming-map,maths-complete-square --reps 5 --model deepseek-flash
node report.mjs                                  # latest results file, or pass a path
```

With no key, only `--dry-run` works: `node run.mjs --dry-run` runs the whole pipeline against a
deterministic in-process client (labelled `dry_run: true`, model `fake-model`).

Arms (c) and (d) install their checkers on first real use, into `bench/.work/` (git-ignored):
`npx hyperframes@0.10.46` and a Remotion scratch project (`remotion`, `@remotion/cli`, `react`,
`typescript`). They only type-check / lint — **never** `hyperframes render` or `remotion render`.

## What is recorded

Per call: `prompt_tokens`, `completion_tokens`, `total_tokens`, `reasoning_tokens` (if reported),
`cached_tokens` (if reported), latency. Per run: attempts (retries), final validity, and the
**system-prompt token share** — measured with one calibration call per (arm, subject) that returns
the API's own `prompt_tokens` for the system prompt, so it is an API-reported count, never a
tokenizer estimate. Usage always comes from the API's `usage` object. Raw results are JSON lines in
`results/<timestamp>.jsonl`.

## Experimental design

- **Same instruction, four formats.** The user message (the lesson + "write the narration and the
  visuals") is identical across arms. Only the system prompt differs: the format contract and, for
  (c)/(d), the timing rule.
- **Equal correctness criteria for (a) and (b).** Arm (b) is validated by converting the JSON to
  OpenUI source and running the exact same `validatePlan` as arm (a), so the limits checks are
  identical. The JSON schema itself is derived from the same zod schemas (`catalog/*.js`), and the
  (b) example is the same lesson as the (a) example, written as JSON.
- **Asymmetry, stated:** arms (c) and (d) hand-write the timeline, so their prompt carries an extra
  instruction — scene duration = round(narration characters / 15) seconds — and its tokens are
  counted in their input. Arms (a) and (b) do not need it: the renderer derives timings from the
  measured voice.
- **Money** is tokens × price from `prices.json`; a retry is billed too, so totals are summed over
  all attempts of a run. Where a price could not be verified against the vendor's page it is `null`
  and the report prints `n/a`, never a guess.
- **Generative-video models** (Veo, Sora, Runway, Kling) bill per second, so the report prices them
  separately as `price × lesson duration`; there is no token comparison there.

## Threats to validity

- **One model.** The result is a property of the model you point it at, not of "AI video" in
  general. A model that is bad at one format will inflate that arm's retries. Run several models.
- **Temperature.** Default 0 for reproducibility, but a model at 0 can still vary (and some
  providers ignore it). Reasoning models may re-sample regardless.
- **Reasoning tokens.** Thinking models bill `reasoning_tokens` inside completion tokens; the
  OpenUI vs JSON arms can trigger different amounts of thinking for the same content.
- **Prompt caching.** The system prompt (huge for c/d) is a prime caching target; `cached_tokens`
  is recorded when the provider reports it, but whether it is cached is workload-dependent, so
  cached vs uncached can swing the money a lot between a cold and a warm run.
- **Repetitions.** The first run is dominated by noise and the arms differ by small multiples.
  Use enough reps (≥ 5, ideally 10+) that the standard deviations overlap-or-not is meaningful; a
  ratio within one overlapping σ is not evidence of a difference.
- **Harness conventions.** Arms (c)/(d) must hand the harness files, so their prompt includes a
  fenced-block delivery convention a human would not use. Its tokens are counted, which is the
  conservative direction for the comparison (it inflates c/d slightly).
- **Validation ≠ a rendered video.** (c)/(d) are checked by lint / type-check, not by rendering;
  a passing lint can still look wrong, and this bench does not measure voice, render or review cost.
