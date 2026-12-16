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
  preferences, the trail of visited view ids, the estimated tool spend and timestamps.
- `explore_views` holds one generated view: title, icon, region, summary, OpenUI Lang source,
  sources, related topics, ghosts, `known` and optional map position. `parent_id` and `edge`
  record the gesture that opened it.

A small `explore_prefs` table keeps each person's default preferences for new sessions. Every
read and write filters by the caller's `user_id`; sessions are never written into notes or pages.

### Agents

- **Orchestrator** (`explore_model`, falling back to `chat_model`, then `llm_model`): reads the
  topic, regions, preferences, trail, current view, gesture and piece; may call Monid tools; and
  answers JSON with the view's title, icon, region, summary, brief, sources, related topics and
  ghosts (and the topic's regions on start).
- **UI agent** (`explore_web_model`, falling back to `web_model`, then `llm_model`): turns the
  brief and sources into OpenUI Lang over the existing page catalogue, streamed. On `what_if`,
  `rewrite` or a selected piece it writes only the replacement statement. Its prompt prefers
  `Figure`/`Chart` for a hero (drawn instantly from the catalogue) and keeps `Diagram` for a
  real picture such as a molecule, an anatomy or a mechanism.
- **Visual pass**: after the view is saved, `Diagram`/`Artifact` statements that still have a
  brief and no drawing are drawn with the page visual pass (`draw_visuals` in
  `app/agents/web.py`). The updated source is saved and sent as a `visual` event; a drawing that
  fails is logged and leaves the saved view as it was.

Both prompts treat Explore as exploration, not tutoring: no quizzes, objectives or progress.
They ask for a visual-first view when the plan or preferences call for one, a short text view
otherwise, one striking bold line for a key fact, cited sources and no invented URLs.

### Monid

`backend/app/explore/monid.py` is a small HTTP client over Monid's REST API: discover (`POST
/v1/discover/endpoints`), inspect (`POST /v1/inspect`), run (`POST /v1/run`, with `maxCost`) and
poll (`GET /v1/runs/{runId}` until a final status). The model gets three function tools:
`find_tools`, `tool_input` and `run_tool`. Without `MONID_API_KEY` the tools are not offered and
Explore works from the model alone. 402, 429, `MAX_COST_EXCEEDED`, timeouts and failed runs come
back to the model as short readable tool results instead of breaking the stream.

Plan speed is bounded in the orchestrator: at most 3 tool calls per view (discovery counts),
each call timed out after about 12 s, and `find_tools` results are cached per process for 10
minutes keyed by the query, so repeated discovery is free.

### Streaming and cost control

Actions are registered in `backend/app/actions/explore.py` (`min_role="student"`, not chat or MCP
tools): `explore_sessions`, `explore_session`, `explore_start`, `explore_step`, `explore_known`,
`explore_prefs`, `explore_profile` and `explore_delete`. `explore_profile` returns
`{prefs, has_prefs}` so the first-time setup follows the person. `POST /explore/stream` runs
through the same checks and emits one JSON object per `data:` line, in this order:

1. `session` (start only) immediately, with regions still empty, and a provisional `plan` with
   the final view id and a title taken from what is already known (`provisional: true`) before
   any model call.
2. Live `status` per Monid tool call as it starts and `source` per real item as it returns: the
   orchestrator runs in a worker thread and the generator drains its queue while it works.
3. The final `plan` once the orchestrator answers, with the real title/icon/region
   (`provisional: false`), and for start a second `session` with the real regions.
4. `token` per streamed OpenUI Lang chunk, `meta`, `done` with the saved view, and after `done`
   a `visual` with the whole updated view when a drawing was added, or a short `error`.

The header therefore arrives in well under 2 s, while statuses and sources arrive during the
slower planning work.

Cost control is at the tool boundary: each Monid run is capped by `explore_max_cost_per_run`
(default 0.05 USD) and the session's accumulated spend in `explore_sessions.cost_usd` is compared
with `explore_session_budget` (default 1.00 USD). Once a session reaches the budget, Monid tools
are dropped for that session and a warning is logged; Explore keeps working without them.
