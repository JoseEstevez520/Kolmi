# Video

The page HyperFrames captures as a lesson video. A lesson plan written in
[OpenUI Lang](https://openui.com) is drawn with [elastic-ui](https://github.com/JoseEstevez520/elastic-ui)
over the real `@openuidev/vue-lang` runtime, and HyperFrames films the result. Voice and render
happen outside this package; this package is only the plan, its check, and the page that draws it.

This is a standalone package, free of any dependency on the rest of Kolmi, so it can be published
on its own later. Paths stay relative to `video/`; anything Kolmi-specific lives only in package
scripts such as `prompt:kolmi`.

## The layers

1. **The plan** — OpenUI Lang. A `Lesson` has `Scene`s in order; each scene is the narration the
   narrator reads (plain sentences) and the parts drawn while it is said, in the same order.
2. **The core parts** (`src/catalog/core.js`) — `Heading`, `Bullets`, `Callout`, `Code`, `Table`,
   plus the `Lesson`/`Scene` structure. Every subject has these, and a subject never changes them.
3. **The subject sets** (`src/sets/`) — one module per subject (`programming` = `Array`,
   `Transform`; `maths` = `Equation`, `Plot`). A set is self-contained: its parts' descriptions,
   schemas, renderers and checks, plus a small example plan, in one file.
4. **The page** (`src/main.js`) — draws the plan with `@openuidev/vue-lang`, registers
   `window.__timelines.main` synchronously at load (HyperFrames waits for it), and reports
   overflows and duration.

## Build

```bash
cd video
npm install
npm run build      # dist/
```

Needs Node 20 or higher. The bundle uses relative asset paths, so HyperFrames can serve the folder
wherever it is.

## Theme

The look is tokens only, in `src/theme.css`: the `--color-*` names elastic-ui reads, and the
`--video-*` layout tokens `src/style.css` reads. The default is the dark theme. A second theme (a
light one, `src/theme.light.css`) ships beside it; build with another theme file by setting
`VIDEO_THEME`:

```bash
VIDEO_THEME=src/theme.light.css npm run build
```

A theme defines the same tokens as the default; only their values change (and `color-scheme`).
The layout stays the same, so a restyle never breaks the frame.

## Validate a plan

```bash
echo '{"source":"root = Lesson(\"T\", [s])\ns = Scene(\"A test fails early.\", [Heading(\"Why we test\")])","subject":"general"}' | npm run validate
```

`validate.mjs` reads JSON `{source, subject}` on stdin and writes JSON on stdout:
`{ok, errors:[{where, message}], scenes, seconds, title, narrations:[...]}`. The messages are
written for the model that wrote the plan, so it can fix them on a retry. The check has three
layers: OpenUI's own parser (syntax, unknown parts, types), the limits the schema cannot express
(lengths, counts), and each subject set's own checks (a `Plot`'s expression must be one the
renderer can draw). The real layout runs in the browser (`src/overflow.js`) once the plan is drawn.

## Generate the prompts

```bash
npm run prompt         # writes prompts/video-<subject>.txt for every subject
npm run prompt:kolmi   # writes them into backend/app/agents/openui (Kolmi-specific)
```

The prompts come from the same catalogue the parser uses, so they cannot drift. Run
`prompt:kolmi` after changing the catalogue and commit the output.

## Add a set

A subject is one module and one line in the registry — nothing in the core, the validator or the
renderer changes. Write `src/sets/<name>/index.js` (the contract is in
[docs/set-contract.md](docs/set-contract.md)), list it in `src/sets/index.js`, and run
`npm test` and `npm run prompt:kolmi`. See also the agent skill in
[skills/lesson-video-sets](skills/lesson-video-sets/SKILL.md), which walks an agent through it.

## Tests

```bash
npm test
```

`node --test` over `tests/`: every limit message of the validator (each triggered by a minimal
plan), the `Plot` expression evaluator (valid expressions, rejected identifiers, no `eval`), the
registry contract (each set's parts have a description, schema, renderer and check; the subject
library builds and prompts; the set's example validates), the theme (the light theme builds
with `VIDEO_THEME`), and negative fixtures (plans the validator must reject).

## Related work / how this differs

[chalkreel](https://github.com/iwyusdaz/chalkreel) (MIT) is a close neighbour: a skill that turns
a learning objective into a Remotion explainer with written Mayer-principle QC. This package does
the same job differently, and none of it is novel. The plan is a typed OpenUI Lang program checked
by a real parser with limits — code-checkable gates whose errors a model can fix, rather than a
JSON storyboard with script lints. Subjects are sets that extend the catalogue without touching
the core. HyperFrames renders the page instead of Remotion. The voice is selectable (local CC0
Piper / Google / Monid, outside this package) instead of macOS `say`, and a video is one of the
app's queued actions with storage, with measured loudness and layout gates. From chalkreel we took,
with attribution, the segment budgets (10–30 s an idea, ~145 words per 60 s), "on-screen text
never duplicates the narration verbatim", negative fixtures that prove the validator fails when it
should, and labelling anything synthetic or unlistened. An earlier in-app draft
(`backend/app/agents/video.py`) already wrote the plan as loose JSON over a three-part subset;
this package replaces that with the typed plan and the real parser.

## Layout of `src/`

- `catalog/core.js` — the core parts and the `Lesson`/`Scene` structure.
- `catalog/limits.js` — what fits on a 1280×720 frame and in a lesson, in one place.
- `catalog/index.js` — `buildLibrary` and `promptOptions`, derived from the registry.
- `sets/` — the subject sets and the registry (`sets/index.js`), plus `sets/check.js` (shared
  check helpers) and `sets/expression.js` (the `Plot` evaluator).
- `render/` — `render/core.js` (core renderers) and `render/index.js` (wraps each set part's
  `render`).
- `validate.js` — the plan check; `main.js`, `timeline.js`, `overflow.js` — the page HyperFrames
  captures.
- `theme.css` / `theme.light.css` — the looks, tokens only; `style.css` — the layout.
