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
- **Map** — zooming out shrinks the focus into its place among everything you've seen. Jump to
  any view (cached, instant) or pick two to compare.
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
always UI. It acts on what's in focus. With a piece or a span selected, it changes only that piece. With
nothing selected, it adds to the current view, or opens a new view (an "asked" edge on the map)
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

Two tables, private to the person who made them:

- `explore_sessions` holds the topic, the topic's regions (4 to 7 on start), the person's
  preferences, the trail of visited view ids, revisit links `{from, to, kind}`, ask counters,
  implicit behaviour signals, the estimated tool spend and timestamps.
- `explore_views` holds one generated view: title, icon, region, summary, OpenUI Lang source,
  sources, related topics, ghosts, `known`, optional map position and an optional elicitive `ask`. `parent_id` and `edge`
  record the gesture that first opened it; a revisit adds a session link and never rewrites
  them.

A small `explore_prefs` table keeps each person's default preferences for new sessions. Every
read and write filters by the caller's `user_id`; sessions are never written into notes or pages.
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
  it is told to place it once as `Card(title, text?, href?, image?)` with `image` set to that
  source's image URL (the catalogue's only image prop today; there is no hero image component),
  or in the hero when the catalogue supports an image there. After the UI agent writes, the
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
component and change only the selected grain. In the UI a direct left click selects the finest
grain under the pointer and opens a gesture bar next to it; a right-click (or the keyboard
context-menu key / Shift+F10) opens the same actions at the pointer, and a text selection is a
`span` piece that can rewrite its containing statement. Gestures that make no sense are hidden:
related cards offer only deeper/beside, concepts offer deeper/beside/compare (left click opens
Curio, with See more as deeper), and compare is hidden while there is no other seen view.

What each catalogue component exposes:
- `Text`: paragraphs, Markdown list items, concepts, text selections.
- `Table`: header cells, body cells and rows.
- `DescriptionList`: each item (term + definition).
- `Steps`: each step item.
- `Accordion`: each folded item (the trigger still opens it).
- `Cards` / `Card`: each card (a plain click selects it; a modifier-click follows its link, and
  the gesture bar keeps an open-link action).
- `Logos`: each logo item.
- `Figure`: each area, chip, label and arrow node; the figure background is the block.
- `Chart`: each bar, point and line-chart x position (left click and keyboard Enter pick the
  nearest mark; right-click hits the exact bar or point).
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

Plan speed is bounded in the orchestrator: at most 3 tool calls per view (discovery counts),
each call timed out after about 12 s, and `find_tools` results are cached per process for 10
minutes keyed by the query, so repeated discovery is free. The `find_tools` cache is also capped
in size (oldest entries evicted first). Each card shown to the model includes its `price` and
`metrics` (`status` and `runTimeMs.p50` when present); the orchestrator prompt prefers
healthy/stable, fast and cheap endpoints, small result counts and fast modes (such as exa
`type: "lite"` with `numResults <= 5`, or parallel `mode: "fast"`), and lists as non-binding
hints the default toolkit exa `/search` for recent web, parallel `/image-search` for images,
litescrape `/google/scholar` for papers and litescrape `/wikipedia/article` for grounding. When
an endpoint's input schema has its own `timeout` parameter, it is passed at 10 seconds or less
(also clamped in code). `_compact` trims long text fields by keeping their head as valid JSON
instead of cutting the JSON blindly, so a 20 KB Wikipedia `text` keeps its beginning while the
rest of the result stays readable.

Monid spend is reserved atomically in Postgres before each run: `explore_reserve_cost` increments
`cost_usd` only when `cost_usd + amount <= explore_session_budget`, and
`explore_adjust_cost` reconciles the reservation with the reported cost afterwards (delta
`actual - reserved`). The amount reserved and passed as `maxCost` is
`min(explore_max_cost_per_run, remaining budget)`, so two concurrent runs cannot push a session
past its budget. A failure without billing adjusts back to zero; a client-side or poll timeout
keeps the reservation (Monid may have billed it), and failure statuses carry any reported billing
so the reservation is reconciled to it when present.

### Prefetch and its cost checkpoint

Hovering or keyboard-focusing a related item or a ghost for 500 ms calls `explore_prefetch`
with the session, view, gesture, piece or ghost. The web debounces it, cancels it when the pointer
leaves first and never fires it on touch; on the map, ghost hover comes from `SpatialMap`'s
`hover` event. The action returns `{ok, key}` quickly and runs the orchestrator (plan plus Monid
tools) in a background thread. The resulting plan, statuses and sources are kept in a process
cache keyed by `(user, session, from view, gesture, normalized title)` for 2 minutes. `deeper`
and `beside` on the same target title share one key, so hovering a related item warms the plan
for a `deeper` click too while the saved view keeps the edge of the actual click. A matching
stream still checks revisit dedupe first, then reuses the cached plan (waiting for an in-flight
one instead of starting another), replays its statuses and sources, and goes straight to the UI
agent with no second orchestrator call; the prefetched plan still passes the ask guard before it
is saved. Hits and misses are logged per session as structured `explore prefetch` lines.

This is the cost checkpoint for prefetch: at most 2 prefetches in flight per session and at most
6 per view; a prefetch's Monid spend is charged to the session's `cost_usd` budget whether or
not the target is clicked. The prefetch cache and per-view counters are bounded by size and TTL
(oldest evicted), and deleting a session purges its cached entries and counters. A stream waits
at most about 10 seconds for an in-flight prefetch and then falls back to a normal orchestrator
run. `explore_prefetch` (env `EXPLORE_PREFETCH`, default true) turns the whole path off without
changing the normal Explore flow.

### Streaming and cost control

Actions are registered in `backend/app/actions/explore.py` (`min_role="student"`, not chat or MCP
tools): `explore_sessions`, `explore_session`, `explore_start`, `explore_step`, `explore_prefetch`,
`explore_known`, `explore_prefs`, `explore_profile` and `explore_delete`. `explore_profile` returns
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
