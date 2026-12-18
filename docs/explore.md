# Explore

A space to wander through any topic. Not a tutor: no tests, no progress, no set path. You type a
topic once ("What do you want to learn today?" → "neuroscience") and from then on you explore it
mostly by clicking, while the interface keeps generating itself around what you pick.

Everything here is open. It's the direction, not a spec.

## What it is

- **Exploration, not teaching.** Curiosity drives it, like getting lost in an encyclopedia or a
  museum. Nothing is graded and nothing has to be finished.
- **Generated UI, continuously.** It isn't one screen generated once: every click grows or
  changes what's already there. The pieces are the same ones the pages use (the OpenUI catalogue
  over elastic-ui: diagrams, cards, interactive pieces), so it looks like the rest of Kolmi.
- **Clicks over chat.** Most of the exploring is clicking, dragging, picking and combining, with a
  place to type kept for when words are faster. It doesn't look like a chat.
- **Real material through tools.** Each step can pull real things through tools (recent papers,
  images, data, news), so you find things instead of reading only what the model already knows.
  A tool layer such as [Monid](https://monid.ai) (many paid-per-use tools behind one key, over MCP)
  is the candidate.
  Which tools a view uses isn't fixed: the agent picks whatever fits the topic and the moment.
- **Kept for you, apart from the notes.** Exploring doesn't write into the notes or the pages. A
  session (its map and its trail) is saved for the person who made it, to come back to another
  day. It isn't shared.
- **Desktop first.** Mouse, trackpad and keyboard come first; it works on a phone, but touch
  isn't the priority yet.
- **Its own screen, a free start.** Explore is a screen of its own, reached from the sidebar, and
  starts from a blank field: no suggestions, no tie to the class tree.

## Shape: focus and map

You explore zoomed in and can always zoom out. Not a line: a trail or a column of panels limits
where you can go next.

- **Focus** — one full generated view at a time, replacing the last in place (like
  [Monogram](https://www.monogram.ai/)). Any piece in it, or any span of text you select, offers
  a few gestures: *deeper* (the view grows out of that piece), *beside* (a related topic), *compare
  with…* (another view you've seen), *what if…* (a control appears that changes one variable and
  regenerates only that piece) and *I know this* (dims that branch).
- **Map** — zooming out shows the session as a mind map (elastic-ui's `MindMap`): the topic in
  the centre, its areas on both sides joined to it by curves, and each area's views and ghosts as
  leaves. Click an area to fold it. Relations stay hidden until you select a leaf that has them;
  then only that leaf's relations are drawn, behind the cards so they never cross text. Open the
  selected leaf from the bar below (or double-click it) or Shift-click two leaves to compare. It
  opens only by an explicit action (the map button, or Escape); scrolling never opens it. The map
  is flat and readable: no blurred regions, shadows or coloured side stripes, every node keeps its
  name visible, long names wrap, many nodes scroll, and narrow screens become a tree where a
  related leaf names its relation instead of drawing a line.
- **Ghosts** — at the map's edges, faint half-made nodes for what's near but unseen. Opening one
  generates it.

Three variants of the map are still open, all liked:

1. **Constellation** — a graph of the views, edges marked by the gesture that made them.
2. **Atlas with fog** — the topic as a territory of regions (molecules, cells, circuits, brain,
   behaviour, disease); exploring clears the fog. No score, just the map.
3. **Portals** — the views as live mini-cards, freely arranged; dropping one on another compares
   them.

Tried and dropped: a self-scrolling canvas (a trail, not a space), infinite zoom on its own (one
purpose only), a table of objects to combine, and side branches (linear).

## Typing, always there

Text still matters. A reserved space at the bottom centre (like Monogram's) takes anything you
type, at any time. It isn't a chat: there are no bubbles and no history, and the answer is
always UI. It acts on what's in focus: while a gesture is running on a piece it changes only that
piece, and otherwise it adds to the current view, or opens a new view (an "asked" edge on the map)
when it's a different topic. What you type is also a signal for personalisation.

## Interactions beyond the click

Clicking is the floor, not the whole vocabulary. Interactions should feel natural and physical:
select a piece or a span and change it, drag, pinch to zoom out, scrub a value and watch the
piece follow. Motion is continuous and interruptible (a gesture can be reversed halfway), and
what you touch responds at once even while the model is still generating.

## Personalisation

People explore differently: some want a lot of text, others a diagram first, some go deep,
others wide. So the space adapts to the person.

- **A light first setup** — a few questions the first time (more text or more visuals, how deep,
  what you already know). Nothing heavy.
- **Preferences that emerge while exploring** — following Elicitive User Interfaces
  ([arXiv 2609.23642](https://arxiv.org/abs/2609.23642)): the generated view itself carries small
  ways to state a preference (a "less text" toggle on a piece, a half-made alternative to pick),
  since most preferences only form when you see something. Its six axes (fidelity, salience,
  quantity, frequency, assertiveness, placement) decide how much and how often to ask.
- **What you do** — what you open, skip, mark as known or compare tells the agent how you
  explore, without asking.

## Vision: faster, richer, more personal

Explore is exploration rather than tutoring: no tests, scores, objectives or set path. The
destination is a space that feels quick, looks like real material and adapts to the person
using it. Keep what is built today apart from what is still planned.

**What is built today**

- One generated OpenUI view at a time, a map with regions, ghosts and a trail, real sources and
  openly licensed images, and private saved sessions.
- A fast first plan and a streamed writer so the view starts appearing while the research pass
  keeps working in the background.
- A small next-click predictor behind one interface, `predict(view, history, prefs)`. Today an
  LLM (Explore's fast model when configured; a deterministic order otherwise) ranks the
  concepts, related cards and ghosts a view offers. While the view streams, every offered concept
  gets a pre-warmed Curio card, and the top one or two related/ghost branches warm a tool-free
  plan. No Monid spend happens before a real click.
- A prediction log (`explore_clicks`) from day one: what each view offered and what the person
  clicked, per person, with a hit rate report. It is deleted with its session or person and the
  app keeps working if the migration is not applied yet.
- Explore's own endpoint/key/model/extra-body settings for the quick plan/predictor and the view
  writer, so a fast Nebius model can write while a stronger Gemini model plans and researches.
  A key is never sent to a different host.

**What is planned or being explored**

- **Richer, more visual views.** Less text-first walls, more editorial layouts, real images with
  attribution, and clickable concepts that are recognisable without a legend. The owner is
  choosing between the three map and three richer-view options in
  [docs/explore-ux/options](explore-ux/options/README.md); the chosen direction becomes an
  elastic-ui part and a catalogue piece.
- **Speed as part of the experience.** The view header and first content should arrive as soon
  as possible; research, cards and drawings land afterwards without moving the page. One open
  experiment is removing the sequential quick-plan → writer wait (a single call that plans and
  writes, or a writer that starts from a provisional plan while the planner finishes) and
  measuring before/after with the benchmark script.
- **Writer/predictor split.** The view writer only writes the view. A second, small fast model
  reads the view as it streams, ranks what the person is likely to click next, and starts those
  cards or branches. It may later decide which words are underlined, with the underlines
  appearing just after the text.
- **A personal model that learns from use.** The predictor interface stays the same while its
  implementation changes from an LLM ranking to a per-person model. Data it would need: the
  offered/clicked log (`explore_clicks`), session preferences and profile, dwell/skip/back
  signals, and session outcomes. A first version would be a small ranking model over features
  such as candidate kind, position, concept overlap with the topic, past clicks on the same
  concept, time on view, depth/visual preferences and recent trail. To tell it beats the LLM,
  compare hit rate (clicked/offered) and rank of the first click on the same held-out sessions,
  along with latency and cost; ship it only when it wins without making Explore slower.

## What exists

From a survey in December 2026:

- **Generated UI per query:** Gemini's dynamic view and Google's generative UI research, and
  "Imagine with Claude" (UI generated on the fly as you click). The closest in spirit; neither
  feeds each step with outside tools nor uses a product's own component catalogue.
- **Maps that grow from a node:** Stanford's Co-STORM (a concept tree that grows while agents
  talk, MIT code), NotebookLM's mind maps (from your own sources), Connected Papers and
  ResearchRabbit (paper graphs).
- **Canvases you build yourself:** Heptabase, Scrintal, Flowith, Albus.
- **Tutors:** ChatGPT Study Mode, Claude's learning mode, Khanmigo, Oboe. Not this.

The gap: a free topic, explored by clicking through a continuous generated interface built from
real components, fed by real tools, without touching your notes.

## ML around it

Beyond the model that writes the UI, small learned pieces could help:

- Embeddings over what's been opened, to suggest the next thing to click and avoid repeats.
- Gaps in the topic's concept network, to surface what's near but unseen (the idea behind
  InfraNodus and recent work on curiosity as a gap in a topic network).
- Ordering concepts by what comes before what (prerequisite graphs from embeddings), so the
  space opens from the ground up when that helps.

## Open questions

- Which map: constellation, portals, or both laid out by meaning with the trail on top.
- The gesture vocabulary beyond the click, and how it works on touch.
- What the first setup asks, and where preferences are kept.
- How a topic opens by default: wide (many doors), deep (straight into something), or set by
  the first setup. Needs research on what feels most intuitive.
- Cost per session and per tool call, and how it's limited (later, after the prototypes).

## How it's built

Explore is a backend core plus an interface on the frontend. Its data, actions and streaming
contract are shared with the web through the action registry and one SSE route.

### Data and privacy

The Explore tables are private to the person who made them:

- `explore_sessions` holds the topic, the topic's regions (4 to 7 on start), the person's
  preferences, the trail of visited view ids, revisit links `{from, to, kind}`, ask counters,
  implicit behaviour signals, the estimated tool spend and timestamps.
- `explore_views` holds one generated view: title, icon, region, summary, OpenUI Lang source,
  sources, related topics, ghosts, `known`, optional map position and an optional elicitive `ask`. `parent_id` and `edge`
  record the gesture that first opened it; a revisit adds a session link and never rewrites
  them.

A small `explore_prefs` table keeps each person's default preferences for new sessions. A small
`explore_clicks` table logs the prediction offers and clicks: one row per offered key per view
(`offered_key`, `offered_kind`, `offered_label`, `rank`, `score`, `reason`, `source`, `clicked`,
`clicked_at`), cascading with the view, session and person; a click on an unoffered key adds its
own row. The app treats the table as optional: recording/history catch a missing table and the
hit-rate report returns zeros until `supabase/migrations/20261217120000_explore_clicks.sql` is
applied. Every read and write filters by the caller's `user_id`; sessions are never written into
notes or pages.
Every view id an incoming request names (`from_view_id`, `compare_with`, `ghost.from`) must belong
to the caller's session: `from_view_id` and `compare_with` answer 404 when they don't, and an
outside `ghost.from` is ignored (the parent falls back to the current view). Ghosts stored on a
view always point at the view that carries them; a model- or client-supplied `from` is never
kept as given. A failed or cancelled `start` deletes its session when no view was saved, and
`explore_sessions` omits any remaining session with zero views as a second guard.

### Agents

- **Orchestrator** (`explore_model`, falling back to `chat_model`, then `llm_model`): reads the
  topic, regions, preferences, trail, current view, gesture and piece; may call Monid tools; and
  answers JSON with the view's title, icon, region, summary, brief, sources, 2 to 4 related
  topics (the view's next doors, each with a `blurb` of at most 90 characters on one plain line)
  and ghosts (and the topic's regions on start). Its prompt lets it fetch one real image or one
  real number/dataset through Monid when it makes the view better (always considered when
  preferences are visual-first), and asks it to keep each source's `provider`, `image` (direct
  https URL) and `snippet` (at most 200 characters). Related blurbs are stripped of HTML,
  collapsed to one line, trimmed and capped at 90 characters, and related items are capped at 4.
  In the streamed path its work is split in two concurrent passes: a fast tool-free plan
  (`explore_fast_model`, `explore_model` or the fallback above, with sources always emptied so a
  tool-free answer never invents URLs) gives the view its header and brief immediately, and the
  tool-backed research pass runs in parallel, adding Monid statuses, real sources, related
  topics and ghosts as they arrive. Without Monid the single pass is already tool-free.
- **UI agent** (`explore_web_model`, falling back to `web_model`, then `llm_model`): turns the
  brief and sources into OpenUI Lang over the existing page catalogue, streamed. On `what_if`,
  `rewrite` or a selected piece it writes only the replacement statement. Its prompt prefers
  `Figure`/`Chart` for a hero (drawn instantly from the catalogue) and keeps `Diagram` for a
  real picture such as a molecule, an anatomy or a mechanism. It marks 3 to 6 key concepts in
  the view's Text/Markdown as `[word](concept:slug)` (lowercase letters, digits and hyphens),
  one link per concept, never in headings or Card titles. When a source carries an image URL
  it is told to use it as the main image in `ImageParts(image, alt, parts, caption?, credit?)`
  with `ImagePart(title, text)` parts, which the UI lists as buttons under the picture (markers
  are never placed on an image because positions are not known for an arbitrary picture), for
  other real images in `ImageCards([ImageCard(image, title, text?, credit?)])`, or as a single
  `Card(title, text?, href?, image?)`. Its reading column leads with the image, then 2 to 4
  `KeyFigures([KeyFigure(value, label, note?)])` with real numbers from the brief or sources,
  then short text and image cards. The pieces are elastic-ui's `ImageParts`, `ImageCards` and
  `KeyFigures`; images load lazily over a tray so they never delay the first content. After the UI agent writes, the
  source goes through the OpenUI parser: statements that fail to parse or use components outside
  the catalogue are dropped while the rest and a valid root stay, and a broken root gets one
  retry of the whole view. Then the strict catalogue check (`openui.problems`) runs: a full view
  drops the statements it blames and prunes references to them while keeping the root valid; if
  problems remain at the root level the whole view is retried once with those problems appended
  to the brief. A single replacement statement with problems is retried once with them and
  otherwise keeps the old statement. `Diagram`/`Artifact` briefs without a drawing are valid
  here because the visual pass draws them later. Any image URL in the source that is not one of
  `sources[].image` is removed (the statement stays, the image argument is dropped). Raw HTML
  in string arguments that render as Markdown (`Text`, `Callout`, captions, card text, table
  cells…) is stripped (tags and comments go, the text stays), Markdown links keep `http(s)://`
  targets and internal `concept:` links whose slug matches `^[a-z0-9-]{1,60}$` (other schemes
  and bad slugs are unwrapped to their label), Markdown images stay `http(s)://` (and only a
  source's allowed image), `Card`'s `href` is kept only when it is `http(s)://`, and every
  `sources[].url` must be `http(s)://` or the source is dropped. The body streams per statement:
  as the model's text grows, each statement that is complete (the next one started or a newline
  ends it) is sanitized with the same sanitizer used on save, checked individually against the
  catalogue, and yielded with its newline as soon as it passes; a statement that fails is
  skipped. The root statement is emitted when complete whether it arrives first or last. The
  single-statement replacement path does the same. When an attempt fails and is retried, the
  stream yields a sentinel that becomes a `{"type": "reset"}` SSE event before the retry's
  statements, clearing the live source; `done` still carries the final, fully checked source as
  the truth.
- **Visual pass**: after the view is saved, `Diagram`/`Artifact` statements that still have a
  brief and no drawing are drawn with the page visual pass (`draw_visuals` in
  `app/agents/web.py`). The updated source is saved and sent as a `visual` event; a drawing that
  fails is logged and leaves the saved view as it was.

Both prompts treat Explore as exploration, not tutoring: no quizzes, objectives or progress.
They ask for a visual-first view when the plan or preferences call for one, a short text view
otherwise, one striking bold line for a key fact, cited sources and no invented URLs.

### Model configuration and speed

Each Explore client can have its own OpenAI-compatible endpoint, key, model and extra request
body: the quick plan/predictor (`EXPLORE_FAST_BASE_URL`, `EXPLORE_FAST_API_KEY`,
`EXPLORE_FAST_MODEL`, `EXPLORE_FAST_EXTRA_BODY`) and the view writer
(`EXPLORE_WEB_BASE_URL`, `EXPLORE_WEB_API_KEY`, `EXPLORE_WEB_MODEL`,
`EXPLORE_WEB_EXTRA_BODY`). `*_EXTRA_BODY` is a JSON object merged into every request (for
example Nebius's `{"chat_template_kwargs":{"enable_thinking":false}}`). Without these, the
planner/writer fall back to the existing `LLM_*` and `WEB_*` settings, so Gemini/DeepSeek stay
the default. Keys are resolved per host: a fallback key is used only when its configured base
URL shares the target's host, and an endpoint with no matching key falls back to the planner
instead of sending a key to another host or passing an empty key to the SDK.

Real benchmark on the owner's PC with the captured quick-plan and view requests (Nebius Token
Factory, `https://api.tokenfactory.nebius.com/v1`):

- `Qwen/Qwen3.8-27B` with `extra_body={"chat_template_kwargs":{"enable_thinking":false}}` is the
  best pair: quick plan 1.9–2.2 s, view 1.5–1.9 s (first token 0.8 s), valid OpenUI root and
  good Spanish. Without that flag it thinks first and takes 4–7 s.
- Also valid but slower: `nvidia/Nemotron-3_5-Lightning` (no think; the plan is thin),
  `openai/gpt-oss-120b` (`reasoning_effort: "low"`), and
  `deepseek-ai/DeepSeek-V4.1-Flash-1017-fast` (no think; uneven, 5–11 s).
- In the app with Qwen for the quick plan and writer (planner and research tool loop still
  Gemini): first content 4.3–5.6 s (was 6.0–6.8 s) and view done 7.6–11.3 s.
- Remaining cost per call: about 1.1 s before anything (session in the database), then quick plan
  about 2 s and only then the writer (about 1 s to first token). The experiment for that is
  `EXPLORE_WRITER_NO_WAIT=true` (off by default): the writer starts at once from a provisional
  plan (the topic and the preferences, told to plan and write in one go) while the quick plan keeps
  running, and the plan's header, related topics and ghosts are merged in when it arrives. The
  trade-off is a view written without the plan's brief and without its sources, so the first view
  can be less on target and has no source image at first. Not measured
  here: compare both with `bench_explore.py --pipeline both` and keep the setting only if first
  content improves without a visible quality loss.

`backend/scripts/bench_explore.py` replays the quick-plan and view requests against one or more
provider/model pairs and reports quick-plan time, first-token time, total time and whether the
finished source parses to an OpenUI `Page` root. `--pipeline sequential|no-wait|both` runs the
current path, the writer that does not wait for the plan, or both side by side (default
`both`), and `--dry-run` prints the targets without calling any model:

```bash
cd backend
NEBIUS_API_KEY=... .venv/bin/python scripts/bench_explore.py --provider nebius
NEBIUS_API_KEY=... .venv/bin/python scripts/bench_explore.py --provider nebius \
  --model Qwen/Qwen3.8-27B \
  --extra-body '{"chat_template_kwargs":{"enable_thinking":false}}'
.venv/bin/python scripts/bench_explore.py --config targets.json --topic neuroscience
```

The benchmark needs real keys and therefore runs on the owner's machine; tests and this repo
contain no secrets.

### Open images

When the plan has no image source, the stream starts a parallel Wikimedia Commons lookup after
the target is built; with Monid research running it waits for the research and is skipped when Monid
brought a picture (search returns a direct `https` photo, its Commons page URL and the
artist/licence as `credit`). It runs beside the view writer and research pass, is bounded by
`EXPLORE_OPEN_IMAGES_TIMEOUT` (default 4 s) and never blocks the first content: a late result
arrives as a `source`/`update` on the saved view. `EXPLORE_OPEN_IMAGES=false` turns it off (tests
turn it off by default). The UI shows these and Monid image sources in an image gallery under
the view header, with the credit and a link to the source page; the sources popover also shows
`credit`. Sources normalize `credit` from Monid fields and keep it in the prompt.

### Branches and concepts

Each view carries 2 to 4 related items as its branches (the next doors under the generated
body): each keeps its title, icon, relation and `blurb` in the plan's `related`, the SSE `meta`
event, the saved View and the stored jsonb. The blurb is one plain line of at most 90
characters; normalization strips HTML, collapses whitespace and caps it. Clicking a branch
opens its view (`beside`, or `deeper` when its relation is `part_of`).

Concept links are Markdown links with the internal `concept:` scheme (`[synapse](concept:synapse)`)
written by the UI agent into Text/Markdown. The sanitizer allows them only as non-image Markdown
links and validates the slug against `^[a-z0-9-]{1,60}$`; an invalid slug unwraps to plain text.
Raw HTML stays stripped, images stay `https`, and `Card` href and sources stay `http(s)` only.
Opening a concept's own page sends a `deeper` step with a `span` piece (`ref` is the concept,
`text` the paragraph); the provisional plan is titled after the concept.

### Selection, fine pieces and feedback

Every meaningful part of a generated view is selectable at its own grain, not only the whole
top-level block. A piece carries `{kind, ref, text, grain, locator, label}`: `ref` is still the
statement name (or related title / concept), `grain` says what was clicked (`block`, `cell`,
`head`, `row`, `item`, `step`, `entry`, `node`, `arrow`, `card`, `logo`, `message`, `event`,
`bar`, `point`, `position`, `diagram`, `paragraph`, `list-item`, `text` or `concept`) and
`locator` is stable within the statement (`r0:c1`, `item:Synapse`, `bar:0:2`, `agent:step:1`).
Both prompts receive the fields, and a single-statement rewrite is told to keep the statement's
component and change only the selected grain. In the UI a left click is Curio and a right-click
is everything else. A left click on any word opens a Curio card about that word, anchored to it;
on a part with no word under the pointer (a chart bar or point, a diagram node, a table cell's
padding) the card is about the part's label, read in its block. A selected phrase opens Curio the
same way. The card is titled with the words the person clicked, never a concept link's slug, and
has no Explore button: exploring is another page, which the card's `+` opens as a *deeper* view
(and a related card or a view's own card opens its page with one click). A right-click (or the
keyboard context-menu key / Shift+F10) opens the gesture menu at the pointer on the finest grain
under it, or on the selected text as a `span` piece that can rewrite its containing statement.
Gestures that make no sense are hidden: related cards offer only deeper/beside, concepts offer
deeper/beside/compare, and compare is hidden while there is no other seen view. Buttons and
outside links keep their own job.

What each catalogue component exposes:
- `Text`: paragraphs, Markdown list items, concepts, text selections.
- `Table`: header cells, body cells and rows.
- `DescriptionList`: each item (term + definition).
- `Steps`: each step item.
- `Accordion`: each folded item (the trigger still opens it).
- `Cards` / `Card`: each card (a plain click opens it as a new view, or follows its outside link
  in a new tab).
- `ImageParts`, `ImageCards` and `KeyFigures`: the block as a whole (their parts are buttons and
  tiles of their own, not separately selectable).
- `Logos`: each logo item.
- `Figure`: each area, chip, label and arrow node; the figure background is the block.
- `Chart`: each bar, point and line-chart x position (left click and keyboard Enter pick the
  nearest mark and ask Curio about it; right-click hits the exact bar or point).
- `TerminalReplay`: each command/output entry.
- `AgentReplay`: each prompt, step and answer event.
- `Chat`: each message.
- `CodeWalkthrough`: each step; `CodeBlock`, `CodeDiff`, `Callout`, `Heading`, `Diagram` and
  `Artifact` are whole blocks (an Artifact's interior stays interactive; Tab + Enter selects the
  block). Any other click falls back to the top-level block.

Actions give immediate feedback where they were made: the selected piece shows a busy outline
and its bar shows `StatusText working` with a stop control while running; a new view reserves its
place with the header and skeleton and fills in as statements stream; related cards show their
own working line; preferences show the button loading. Failures keep a visible alert with a
Try again action that reruns the last request; a second click while busy is ignored, and done
unlocks the screen before any late research update or drawing arrives.

### Elicitive preferences and signals

Following Elicitive User Interfaces (arXiv 2609.23642), a generated view may carry one optional
`ask` attached to one top-level piece: `{piece, axis, prompt, options, answered}`, with `axis` one of
`visual`, `depth`, `density`, `pace`, a proposition of at most 6 words and exactly two options whose
labels are at most 2 words. The orchestrator only proposes one when the trail suggests a preference
is unclear; both the prompt and a code guard strip it after two asks were ignored in the session
(`asks_shown - asks_answered >= 2`) and on single-statement replacements. The ask is sent in `meta`,
saved on the view and rendered quietly under its piece with existing elastic-ui `Button`s; it
disappears when answered or when the view is left. Answering merges the chosen value into
`explore_prefs` and the session's `prefs`, marks the ask answered, and rewrites only that piece with
the new preference through the existing single-statement path.

The profile (3–4 plain controls: visual vs text, depth, density, pace) uses the library's
`RadioGroup` and saves through `explore_prefs`; changes apply to the next views. Each step may carry
`dwell_ms` for the view being left and the cumulative `skipped_by_back` count; together with the
session's view edges, links and known flags these become a compact `Behaviour in this session`
summary for the orchestrator (deeper, beside, compare, known, skipped_by_back, avg_dwell_ms).

### ML pieces

Small learned pieces sit around the agents and are optional at runtime: without an embeddings
key `get_embedder()` is `None` and Explore behaves as before.

- **Embeddings and positions**: each saved view embeds its title and summary, stores the vector
  and projects it deterministically into a `{x, y}` position in `[-1, 1]` (the view's offset
  inside its region, which `SpatialMap` maps into its own region box).
- **Revisit detection**: before planning a `deeper`, `beside`, `ghost` or `asked` view that opens
  a new view, the candidate title and selected piece are compared by cosine similarity against
  the session's views. Above `explore_dedupe_threshold`, the existing view is reused without
  calling the orchestrator or UI agent: its `parent_id` and `edge` stay untouched, a link
  `{from, to, kind}` is appended to the session's `links`, and the reused view is appended to the
  trail. The stream emits the updated `session`, `plan` and `done` with no tokens.
- **Ranking**: related topics and ghosts from the plan are ranked with MMR against the current
  view and what has been seen, plus a small region/relation coverage bonus; ghosts are capped at
  4 and repeats already in the session are removed.
- **Logging**: every session update logs one structured line `explore ml session_id=...
  repeats_avoided=... distinct_regions=...`.

### Monid

`backend/app/explore/monid.py` is a small HTTP client over Monid's REST API: discover (`POST
/v1/discover/endpoints`), inspect (`POST /v1/inspect`), run (`POST /v1/run`, with `maxCost`) and
poll (`GET /v1/runs/{runId}` until a final status). Both `POST /v1/run` and the poll send
`output=slice&outputMaxBytes=24000` so large tool outputs are trimmed at the source; `_compact`
stays as the second guard. Run cost is read from the sync `billing.reportedCost {value, unit}`
or the polled `cost {value, currency}`. The model gets three function tools: `find_tools`,
`tool_input` and `run_tool`. Without `MONID_API_KEY` the tools are not offered and Explore works
from the model alone. 402, 429, `MAX_COST_EXCEEDED`, timeouts and failed runs come back to the
model as short readable tool results instead of breaking the stream.

Sources normalize to `{title, url, kind, via, provider, image?, snippet?}`: `provider` is the
Monid provider slug (`via` remains `monid/<provider>/<endpoint>`), `image` is a direct `https`
URL matched case- and separator-insensitively from the item's image fields (`image`,
`image_url`, `imageUrl`, `thumbnail`, `thumbnail_url`, `thumbnailUrl`, `og:image`, `og_image`,
`images`, `images[0]`, or the item's own URL when it is an image; `http` and other schemes are
ignored). The source's `url` comes from `url`, `link`, `source_page_url`, or `id` when it is a
URL; `snippet` is plain text capped at 200 characters from `snippet`, `text`, `summary`,
`publication_info` (then other common description fields). Stream statuses are human and name
the tool layer, never endpoint paths: `Searching <query> · Monid`,
`Checking <displayName> · Monid`, `Reading <displayName> · Monid` and
`Fetching an image · Monid` for image tools.

Plan speed is bounded in the orchestrator: at most 5 lookups (`find_tools`, `tool_input`) and 3
runs per view, counted apart so looking never uses up the runs, each call timed out after about 12
s. `find_tools` results and `tool_input` schemas are cached per process (10 minutes, capped in
size, oldest evicted first). Each card shown to the model includes its `price` and `metrics`
(`status` and `runTimeMs.p50` when present). When an endpoint's input schema has its own `timeout`
parameter, it is passed at 10 seconds or less (also clamped in code). `_compact` trims long text
fields by keeping their head as valid JSON instead of cutting the JSON blindly, so a 20 KB
Wikipedia `text` keeps its beginning while the rest of the result stays readable.

**Known endpoints** (`backend/app/explore/playbook.py`). Monid's own `discover` ranks by meaning
over thousands of endpoints and is often wrong for a general topic (a backlink checker for "wikipedia
summary"), and each lookup costs 1 to 8 seconds of the model's turn. The orchestrator prompt now
lists the endpoints that were run live with the exact input shown (exa `/search`, parallel
`/image-search`, litescrape Wikipedia / Scholar / YouTube / Google Images / Yahoo Finance history,
crawl4ai arXiv) with their measured time and price, and tells the model to run them without
discovery and to use `find_tools` only for what the list does not cover. It is a starting point,
not a gate: any endpoint still works. Measured on four topics against the previous prompt: first
run at 3.3 s instead of 10.6 s, no lookups instead of 3, two runs instead of one, first real source
at 6 s instead of 14 s, whole research pass 23 s instead of 31 s. `backend/scripts/bench_monid.py`
repeats the measurement with the real Monid and model; `litescrape /google/news` is left out of
the list because it takes more than 12 s. A turn's tool calls run at once when the model asks for
several (`parallel_safe` on the runner), so two slow searches cost the longer one.

**Discovery measured, and why the list stays.** `backend/scripts/bench_discovery.py` asks `discover`
(free) for 120 topic and need pairs (30 topics in 13 fields, some in Spanish; facts, images and two of
news, papers, video, data each), and a model scores each card against the topic with written criteria
(2 good fit, 1 weak, 0 unrelated; a sample was read by hand). `discover` indexes the endpoints'
descriptions, not content, so a query made of the topic's words finds tools about unrelated things
(a Twitter scraper for "the Roman aqueducts"). Written as the tool wanted ("search news articles by
keyword"), it finds the right one:

| way of asking | first result a good fit | a good fit in the first five | seconds |
|---|---|---|---|
| the topic as it is | 3% | 9% | 1.7 |
| need's name + topic | 16% | 36% | 1.3 |
| model writes one query | 74% | 90% | 3.7 |
| model writes three, merged | 78% | 97% | 6.7 |
| those candidates read with `inspect`, model picks | 88% | 98% | 11.3 |
| the fixed list's endpoint (for reference) | 94% | 94% | 0 |

The picker is near perfect for facts, news, images, papers and video (100% on 98 pairs) and weak
for data (36% after correcting the judge: Google Dataset Search returns links to datasets, and
Google Sports needs a knowledge-graph id nobody has). Run for real, the data tools it chose gave one
list-listed price series, one nutrition table (at $0.02) and little else.

The whole pass on 13 topics, one run each, the model with its tool loop: the prompt as it is, with
the list demoted to a fallback ("soft"), with `find_tools` first for every need ("forced"), and with
no list ("pure"). Median seconds to the first real source: 6.9, 6.6, 11.0 and 15.6; median total
27.2, 27.7, 31.6 and 38.2; lookups per view 0, 0.3, 1.7 and 4.6; sources 2.2, 2.3, 2.2 and 1.8;
share of sources the judge calls on topic 90%, 97%, 92% and 86%; about $0.002 a view in all four.
"Soft" is the current behaviour in practice: the model keeps running the list. Forcing discovery
chose the same endpoints (parallel image search, exa, Wikipedia) after 4 to 8 more seconds, and
without the list it was slower and brought fewer sources. So discovery is not on the path of the
first view. Where it could still help is a field's own data (markets, sport, nutrition), after the
view is saved, in the data pass that does not hold the first piece back; that needs a judge that
reads what a tool returns, not its card.

**Catalogue index, discovery filters and fact-check measured** (`backend/app/explore/catalog.py`,
`scripts/bench_catalog.py`, `scripts/bench_verify.py`). Monid publishes its catalogue as public
Markdown: `/tools.md` (113 categories, a line each) and `/tools/<category>.md` (at most 50 endpoints
with what each does and its price). `discover` also takes `category` (the slug), `minScore`
(0 to 2) and `readonly`, and `POST /v1/discover/categories` groups matches with a count. The same
30 topics and 120 topic/need pairs, the same judge, re-run on the same day (the baselines move a few
points between days). First result a good fit, all needs, and without the data need (98 pairs;
the catalogue has no film, history or food data, so data is limited by coverage, not by choice):

| way in | all | without data | data | seconds |
|---|---|---|---|---|
| model writes one query (baseline) | 79% | 88% | 41% | 3.1 |
| the same, 3 queries merged | 84% | 93% | 45% | 5.0 |
| read with `inspect`, model picks | 93% | 100% | 64% | 9.1 |
| index, model picks the category and writes the query, `discover` inside it | 80% | 93% | 23% | 3.7 |
| the same, then `inspect` and pick | 85% | 99% | 23% | 7.2 |
| index, model picks the category, reads its page and picks (no `discover`) | 85% | 100% | 18% | 4.2 |
| `discover/categories` counts, model picks the category, `discover` inside | 83% | 92% | 45% | 3.9 |
| the fixed list's endpoint (reference) | 95% (98 pairs) | 95% | - | 0 |

Reading the category page is the best way found to choose a tool for facts, news, images, papers
and video: 98 of 98 first picks were a good fit, in 4 s and with no `discover`. Inside a category,
`discover` still ranks "reverse image search" endpoints first for an image need (5 of its 7 misses).
A model that sees the counts or the whole index picks a general web search for the data need more
often than a field category, because there is rarely one (Tesla stock found `equities`, Bitcoin
`token-prices`).

`minScore` does not help. The scores are all between 0.7 and 0.8 and do not separate good from bad
(median 0.754 for good cards and 0.725 for bad ones from a rewritten query; for the topic as it is,
0.761 and 0.740), so a floor removes good cards as fast as bad ones: at 0.7 the first result is a
good fit 78% of the time (79% without a floor) and 3% of queries come back empty; at 0.74, 72% and
10%; at 0.78, 66% and 19%. It is a parameter of the API, and no value was worth sending.

The whole pass on the same 13 topics and 6 more with a tool of their own field (weather, patents,
Hacker News, census, GitHub, a World Cup): the prompt as it is; the same plus the index and
`browse_category` ("catalogue"); and the index with no fixed list ("catalogue only"). Means over 13
topics: first real source 8.0 s, 7.0 s and 18.7 s; total 29.2 s, 27.6 s and 39.5 s; lookups 0, 0 and
4.5; sources 2.0, 2.2 and 1.8; share on topic 92%, 90% and 92%; about $0.003, $0.003 and $0.007 a
view. With the list present the model keeps running the list (0 lookups on 18 of the 19 topics): the
index only changed the pass for Hacker News, where it read the category, ran `anyapi
/hackernews.search` and brought three real threads instead of web pages about them. Without the
list the model chose general tools anyway (Tavily, Google Images, one `nasdaq` quote for Tesla)
after 4 to 6 lookups. So the catalogue does not belong on the path of the first view either. Behind
`EXPLORE_MONID_CATALOG=true` (off by default) the research pass gets the index, `browse_category`
and `find_tools(category=...)`; with it off nothing changes.

Fact-check, run for real on eight statements a writer states from memory (four true, four wrong:
a year off by one, a swapped work, an invented gross, a date in force against a date of
application). `parallel /decisions` ($0.001 a call, 2.4 to 3.3 s) gave the probability that a
statement is true from live web evidence, plus the pages it read: 0.99 to 1.0 on the true ones
and 0.01 to 0.02 on the wrong ones when each statement goes alone, 0.81 to 1.0 and 0.05 to 0.13
when all eight go in one call (also $0.001 and 2.4 s, but its pages are pooled, not one set per
statement). `exa /answer` ($0.005, 3 to 4.5 s) also got all eight and writes the correct fact
with its citations ("The GDPR entered into force on 24 May 2016 and became applicable from 25 May
2018"). `typesafe /systemone`, the endpoint of the Decision Models category ($0.00001, 4.5 to 6
s), judges with no evidence: right on all eight (0.89 to 0.98 on the true ones, 0.04 to 0.37 on the
wrong ones, Descartes the weakest), but with no source, so it is memory checking memory. The HeyGen endpoint of that category was not run for
the same reason. Eight well-known statements is a small set; it shows the endpoints work, not their
error rate.

A provider's own error (HTTP 422, missing `model` field in `typesafe`) comes back from Monid as a
run with status `COMPLETED`, `output` null and no charge; `run` returns it with `httpStatus` 422,
which the model reads, so a caller that only looks at `status` takes it for success.

**What Monid brings is reused.** A new view is written from the sources already saved on the view
in focus (and on a ghost's parent): `inherited_sources` hands them, with their snippets, to the quick
plan, the research, the writer and the pieces, so the view starts from real material with no wait
and the research does not fetch it again. Their pictures are not offered to the new view, and the
writer is told the view in focus is context, not a template. For that to hold when the person opens
the next view before the research ends, every source that arrives after a view is saved is stored on
it at once (with an `update` event), instead of only when the research finishes. The numbers a run
returns (a price series, a table, anything with no pages to cite) are kept rounded, with unix times
written as dates, and announced on the step's event queue; once the view is saved the writer may add
one Chart, Table or KeyFigures drawn from them (`write_with_data`), and the result is discarded if it
would change or lose a statement the view already had or if a piece was drawn in the meantime. The
Wikimedia Commons image is now the fallback: it waits for the research and is skipped when Monid
brought a picture. The sources popover ends each line with `via Monid · <provider>`.

Monid spend is reserved atomically in Postgres before each run: `explore_reserve_cost` increments
`cost_usd` only when `cost_usd + amount <= explore_session_budget`, and
`explore_adjust_cost` reconciles the reservation with the reported cost afterwards (delta
`actual - reserved`). The amount reserved and passed as `maxCost` is
`min(explore_max_cost_per_run, remaining budget)`, so two concurrent runs cannot push a session
past its budget. A failure without billing adjusts back to zero; a client-side or poll timeout
keeps the reservation (Monid may have billed it), and failure statuses carry any reported billing
so the reservation is reconciled to it when present.

### Prediction, prefetch and its cost checkpoint

Explore predicts the next click in the background without ever blocking the view writer.

- **Predictor interface** (`backend/app/explore/predict.py`): `predict(view, history, prefs)`
  returns ranked candidates drawn only from what the view actually offers: concept links in its
  OpenUI source, related cards and ghosts. `LLMPredictor` asks Explore's fast model (when
  `EXPLORE_FAST_MODEL` is set) to rank them using the person's recent offered/clicked history and
  preferences; without a fast model, or on any model error, a deterministic fallback orders them
  and never invents a key. A per-person model can replace it without touching the stream,
  prefetch cache or logging.
- **While the view streams**: as soon as the first concept link appears, `start_predictions`
  starts a background pass (never on the stream's critical path). Every offered concept gets a
  short pre-warmed Curio card (`start_card` / `take_card`, bounded cache and limits), so clicking
  a concept can show its card at once via `explore_card`; a miss returns null quickly and the
  normal Curio stream answers. When the view is saved, any concepts/pieces that arrived later
  are carded too, all offered keys are logged, and the top one or two related/ghost candidates
  warm a tool-free plan.
- **Hover/focus prefetch**: hovering or keyboard-focusing a related item or ghost for 500 ms
  calls `explore_prefetch`, which runs the orchestrator plan in a background thread. Prefetch is
  now tool-free: `run.monid` is cleared for the prefetch plan, so there is **no Monid spend
  before a real click**, even when Monid is configured. The cached plan, statuses and sources
  are keyed by `(user, session, from view, gesture, normalized title)` for 2 minutes; `deeper`
  and `beside` on the same title share a key. A matching stream still checks revisit dedupe
  first, then reuses the cached plan (waiting for an in-flight one instead of starting another)
  and goes straight to the UI agent with no second orchestrator call; the prefetched plan still
  passes the ask guard before it is saved.
- **Limits and cancellation**: at most 2 plan prefetches in flight per session and 6 per view,
  at most 4 concept cards in flight and 8 per view, bounded caches with TTL (oldest evicted),
  and deleting a session purges its plan cache, cards, counters and prediction log. All
  background work is a small daemon task with a cache key, not an agent loop. `EXPLORE_PREFETCH`
  (default true) turns the whole path off without changing the normal Explore flow.
- **Logging and hit rate**: `explore_clicks` records what was offered and what was clicked per
  person; `explore_click` marks a click (or adds an unoffered click) and returns the hit rate,
  `explore_predict_stats` reports `{offered, clicked, hit_rate}`, and structured
  `explore predict session_id=... offered=... clicked=... hit_rate=...` lines are logged. If the
  migration is not applied, these calls degrade to zero/empty and Explore still works.

### Streaming and cost control

Actions are registered in `backend/app/actions/explore.py` (`min_role="student"`, not chat or MCP
tools): `explore_sessions`, `explore_session`, `explore_start`, `explore_step`, `explore_prefetch`,
`explore_card`, `explore_click`, `explore_predict_stats`, `explore_known`, `explore_prefs`,
`explore_profile` and `explore_delete`. `explore_profile` returns
`{prefs, has_prefs}` so the first-time setup follows the person. `POST /explore/stream` runs
through the same checks and emits one JSON object per `data:` line, in this order:

1. `session` (start only) immediately, with regions still empty, and a provisional `plan` with
   the final view id and a title taken from what is already known (`provisional: true`) before
   any model call. A revisit emits the updated `session` (with its new link), `plan` and `done`
   and nothing else.
2. With Monid available, the fast tool-free plan and the tool-backed research pass start at once.
   The fast final `plan` arrives first (`provisional: false`), with the real title/icon/region,
   and for start a second `session` with the real regions; live `status` per Monid tool call and
   `source` per real item are yielded while the UI stream runs. A prefetched plan still replays
   its transcript and skips the orchestrator, and a tool-free/over-budget step runs its one plan
   in a worker thread. Deterministic fake timing (1.2 s tool loop, 0.15 s quick plan, 0.15 s to
   first statement) gives final plan 1.20 s → 0.15 s and first content 1.36 s → 0.31 s; real
   model and Monid timings depend on the configured services.
3. `token` per completed, sanitized and individually checked statement (the root included,
   wherever it appears) as soon as it is ready; a `reset` before a retry's statements clears the
   live source. Statuses and sources arriving during the stream are emitted between tokens.
4. `meta`, then `done` with the final fully checked saved view (the view is saved and usable
   here, and the client unlocks immediately). If the research pass is still running, the stream
   waits up to about 20 s for it and emits an `update` with the whole view carrying its real
   sources/related/ghosts; after `done` a `visual` carries the whole updated view when a drawing
   was added, or a short `error` is emitted on failure. A late `update` or `visual` patches the
   saved view in the client cache without disturbing a newer stream.

The header therefore arrives in well under 2 s, while statuses and sources arrive during the
slower planning work. If the client closes the stream mid-flight, the generator's `finally`
restores the provisional trail entry (unless the view was saved), signals the planner thread to
stop before any further Monid tool call, and removes a `start` session that never saved a view.

Cost control is at the tool boundary: each Monid run is capped by `explore_max_cost_per_run`
(default 0.05 USD) and the session's remaining budget in `explore_session_budget` (default 1.00
USD) is reserved atomically in `explore_sessions.cost_usd` before the run (see Monid above). Once
a session reaches the budget, Monid runs are refused and tools are dropped for subsequent steps,
with a warning logged; Explore keeps working without them.

Cost is never shown to the student. Every Monid run writes a structured log line
(`explore monid run session_id=... provider=... endpoint=... run_id=... cost_usd=...
session_cost_usd=...`), and the session total stays in `explore_sessions.cost_usd`. The existing
`ai_log` / `ai_passes` mechanism is tied to notes, pages and daily passes (its action and source
values have no tool-run kind, and the admin screen groups entries by pass), so Monid runs are not
forced into it; admins get the structured line and `cost_usd` instead.
