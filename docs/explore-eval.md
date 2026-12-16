# Explore prompt evaluation

Three topics (`neuroscience`, `james-webb`, `crispr-2026`) play the model through
`start → deeper (related) → what_if (block) → asked ("compare with X")`. The twelve plan JSON
answers, nine full OpenUI views and three replacement statements live in
`backend/tests/fixtures/explore_eval/`; `backend/tests/test_explore_eval.py` runs every one
through `normalize_plan`, `finalize_source` / `recover_statements`, `apply_statement`,
`openui.problems` and the image sanitizer. Prompt dumps come from
`backend/scripts/explore_prompt_dump.py`.

## Measured numbers

All twelve plan files parse as JSON; start regions are 6, 5 and 5 (all within 4–7); every
related/ghost relation and icon is in the allowed set; ghosts per plan are at most 4 (start 4,
deeper 2, what_if 0, asked 1). Across every saved view and after the prompt fixes: 0 statements
dropped by recovery, 0 unknown components, 0 broken roots, 0 images removed by the sanitizer,
and `what_if` changed only statement `t` in all three topics. The three topics do not share a
template: start views differ in length, blocks and structure (visual hero Figure + doors for
neuroscience and James Webb, text-first Steps + Table for CRISPR).

| Topic | Start before (`stmts / chars`) | Start after | Deeper | Asked |
|---|---|---|---|---|
| neuroscience | 16 / 1092 — Figure, Text, Cards | 20 / 1354 + six region Cards | 16 / 1151 — Figure, DescriptionList, Text | 4 / 723 — Table, Callout |
| james-webb | 17 / 1365 — Figure, Text, Cards | 20 / 1518 + five region Cards | 14 / 1157 — Figure, Steps, Text | 4 / 748 — Table, Text |
| crispr-2026 | 9 / 1230 — Text, Steps, Table | 15 / 1674 + five region Cards | 8 / 933 — Text, Steps | 9 / 1314 — Text, Steps, Table |

Before the fixes the start views omitted the session's regions as doors: the prompts never
stated the start-breadth rule. After it they include all regions as `Cards` doors with a relation
word in the scent.

## Where the prompts were ambiguous or invited mistakes

- **Start breadth/doors** was missing entirely: the plan shape asked for 4–7 regions, but
  neither prompt said the first view should give a breadth overview with the regions as doors
  (relation scent), or when depth-first is allowed.
- **Ghost cap** (at most 4) and a related-count range were not stated; a model could easily
  return 6–8 ghosts that the map cannot use.
- **Image placement** said to place an image as `Card(...)` and "in the hero when the hero
  component supports an image". `Card` is not a top-level `Page` block (only `Cards` is), and
  `Card` is the only catalogue component with an image prop. My first James Webb answer put a
  `Card` directly in `Page` and failed the strict catalogue check; there is no hero image prop.
- **Hero rule** was vague: "hero" was not defined as the first top-level block after `root`,
  did not forbid opening with `Text`/`Heading`/`Card` or wrapping the hero, and did not state
  that `Chart` requires real numbers/axes while `Figure` carries concepts.
- **Appended page prompt contradicted Explore**: the catalogue prompt says "the notes are the
  page's content: everything in them goes on the page, and nothing they do not say", and talks
  about page roles, "Where it comes from" and whole-page hoisting. In Explore the material is
  the brief and sources, not notes; the model had to guess which instructions won.
- **Statement-only rule** did not explicitly say to ignore the appended page/root instructions,
  and the user prompt did not repeat "one line, same name, no root, no other statements".
- **`asked` on a selected block** was absent from the orchestrator prompt even though the code
  treats it as a one-statement replacement, and `what_if` did not say related/ghosts/sources
  should usually stay empty or that the brief is only for the selected statement.
- **Ghost `from`** appeared in the plan shape as "view id" although the server anchors ghosts to
  the new view; a model could copy an old view id and override the anchor.
- **Allowed values** were scattered: icons only in the user message, kinds in prose, relations
  in a pipe-separated JSON example. A model had to keep all three consistent.
- **`in_place`** for `asked` without a piece is still a judgment call; the prompt now repeats the
  rule in the user message but does not force a value.

## Prompt changes

- `ORCHESTRATOR_SYSTEM`: consolidated allowed values (icons, relations, kinds, regions), 2–5
  related and at most 4 ghosts, start breadth with regional doors and depth only when asked,
  one-statement scope for `what_if` / `rewrite` / `asked` on a block/span, explicit hero rule
  and visual-first brief shape, ghosts omit `from`.
- `EXPLORE_VIEW_GUIDE`: explicit top-level-first hero rule (Figure/Chart only, no wrapping or
  opening with text/card), text-first alternative, start breadth + region doors, image inside
  `Cards([card])` with no hero image prop, and two short shape examples (visual-first overview
  and text-first deep) as non-templates.
- `CATALOGUE_NOTE` / `EXPLORE_VIEW_CLOSING`: keep the generated catalogue prompt for signatures
  and syntax, but explicitly override its notes/page-only instructions; repeat the Explore
  answer format at the end where the model attends most.
- `REPLACE_GUIDE` and `_statement_user`: statement-only contract, exact one-line format, same
  statement name/component, ignore whole-page/root/notes rules, no prose/fence.
- `_orchestrator_user` / `_view_user`: gesture-specific instructions for start, deeper, beside,
  compare, ghost, one-statement `what_if`/`rewrite`/`asked`, and `asked` in-place; source kinds
  in the value list; image placement wrapped in `Cards`.
- Fixtures updated to answer the new start rule (briefs ask for the regional door grid and all
  three start views now include every session region as a `Cards` door with relation scent).

## Still a worry for a live run

- No live LLM/network pass was made; same-family answers are a proxy, and prompt adherence can
  drift with model version or temperature.
- The strict catalogue schema (`openui.problems`) now runs in the Explore pipeline after every
  UI write (see `docs/explore.md`): a full view drops the statements it blames and retries once
  for root-level problems, and a single statement retries once before keeping the old one. The
  prompt fixtures still do not break the schema on purpose; those cases live in
  `backend/tests/test_explore.py`.
- Prompt length grew with the examples and precedence notes; it is still small next to the
  catalogue, but it costs a little prefill on every step.
- `what_if`/`asked` in-place decisions remain model judgment; a live run should watch whether
  `asked` adds a comparison to the current view or opens a new view consistently.
