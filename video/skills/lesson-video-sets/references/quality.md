# Quality criteria

What "good" means for a lesson video. Read this before you finish a plan. It separates what a
check can enforce from what you must judge by looking at the frames, and what is the theme's job
from what is the content's.

## Who enforces what, today

Each line below is marked with who enforces it in this package right now:

- `validator` — `src/validate.js`, run through `scripts/validate-plan.mjs`. It fails with a
  message the model can correct, so it is the first and only gate you run automatically.
- `layout check` — the overflow measure (`src/overflow.js`) and HyperFrames' own check, run in
  the browser once the page is drawn.
- `audio gate` — the worker that mixes and normalises the voice. Not built yet: treat every item
  marked `audio gate` as a requirement you write down for that worker, not as something that is
  already checked.
- `rubric` — your judgment (or a person's) by looking at frames or reading the plan. These have
  no automatic check.

Do not claim a check that does not exist. "The sound was normalised" is false today unless the
worker did it.

## Theme vs content

- **Theme-level** (changed by the "change the theme" workflow, lives in `src/theme.css`):
  colours, the ink-and-accent pairing, type scale, and the corner radius. They are not rules you
  apply per part; they are the look, swappable as a whole.
- **Content-level** (the plan): what appears on screen, when it appears, what is said, and how it
  is structured. This is what the plan and your judgment control.

## Script

- One idea per video, and one idea per scene. `rubric`
- One idea lasts 10–30 s, about 145 words per 60 s of narration. `rubric` (the `validator` caps
  narration to 380 characters a scene and the whole lesson to 120 s, but the 10–30 s beat is yours)
- Open with a question, then a concrete example before the definition. `rubric`
- Natural narration with a thread: no announcer tone, no unexplained jargon. `rubric` (the
  `validator` only rejects symbols that cannot be read aloud, not tone)
- A pause on the key idea. `rubric`
- On-screen text is labels and short phrases, never the narration read back verbatim. `rubric`

## Image

- Clean background; one ink and one accent; a single radius. `theme` for the values; `rubric` for
  not adding shadows, gradients or ornaments.
- A lone element is centred. `rubric` (the `layout check` catches overflow, not composition)
- Nothing appears from nowhere: a part transforms into view, and what leaves disappears in place,
  not off to a corner. `rubric` (the reveal is fixed by `src/timeline.js`; you control the order)
- Each change enters with the sentence that explains it, and nothing shows before its time. `rubric`
  (the `validator` only says the first part goes with the first sentence)
- No blur or decorative transitions; only real content on screen; credits outside the video. `rubric`

## Sound

- The voice is never covered. `audio gate`
- −16 LUFS integrated, true peak ≤ −1.5 dBFS (linear two-pass loudnorm). `audio gate`
- Soft effects only over something visible; almost no whooshes. `audio gate` + `rubric`
- Optional music ~18–24 dB under the voice, ducked before each sentence and recovering slowly;
  no pumping compressor. `audio gate`
- A per-language pronunciation list (in Spanish "IA" is written "ía"); every take checked against
  a transcription. `rubric`

## Review

- A contact sheet of every scene and change, looked at once. `rubric`
- No overflows. `layout check`
- No unintended silence over 1 s. `audio gate`
- Audio and video exactly the same length. `audio gate`
- The file decodes entirely. `audio gate`
- A person listens to it. `rubric` — and if nobody did, say so plainly.
- Label anything synthetic or unlistened: a dry run, a simulated timing, a "not heard" review.
  Never present it as a real rendered or listened output. `rubric`

## Subtitles

- Optional and configurable; the default is undecided — do not pick one for the person. `rubric`
- If present: no box, and broken by meaning, not by width. `rubric`

## How to apply it

Split the work into what a machine can check and what only a look can.

**(a) What code can check** — a validator or gate that fails with a message the model can
correct. Today this is the `validator` for text limits (narration, title, cells, code lines) and
the `layout check` for overflows. The contrast, minimum text size, audio-video sync, loudness and
duration checks belong to the same family and are expected in the `audio gate` (and a later
`layout check`) — write the plan so they would pass, but do not claim they ran.

**(b) What needs judgment** — a short rubric you apply by looking at frames: one idea, a concrete
example first, natural narration, nothing before its time, no decoration. These are `rubric`
items above. Score each one pass/fail with a quoted observation, not an opinion: name the frame
or line and what you saw. A "looks good" is not a check.

## Sources and what we took

- **Mayer, R. E.** (2014). *The Cambridge Handbook of Multimedia Learning*, 2nd ed., Cambridge
  University Press — the chapter "Principles for Reducing Extraneous Processing in Multimedia
  Learning: Coherence, Signaling, Redundancy, Spatial Contiguity, and Temporal Contiguity
  Principles" (also Mayer, *Multimedia Learning*, Cambridge UP, 2001). We took: **coherence**
  (one idea, cut extraneous words and pictures — the clean image rules), **signaling** (the
  question and the key idea are cued), **spatial and temporal contiguity** (a change enters with
  the sentence that explains it, the example sits with the definition), **segmenting** (one idea
  per scene), and **redundancy** (narration and a caption never repeat the same words; subtitles
  are optional and off by default). The "pause on the key idea" and "concrete example first" are
  segmenting and signaling applied to a spoken lesson.
- **HyperFrames' official skills** (`hyperframes@0.10.46`, `dist/skills/hyperframes/references/`):
  `story.md` (one idea; the hook; copy and voice; "show, don't list"; no announcer tone),
  `look.md` (clean background, one ink and one accent, single radius, no shadows or gradients),
  `sound.md` (voice never covered; −16 to −14 LUFS; soft effects over visible actions; music well
  under the voice), `review.md` (a contact sheet; "the sound was measured, not heard"), and
  `captions.md` (subtitles optional, no box, broken by meaning). We reused the criteria and the
  enforcement split, and adapted them to this package's OpenUI Lang plans; HyperFrames' HTML
  contract (clips, `data-start`, compositions) does not apply here and was not copied.
- **chalkreel** ([iwyusdaz/chalkreel](https://github.com/iwyusdaz/chalkreel), MIT) — a skill that
  turns a learning objective into a Remotion explainer with written Mayer-principle QC. We took,
  with attribution: the segment budgets (10–30 s per idea, ~145 words per 60 s), "on-screen text
  never duplicates the narration verbatim", negative fixtures that prove a check fails when it
  should, labelling anything synthetic or unlistened, and the pass/fail-with-evidence rubric. How
  this package differs: the plan is a typed OpenUI Lang program checked by a real parser with
  limits (code-checkable gates whose errors a model can fix), per-subject sets extend the
  catalogue without touching the core, HyperFrames renders instead of Remotion, the voice is
  selectable (local CC0 Piper / Google / Monid, outside this package) instead of macOS `say`, and
  the video is one of the app's queued actions with storage, with measured loudness and layout
  gates. None of this is novel — an earlier in-app draft (`backend/app/agents/video.py`) already
  wrote a video plan as loose JSON.
