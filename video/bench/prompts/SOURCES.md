# Prompt provenance

Arms (c) and (d) send the *official* authoring guidance of HyperFrames and Remotion,
verbatim, not a summary. These files are vendored so the benchmark is reproducible and
does not depend on the network at run time.

## HyperFrames (`prompts/hyperframes/`)

Extracted from the published package `hyperframes@0.10.46`
(`~/.npm/_npx/*/node_modules/hyperframes/dist/skills/hyperframes/`), the same files an agent
loads via `npx hyperframes docs` / the bundled skill. Unmodified.

- `SKILL.md` — the contract and work loop ("read first").
- `format.md` — `references/format.md`, the composition format and lint contract.
- `explainer.md` — `references/types/explainer.md`, what an explainer/tutorial needs.

The authoring guidance for the arm (c) system prompt is the concatenation of these three files.

## Remotion (`prompts/remotion/`)

Fetched from `remotion-dev/remotion`, `main`, `packages/skills/skills/`. Unmodified.

- `markup.md` — `remotion-markup/SKILL.md`, "best practices for writing Remotion React markup"
  (compositions, animations, layout, typography, media, effects, audio, fonts, timing).
- `best-practices.md` — `remotion-best-practices/SKILL.md`, the router skill.

The authoring guidance for the arm (d) system prompt is `markup.md` (with `best-practices.md`
as the entry point an agent reads first).

Source URLs:

- https://github.com/remotion-dev/remotion/tree/main/packages/skills/skills/remotion-markup
- https://github.com/remotion-dev/remotion/tree/main/packages/skills/skills/remotion-best-practices
- https://remotion.dev/docs/agents/skills
