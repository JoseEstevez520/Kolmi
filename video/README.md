# Video

Narrated videos described as [OpenUI Lang](https://openui.com) programs. A plan is drawn with
[elastic-ui](https://github.com/JoseEstevez520/elastic-ui) over the real `@openuidev/vue-lang`
runtime and HyperFrames films the page. Voice and render happen outside this package; this package
is the plan, its check, and the page that draws it.

It is a standalone package with no dependency on any app that uses it, so it can be published on its
own later. Paths stay relative to `video/`; app-specific steps live only in package scripts such as
`prompt:kolmi`.

## The layers

1. **Engine and base pieces** — a plan is **screens of beats**. A `Beat` is one sentence the narrator says, the
   named pieces shown while it is said, the code lines lit and the elements lit (`mark`). The model gives no
   coordinates, times or effects: the engine (`src/engine/`) lays the pieces out on a fixed 1920x1080 grid and
   animates the change between beats (a piece with the same statement name moves and changes, a new one fades in
   rising 18 px, one that is gone fades out; 500 ms, ease in-out). Base pieces: `Cells`, `Vars`, `Table`, `Tree`,
   `Browser`, `List`, `Console`, `Note`, and the `Code` of a screen. The validator, the stage, the theme and the
   layout gate live here. The engine knows nothing about any kind of video.
2. **Domains** (`src/domains/<name>/`) — one per kind of video: its brief, its own skill, its quality criteria,
   whether it shows subtitles, and optionally content sets. `educational` is done; `exercise-review` and
   `product-showcase` are documented stubs ([src/domains/README.md](src/domains/README.md)). Adding one changes no engine
   file (`tests/domains.test.mjs` proves it).
3. **Content sets** (`src/domains/<domain>/sets/<name>/`) — pieces for one subject matter: `educational/programming`
   (`Transform`), `educational/maths` (`Equation`, `Plot`). One self-contained module: description, schema, layout,
   check and an example plan.
4. **The page** (`src/main.js`) — parses the plan with OpenUI's real parser, lays it out, builds one paused GSAP
   timeline and registers `window.__timelines.main` synchronously at load (HyperFrames waits for it).

Subjects: `general` (engine only), `<domain>`, `<domain>/<set>`, or a set's bare name when unique.

`examples/dom-leer/dom-leer.oui` is a full video (22 beats) recreated from a reference series of study videos; see
[examples/dom-leer/README.md](examples/dom-leer/README.md) for how it compares with the original.

## Biology

Use `biology` or `educational/biology`. [The example plan](src/domains/educational/sets/biology/index.js)
shows all four pieces. `Cell` draws an animal, plant or bacterial cell with labels in the lesson language.
`Process` connects steps and optional input and output tags, switching to a vertical chain in narrow spaces.
`Versus` compares two organisms or structures by feature. `Species` pairs a supplied photo and its credit
with names and optional facts. Mark `piece.id` to focus a cell part, step, comparison row or fact.
Keep the same id when its text changes between beats.

## Build

```bash
cd video
npm install
npm run build      # dist/
```

Needs Node 20 or higher. The bundle uses relative asset paths, so HyperFrames can serve the folder
wherever it is.

## Theme

The look is tokens only, in `src/theme.css` (`--v-*`: background, ink, accent, state fills). The default
is the white theme; a dark one, `src/theme.dark.css`, ships beside it; build with another theme file by
setting `VIDEO_THEME`:

```bash
VIDEO_THEME=src/theme.dark.css npm run build
```

A theme defines the same tokens as the default; only their values change (and `color-scheme`).
The layout stays the same, so a restyle never breaks the frame.

## Validate a plan

```bash
node scripts/validate.mjs < request.json   # {"source": "...", "subject": "educational"}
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

## Add a set or a domain

A set is one module and one line in its domain's `sets/index.js`; a domain is one folder and one line
in `src/domains/index.js`. Nothing in the engine changes. Contracts: [docs/set-contract.md](docs/set-contract.md)
and [src/domains/README.md](src/domains/README.md). Agent skills: [skills/video-engine](skills/video-engine/SKILL.md)
(plan, theme, extend) and [skills/educational-video](skills/educational-video/SKILL.md) (the educational domain
and its quality criteria).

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
host app's queued actions with storage, with measured loudness and layout gates. From chalkreel we took,
with attribution, the segment budgets (10–30 s an idea, ~145 words per 60 s), "on-screen text
never duplicates the narration verbatim", negative fixtures that prove the validator fails when it
should, and labelling anything synthetic or unlistened. An earlier in-app draft
(`backend/app/agents/video.py`) already wrote the plan as loose JSON over a three-part subset;
this package replaces that with the typed plan and the real parser.

## Layout of `src/`

- `catalog/` — `core.js` (the plan's components), `limits.js` (what fits and in a video), `subjects.js`, `index.js` (`buildLibrary`, `promptOptions`).
- `engine/` — `layout.js` (pure: pieces to primitives with stable keys; also the light sounds per beat), `model.js` (parsed plan to video), `stage.js` (DOM + GSAP timeline).
- `domains/` — the registry (`index.js`) and one folder per domain; `educational/sets/` holds `programming` and `maths`.
- `validate.js` — the plan check (parser, limits, layout run without a browser); `main.js` — the page HyperFrames captures.
- `theme.css` / `theme.dark.css` — the looks, tokens only; `style.css` — the fixed layout and fonts; `fonts/` — Inter and JetBrains Mono (SIL OFL).
