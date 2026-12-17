---
name: video-engine
description: Write, validate and restyle narrated videos described as OpenUI Lang programs in this package (video/), and extend it with new component sets or new domains. Use when making or editing a video plan, adding parts or a whole domain (such as educational, exercise review or product showcase), or changing a video's look (its theme). Covers the plan format, the validator loop, theme tokens and the domain/set contracts.
---

This package — the folder that holds this skill, `video/` — turns a plan written in OpenUI Lang into a page
that HyperFrames films. Voice and render happen outside it. A plan is **screens of beats**: a `Screen` has an
optional `Code` shown on the left and `Beat`s; a `Beat` is one sentence the narrator says, the named pieces shown
on the right while it is said, the code lines lit (`hl`) and the elements lit (`mark`). You never write coordinates,
durations, transitions or effects: the engine lays pieces out and animates the change between beats. A piece keeps its
identity by its **statement name**: show the same name in the next beat and it stays, moves or changes; leave it out and
it leaves; use a new name for a new thing.

Pieces (base): `Cells`, `Vars`, `Table`, `Tree`, `Browser`, `List`, `Console`, `Note`, plus the `Code` of a screen.
A domain's sets add more. A **domain** (`src/domains/<name>/`) adapts the engine to one kind of video: its brief, sets and
quality criteria; if one exists for what you are making, read its skill too (teaching: `../educational-video/SKILL.md`).
Subjects: `general` (engine only), `<domain>`, `<domain>/<set>`, or a set's bare name when unique.

## Workflow 1 · Make a video

1. Write `root = Video("title", [screens])`, one `screen = Screen("Title", [beats], code)` per topic, named pieces, and one
   `beat = Beat("what is said", [pieces], [lit lines], {"piece.id": "solid"})` per sentence. States: hi, solid, ok, bad, off, strike, hide.
2. Validate until it prints `valid`: `node scripts/validate-plan.mjs plan.lang --subject <subject>` (from `skills/video-engine/`).
   Each error names the beat or piece and what to change; the layout runs inside it, so a beat that does not fit says by how much.
3. Read the domain's quality criteria before you finish and apply them to the contact sheet.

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

- The plan is OpenUI Lang, not HTML or React: only `name = Component(...)` lines.
- Narration is spoken words: no markdown, code, links or symbols that cannot be read aloud (the
  validator rejects `# * _ < > { } [ ] \` and `http://`).
- A piece written inline in a beat has no name and cannot keep its place: name it (`page = Browser(...)`).
- A `mark` key is `piece.id` (`tree.ul`, `page.a`, `cells.2`); one that matches nothing in that beat fails.
- Code is one string per line: `Code(["line one", "line two"])`.
- A part's `check` writes through `checks(name, where, add)` so wording matches the base parts; a set's
  `example` must use every one of its parts or the contract test fails.
- Do not touch `src/main.js` or `src/timeline.js`: they hold HyperFrames' contract
  (`window.__timelines.main` registered synchronously at load).

## Scripts

`scripts/validate-plan.mjs` validates a plan (`--help`; exit 0 valid, 1 invalid, 2 usage).
