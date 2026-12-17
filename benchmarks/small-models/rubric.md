# Rubric: what counts as a good answer

Written before any model was run on the 30 cases. `cases.json` holds the fixed inputs and the
per-case expectations; `checks.py` implements everything marked **code** below. A case is
**good** only when every code check passes *and* a reviewer marks the judgment part as good.
Both scores are reported separately so a model cannot hide a broken piece behind nice prose.

## Shared

**Code**
- The request finishes with a normal stop (`finish_reason: stop`), no timeout, no HTTP error.
- The answer is non-empty.
- Output length stays inside the mode limit (`note`: 2500 chars, `reader`: 400 chars,
  `reader_detail`: 3500 chars). Long, rambling answers do not fit a quick in-class action.
- Every `kolmi-ai` fence is closed and its program passes the same catalogue check Kolmi uses
  for the pieces it writes into a note (`backend/app/agents/openui/__init__.py` `problems`, with
  `root = Answer(...)` checked as the page's `Page`).
- If an `Artifact` appears, it is a brief (no `piece` argument) as the product requires; a
  server model builds the piece later.
- Per-case facts: every `must_include_any` group has at least one matching string (a fact
  the answer cannot omit); no `must_not_include` string appears (a fact that would be wrong).

**Judgment**
- Correct for the subject and the passage; no invented APIs, flags, numbers or references.
- Written in the note or passage language, at the level of a student in class.
- Direct and concise: no filler preamble, no chatbot sign-off, no question back.
- Teaches or helps; does not merely restate the selection.

## Note help (Ctrl/Cmd+Enter, `mode: "note"`)

**Code**
- The first non-empty line is exactly the expected marker: `%%ask` for a question or request,
  `%%complete` for the student's own notes; no marker repeated in the body.
- No whole-answer Markdown code fence and no prose before the marker.
- At least `min_pieces` valid `kolmi-ai` piece(s) when the case asks for one.
- `require_artifact` cases must contain a valid `Artifact` with a non-empty brief and no
  `piece` argument.

**Judgment**
- `%%ask`: replaces the question with notes the student would keep: a short concept heading, a
  line or two, and the piece(s) that show the idea best. Answers what was asked, not a chat reply.
- `%%complete`: keeps the student's text as written and puts one piece under it that fills in
  what the notes leave out, without repeating them. It does not rewrite the student's line or
  invent content that contradicts the note.
- The chosen piece fits the idea (a comparison as a Table, a process as Steps/Figure,
  definitions as a DescriptionList/Callout, a requested interaction as an Artifact).
- Text is in the requested language (Spanish cases in Spanish), follows the student's request
  when there is one, and is accurate.

## Curio glance (explain selection, `mode: "reader"`)

**Code**
- Plain text: no `kolmi-ai` fence, no Markdown heading/list/bold/inline-code syntax, no `%%`
  marker.
- One or two sentences: at most two sentence-ending marks after ignoring common abbreviations,
  at most 400 characters.
- No preamble or assistant greeting ("Sure", "Here is", "Claro", ...).

**Judgment**
- Explains what the selected term means *inside this passage*, using the source's own idea;
  not a generic dictionary definition and not a repeat of the sentence.
- Accurate and brief enough to read in the popover while the class goes on.

## Curio detail (Explore, `mode: "reader_detail"`)

**Code**
- Never contains `%%ask` or `%%complete`.
- At least one valid `kolmi-ai` piece (the prompt asks for a visual/structured explanation
  rather than an all-prose essay).
- Pieces parse and fit the catalogue; if an `Artifact` is used it is a brief with no `piece`.
- At most 3500 characters.

**Judgment**
- Explains the selected idea beyond the glance: builds on it without repeating the glance
  sentence as the opening.
- The visual/structured piece carries a real relationship from the passage (shared instance,
  flow, comparison, values supplied in context); it is not a decorative template and does not
  invent data.
- When interaction genuinely teaches the idea (for example a calculator or step-through), an
  `Artifact` brief is appropriate and names controls, state change and lesson.
- Concise Markdown, in the passage language, accurate.

## Metrics and cost

- **Good %** = cases where code checks pass and judgment is good, divided by 30. Auto-pass %
  (code only) is reported separately.
- **TTFT** = seconds from request sent to first non-empty content token on the streamed
  response. **Decode tok/s** = output tokens divided by time after the first content token.
- **Cost per 1,000 responses** = measured tokens × endpoint price (or GPU hourly rate ÷
  measured throughput).
- **Cost per 1,000 good responses** = cost per 1,000 responses ÷ good rate. For self-hosted
  GPU runs this is `GPU $/h × 1000 × avg_seconds_per_good_response / 3600`, including measured
  concurrency throughput when available. Anything not run on a GPU is labelled **estimated**.
