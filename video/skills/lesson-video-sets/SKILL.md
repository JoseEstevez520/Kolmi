---
name: lesson-video-sets
description: Write, validate and restyle the OpenUI Lang lesson plans that become educational videos in this package (video/). Use when making or editing a lesson video plan, adding a subject's parts (a new set such as chemistry or physics), or restyling a video's look (its theme). Covers the plan format, the parts a plan may use, the validator and the token themes.
---

This package — the folder holding this skill, `video/` — turns a lesson plan written in
OpenUI Lang into the page HyperFrames films. Voice and render happen outside it. Here you do one
of three things: write the plan, add a subject's pieces, or restyle the look.

The plan is the whole script and the whole picture. A `Lesson` has `Scene`s; each scene is the
narration the narrator reads (plain sentences) and the parts drawn while it is said, in order.
The parts come from a fixed catalogue — the core parts plus one subject's set — and nothing else.

## Workflow 1 · Make a video

1. Write the plan as `root = Lesson("title", [scenes])` and one
   `scene = Scene("narration", [parts])` per idea. Use the core parts (`Heading`, `Bullets`,
   `Callout`, `Code`, `Table`) and, when the video is for a subject, that subject's parts
   (`programming`: `Array`, `Transform`; `maths`: `Equation`, `Plot`). A part you invent fails.
2. Save it and validate — this is the loop:
   `node scripts/validate-plan.mjs plan.lang --subject maths`
3. Each error names the scene or part and says what to change; fix and re-run until it prints
   `valid`. Do not guess a limit — the validator knows it.
4. Before you finish, read [references/quality.md](references/quality.md) and check the plan
   against it: one idea, natural narration, nothing on screen before its sentence.

The subject defaults to `general`; a subject's parts exist only when you pass `--subject`.

## Workflow 2 · Change the theme

The look is tokens only, in `src/theme.css` (dark, the default) and `src/theme.light.css`.
`--color-*` is what elastic-ui reads; `--video-*` are the layout sizes. Restyle by editing a
theme file, or build with another one:

```bash
VIDEO_THEME=src/theme.light.css npm run build
```

- A theme must define the same tokens as the default; only their values change. `npm test`
  checks this, and the layout stays put, so a restyle never breaks the frame.
- Colour, type and radius belong to the theme. Never hard-code them in a part's render.

## Workflow 3 · Create a set

A subject is one module and one line in a registry — the core, the validator and the renderers
never change. Read [../../docs/set-contract.md](../../docs/set-contract.md) for the exact
contract, copy [assets/set-module.template.js](assets/set-module.template.js) to
`src/sets/<name>/index.js`, fill it in, and list it in `src/sets/index.js`. Then:

```bash
npm test           # the registry contract checks every part
npm run prompt     # regenerate the prompts (prompt:kolmi copies them into the app)
```

Build the parts from elastic-ui and the existing `src/style.css` classes; never hand-build a
stand-in for a piece the library already has. Look at `src/render/core.js` and the existing sets
(`src/sets/programming/`, `src/sets/maths/`) to see which elastic-ui parts are already in use and
which layout classes exist (`caption`, `cells`, `operation`, `arrow`). If a piece is missing, say
so — it goes into elastic-ui, not here. A number shared by several parts lives in
`src/catalog/limits.js`; a number specific to one part is a local constant in the module.

## Pitfalls

- The plan is OpenUI Lang, not HTML or React — no tags, no JSX. Just `root = Lesson(...)` and
  `name = Scene(...)` assignments.
- Narration is spoken words: no markdown, code, links or symbols that can't be read aloud. The
  validator rejects `# * _ < > { } [ ] \` and `http://`.
- A scene's parts is a flat list: `Scene("...", [Heading("A"), Bullets([...])])`, commas between
  parts. Wrapping the list again — `Scene("...", [[Heading("A")]])` — fails with "expects Heading
  but got array".
- Multiline code uses `\n` escapes inside the string, not actual newlines:
  `Code("a = 1\nb = 2", "js")`.
- `Array`'s `mark` is 0-based and must be a real cell index.
- A set part's `check` writes its messages through `checks(name, where, add)` so the wording
  matches the core parts; and the set's `example` must use every one of its parts, or the
  contract test fails.
- Do not touch `src/main.js` or `src/timeline.js`: they hold HyperFrames' contract
  (`window.__timelines.main` registered synchronously at load).

## Scripts

- `scripts/validate-plan.mjs` — validate a plan (the make-a-video loop). `--help` for the full
  interface; exit 0 valid, 1 invalid, 2 usage.

## Read

- [references/quality.md](references/quality.md) — before you finish any video: what good looks
  like (script, image, sound, review, subtitles), and which of it a check can enforce versus
  what you must judge from the frames.
