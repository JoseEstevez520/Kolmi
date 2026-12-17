---
name: video-engine
description: Write, validate and restyle narrated videos described as OpenUI Lang programs in this package (video/), and extend it with new component sets or new domains. Use when making or editing a video plan, adding parts or a whole domain (such as educational, exercise review or product showcase), or changing a video's look (its theme). Covers the plan format, the validator loop, theme tokens and the domain/set contracts.
---

This package — the folder that holds this skill, `video/` — turns a plan written in OpenUI Lang into a
page that HyperFrames films. Voice and render happen outside it. The plan is the whole script and the
whole picture: a `Video` has `Scene`s; each scene is the narration a narrator reads (plain sentences)
and the parts drawn while it is said, in order. Parts come from a fixed catalogue: the base parts
(`Heading`, `Bullets`, `Callout`, `Code`, `Table`) plus those of one subject's set.

A **domain** (`src/domains/<name>/`) adapts this to one kind of video: its brief, its sets and its
quality criteria. If one exists for what you are making, read its skill too (for teaching:
`../educational-video/SKILL.md`). Subjects are `general` (base parts only), `<domain>`,
`<domain>/<set>`, or a set's bare name when unique.

## Workflow 1 · Make a video

1. Write `root = Video("title", [scenes])` and one `scene = Scene("narration", [parts])` per idea.
   A part you invent fails.
2. Validate, and repeat until it prints `valid`:
   `node scripts/validate-plan.mjs plan.lang --subject <subject>` (from `skills/video-engine/`).
   Each error names the scene or part and what to change. Do not guess a limit: the validator knows it.
3. Read the domain's quality criteria before you finish, and apply them by looking at frames.

## Workflow 2 · Change the theme

The look is tokens only: `src/theme.css` (dark, default) and `src/theme.light.css`. `--color-*` is
what elastic-ui reads; `--video-*` are layout sizes. Edit a theme file or build with another:
`VIDEO_THEME=src/theme.light.css npm run build`. A theme defines the same tokens as the default
(`npm test` checks); colour, type and radius belong to the theme, never hard-coded in a part.

## Workflow 3 · Create a set (new parts for a subject)

A set is one module under `src/domains/<domain>/sets/<name>/index.js`, listed in that domain's
`sets/index.js`. Read [../../docs/set-contract.md](../../docs/set-contract.md), copy
[assets/set-module.template.js](assets/set-module.template.js), fill it in, then `npm test` (the
registry contract checks every part) and `npm run prompt`. Build parts from elastic-ui and the layout
classes in `src/style.css` (`caption`, `cells`, `operation`, `arrow`); if a piece is missing from
elastic-ui, say so: it is built there, not here. Shared numbers live in `src/catalog/limits.js`;
a number specific to one part is a local constant in its module.

## Workflow 4 · Create a domain

Read [../../src/domains/README.md](../../src/domains/README.md). A domain is
`src/domains/<name>/index.js` (`name`, `summary`, `preamble`, `rules`, `example`, optional `sets`) plus
its own skill `skills/<name>-video/` with `references/quality.md`, listed once in
`src/domains/index.js`. The engine does not change; `tests/domains.test.mjs` proves it by registering a
throwaway domain and by checking the engine's sources name no domain.

## Pitfalls

- The plan is OpenUI Lang, not HTML or React: only `root = Video(...)` and `name = Scene(...)` lines.
- Narration is spoken words: no markdown, code, links or symbols that cannot be read aloud (the
  validator rejects `# * _ < > { } [ ] \` and `http://`).
- A scene's parts are a flat list with commas; wrapping the list again fails ("expects Heading but got array").
- Multiline code uses `\n` escapes inside the string, not real newlines.
- A part's `check` writes through `checks(name, where, add)` so wording matches the base parts; a set's
  `example` must use every one of its parts or the contract test fails.
- Do not touch `src/main.js` or `src/timeline.js`: they hold HyperFrames' contract
  (`window.__timelines.main` registered synchronously at load).

## Scripts

`scripts/validate-plan.mjs` validates a plan (`--help`; exit 0 valid, 1 invalid, 2 usage).
