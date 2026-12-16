# Explore mode: shared build contract (orchestrator → build agents)

Read-only for build agents. The orchestrator (Claude Opus) owns it. If you must deviate, do it,
and say exactly what and why in your final report.

Product docs: `/home/agent/explore-work/brief/explore.md` (concept), `brief_noche.md` (the brief),
`explorar.html` (prototypes; **J is the chosen one**), screenshots of J in
`/home/agent/explore-work/shots/j*.png`.

## Shape (prototype J)

- `/explore` screen of its own, in the sidebar. Starts with a blank field "What do you want to learn
  today?" (no suggestions). First time only: a light setup (text vs visual, overview/balanced/deep,
  topics you already know as chips, pace). Skippable.
- **Focus**: one full generated view (OpenUI Lang) at a time, replaced in place. Header (icon +
  title), the generated body, a side list of related topics (typed relation), source chips.
- Every top-level block of the view, and every related item, is a **piece**: click selects it and
  shows a small gesture bar: *deeper* ↓, *beside* →, *compare with…*, *what if…*, *rewrite*, *I know
  this* ✓. A text span selection also counts as a piece.
- **Bottom-centre input** (Monogram style), always there. Not a chat: no bubbles, no history; the
  answer is always UI. With a piece selected it shows the piece as a chip and changes only that
  piece ("Change this…"); with nothing selected it adds to the view or opens a new view ("asked").
- **Map** (zoom out: button, wheel/pinch out, or `Esc`): a semantic map of the session: regions
  (the topic's territory, e.g. Molecules · Cells · Circuits · Brain · Behaviour · Disease) with fog
  over unseen parts, view nodes placed by meaning inside their region, typed edges, the trail as a
  numbered path, **ghosts** (faint half-made nodes for near-but-unseen topics; opening one generates
  it). Semantic zoom: far = region labels + dots, near = node labels, nearer = mini cards. Click a
  node to jump (cached view, instant). A timeline scrubber above the input replays the trail.
- Back / forward through the trail (top-left), plus a profile (preferences) button.

## Data (Supabase, migration `explore`)

```
explore_sessions(id uuid pk, user_id uuid → profiles, topic text, regions jsonb [] ,
  prefs jsonb {}, trail jsonb [] (view ids in visit order), cost_usd numeric default 0,
  created_at, updated_at)
explore_views(id uuid pk, session_id → explore_sessions on delete cascade, parent_id uuid null,
  edge text  -- start|deeper|beside|compare|what_if|rewrite|asked|ghost
  title text, icon text, region text, summary text, source text (OpenUI Lang),
  sources jsonb [] , related jsonb [] , ghosts jsonb [] , known bool default false,
  position jsonb null {x,y} , created_at)
```
Private to the person who made it (every read/write filters by `user_id`). Never written into
notes or pages.

## Shapes returned to the web

```
Session = {id, topic, regions: [{id, title, icon}], prefs, trail: [viewId], created_at}
View = {id, session_id, parent_id, edge, title, icon, region, summary, source,
        sources: [{title, url, kind: "paper"|"web"|"news"|"image"|"data"|"video", via: "monid/<provider>/<endpoint>"}],
        related: [{title, icon, relation}],   // relation: part_of|leads_to|causes|example_of|contrasts|precedes|used_in|related
        ghosts: [{title, icon, region, relation, from: viewId}],
        known, position}
```
`icon` is a name from the app's icon set (the same names OpenUI `Label`/`Chip` icons use).

## Actions (registry `backend/app/actions/explore.py`, all `min_role="student"`, `tool=False`, `mcp=False`)

| name | method | read_only | params | returns |
|---|---|---|---|---|
| `explore_sessions` | GET | yes | – | `[{id, topic, created_at, views: n}]` newest first |
| `explore_session` | GET | yes | `session_id` | `{session: Session, views: [View]}` |
| `explore_start` | POST | no | `topic`, `prefs?` | `{session, view}` (non-streaming path) |
| `explore_step` | POST | no | `session_id`, `from_view_id?`, `gesture`, `piece?`, `text?`, `compare_with?`, `ghost?` | `{view, replaced?: bool}` |
| `explore_known` | POST | no | `view_id`, `known` | `{view}` |
| `explore_prefs` | POST | no | `prefs` (partial, merged) | `{prefs}` (stored per user, used as the default for new sessions) |
| `explore_delete` | POST | no | `session_id` | `{ok}` |

`gesture` ∈ `start|deeper|beside|compare|what_if|rewrite|asked|ghost`. `piece` is the selected
piece: `{kind: "block"|"related"|"span", ref: <OpenUI statement name or related title>, text}`.
`what_if` and `rewrite` with a block piece regenerate **only that statement** and return the same
view id with `replaced: true` (the source changes in place). `asked` without a piece either adds
to the current view (same id, `replaced: true`) or opens a new view, the agent decides.

## Streaming (the path the screen uses)

`POST /explore/stream` (like `/chat/stream`, SSE, same params as `explore_step` plus `topic`/`prefs`
when `gesture=start`; validated through the same action so role/params are checked once).
Events, one JSON per `data:` line:

```
{"type":"session","session":Session}            // start only, first event
{"type":"plan","view":{id,title,icon,region,parent_id,edge}}   // < 2 s: the screen swaps in a skeleton with the header
{"type":"status","text":"Searching recent papers"}  // each tool call (Monid), short, human
{"type":"source","source":{...}}                  // each real item found
{"type":"token","text":"..."}                     // OpenUI Lang chunks of the view's source (or of the one statement on replace)
{"type":"meta","related":[...],"ghosts":[...],"summary":"..."}
{"type":"done","view":View}                        // saved
{"type":"error","message":"..."}                   // written for the person, short
```

## Agents (OpenAI SDK, own loop, `backend/app/explore/`)

1. **Orchestrator** (`explore_model` → `chat_model` → `llm_model`, fast): reads session context
   (topic, regions, prefs, trail titles, the view in focus, the gesture, the piece, the text) and
   may call Monid tools; answers JSON: `{title, icon, region, summary, brief, sources, related,
   ghosts}`. On `start` it also sets the topic's 4–7 regions.
2. **UI agent** (`explore_web_model` → `web_model` → `llm_model`): writes the view in OpenUI Lang
   over the existing catalogue (`app/agents/openui`, full prompt), from the brief and the sources;
   streamed. On replace, writes only the one statement.
3. **Monid tools** (`backend/app/explore/monid.py`, REST `https://api.monid.ai`, bearer
   `MONID_API_KEY`): `find_tools(query)` → `POST /v1/discover/endpoints`, `tool_input(provider,
   endpoint)` → `POST /v1/inspect`, `run_tool(provider, endpoint, input)` → `POST /v1/run` (with
   `maxCost`), polling `GET /v1/runs/{id}` on 202. The agent chooses tools freely. Without the key
   the tools are not offered and Explore still works on the model alone (cleanly, no error).
   Cost control point: `explore_max_cost_per_run` (default 0.05 USD), `explore_session_budget`
   (default 1.00 USD, tracked in `explore_sessions.cost_usd`); over budget → tools are dropped for
   that session, logged.

## elastic-ui piece for the map

`SpatialMap` (new, in elastic-ui, `packages/elastic-ui/src/components/spatial-map/`), Vue 3:
props `regions[{id,title,icon?}]`, `nodes[{id,title,icon?,region,x?,y?,known?,ghost?,current?}]`,
`edges[{from,to,kind,label?}]`, `trail[id]`, `focus?: id`; emits `open(id)`, `openGhost(id)`,
`compare([a,b])`; slot `node` for the mini card at near zoom. Pan (drag), zoom (wheel, pinch,
buttons, fit), semantic zoom levels, fog per region that clears with the nodes seen, typed edge
styles, numbered trail, keyboard (`+`/`-`/`0`/arrows). `prefers-reduced-motion` respected.
Plus `TrailScrubber` (timeline over the trail) if `timeline` doesn't cover it.

## Research decisions (docs/explore-research.md, PR #29) — apply them

- Gesture bar: only on explicit selection, anchored to the piece, ≥32 px targets, tooltips with
  shortcut; order deeper, beside, compare, what if, rewrite, I know this. No permanent toolbar.
- Start view = breadth: overview + the 4–7 regions as doors with scent (relation words). Depth-first
  only for a narrow query or `prefs.depth == "deep"`.
- No hint copy anywhere; every gesture has a visible fallback (buttons for map/zoom/fit, tooltips).
- Latency: <100 ms local feedback; cached views instant; `plan` < 2 s; skeleton + real tool
  statuses + streamed statements; >10 s keep last good content + cancel. Prefetch on hover intent.
- Map: 3 zoom levels, stable positions, restored viewport, ≤ 4 ghosts, numbered trail.
- Elicitation: one skippable setup; ≤ 1 ambient ask per view placed on a piece; stop after 2 ignored.
- Repetition: embeddings (existing `get_embedder`) on title+summary; skip near-duplicates (cos ≥ .90);
  MMR + region coverage for related and ghosts.

## Contract v2 — latency and visuals. Supersedes the event order above.

Stream events, in order:
1. `{"type":"session","session":Session}` — start only, **immediately** (regions may be `[]` yet).
2. `{"type":"plan","view":{id,title,icon,region,parent_id,edge,provisional:true}}` — **immediately,
   before any model call** (< 300 ms). The id is final. Title comes from what's already known:
   start → the topic; deeper/beside/ghost on a related item or ghost → its title; compare → "A · B";
   asked → the typed text (trimmed); what_if/rewrite/in-place → the current view's title. Icon/region
   may be empty.
3. `status` / `source` events **live**, as each Monid tool call starts / returns (not buffered).
4. `{"type":"plan","view":{...,provisional:false}}` — again once the orchestrator answers, with the
   real title/icon/region. The screen updates the header in place (no re-mount).
   For start, also `{"type":"session","session":Session}` again with the real regions.
5. `token` … , `meta`, `done` as before.
6. **New** `{"type":"visual","view":View}` — after `done`, when the view had `Diagram`/`Artifact`
   statements with a brief and no drawing: the server draws them (existing `draw_visuals` in
   `app/agents/web.py`) and sends the whole updated view; it's saved. The screen swaps the source in
   place. Until then a Diagram without `svg` shows the library's skeleton.

**New action** `explore_profile` (GET, read_only): `{prefs, has_prefs: bool}` — the saved per-user
prefs, so the first-time setup follows the person, not the browser.

## Contract v3 — Phase 2: demo-ready with Monid. Branch `explore/demo` (from `explore/integration`).

- **Source shape** grows: `{title, url, kind, via, provider, image?, snippet?}` — `provider` is the
  Monid provider slug (e.g. `exa`), `via` stays `monid/<provider>/<endpoint>`; `image` is a direct
  image URL when the item is or has an image; `snippet` ≤ 200 chars.
- **Status text** is human and names the tool layer briefly: "Searching recent papers · Monid",
  "Fetching an image · Monid" (no endpoint paths).
- **Media**: the orchestrator may use Monid to fetch a real image (or data/number) when it helps
  the view (visual-first prefs especially). The UI agent may put a fetched image in the view —
  the frontend renders remote `https` images only from `sources[].image` (no arbitrary URLs).
- **Cost** never shows to the student. Each Monid run's cost is recorded where the admin sees AI
  activity (reuse the existing AI log / pass stats mechanism if one fits), plus `cost_usd`.
- **Sessions**: past sessions are listed nested under Explore in the sidebar (newest first, the
  topic as label), with delete through the library's own row action pattern. `explore_sessions`
  already exists.
