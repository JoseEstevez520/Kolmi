# Explore mode: night journal

Orchestrator log for the Explore mode work. Newest entry last. Screenshots go in `shots/`. Times are the commit times (UTC).

## 2026-12-16 00:45 UTC: brief missing, waiting instead of guessing

**State.** Nothing built yet. The orchestrator thread started on the cloud machine
(`c6c25e58288f`), but the brief folder it was pointed to, `/home/agent/explore-brief/`
(`brief_noche.md`, `explore.md`, `explorar.html` with prototype J, the research), is not there.

**What I checked, all empty:**
- `/home/agent/explore-brief/` and a filesystem-wide search for `brief_noche*`, `explore.md`,
  `explorar.html`.
- T3 attachments, every Kolmi thread, and a thread search for "Explorar", "explore-brief" and
  "Monid". The only match is this thread.
- Every branch of this repo (local and `origin`), `docs/` and `ROADMAP.md`. There is no Explore
  mode spec in the repo.
- Linked environments: none. The machine that delegated earlier Kolmi work
  (`55d4b40e…`) is not linked here, and linking it needs a pairing code only Jose can give.
- No Monid API key in the environment, and no `LOCAL.md` in the main checkout.

**Decision.** I am not building Explore mode from guesses. The brief holds the scope, the
phases and the chosen design (J). Inventing those would mean turning my plans into Jose's
decisions, and a night of DeepSeek agents building the wrong thing costs more than waiting.

**Done instead (useful whatever the brief says):**
- Monid researched from its own docs: [research/monid.md](research/monid.md). It's a gateway that
  gives agents paid tools (search, scraping, enrichment, social data) through one key and one
  wallet, over HTTP, MCP or CLI. No Python SDK, and plain HTTP fits Kolmi's own agent loop.
- Delegation path checked: `opencode` / `opencode-go/deepseek-v4.1-flash` is available here.
- A watcher waits for `/home/agent/explore-brief/brief_noche.md` to show up. If it does, the
  work starts from it.

**Needed from Jose to unblock:**
1. Copy the brief folder to `/home/agent/explore-brief/` on this machine, or link the PC
   environment in T3.
2. A Monid API key in Kolmi's `.env` (`MONID_API_KEY`), for a live demo before 2026-12-20.

## 2026-12-16 02:47 UTC: two hours later, still no brief

The watcher ran for its full two hours and expired. `/home/agent/explore-brief/` still doesn't
exist, and nothing new turned up in a fresh search. No code was written and no agents were
launched. The night's work is paused here until Jose provides the brief (copy it to this machine
or link the PC) and a Monid key. The deadline is 2026-12-20, so recording the core will need the
brief by the 18th.

## 2026-12-16 06:46 UTC: brief found, four agents running

**State.** The brief was on GitHub all along, on `explore/brief` (the copy on disk went to another
machine). I read it, the research and the prototypes. Prototype J, walked through in a headless
browser:

![J focus](shots/proto-j-focus.png)
![J gestures](shots/proto-j-gestures.png)
![J map](shots/proto-j-map.png)

**Decisions.**
- **One contract first** ([research/contract.md](research/contract.md)): data, actions, SSE events,
  agents, Monid and the map piece, so backend and UI can be built in parallel without drift.
- **Streaming is part of the core, not later polish.** The demo is the feature. A two-stage agent
  (fast orchestrator with Monid tools, then the web model writing OpenUI) sends a `plan` event
  in under two seconds. The screen swaps in a skeleton with the header right away, then streams
  the body. This follows prototype F's "orchestrator → UI agent".
- **Monid through REST, not MCP**, from Kolmi's backend: one key per instance in `.env`, the
  agent's own loop (repo rule), and a hard `maxCost` per run plus a per-session budget as the cost
  checkpoint (0.05 USD per run, 1 USD per session, both settings). Without a key the tools aren't
  offered and Explore runs on the model alone.
- **The map is a new elastic-ui piece** (`SpatialMap`, 0.38.0), per the repo rule. Branched from
  `feat/quiz` because that's where 0.37.3, the version Kolmi vendors, lives (`main` is at 0.35.3).
- **UX research runs in parallel with the build**, not before it. J already fixes the shape. The
  research tunes the details (gesture count, how a topic opens, discoverability, latency), and
  I apply it at the end-of-phase review.

**Running (DeepSeek V4.1 Flash via OpenCode):**
1. Backend core → `explore/core-backend`
2. Frontend core + `/dev/explore` fixture gallery → `explore/core-ui`
3. elastic-ui `SpatialMap` → `elastic-ui:explore/spatial-map`
4. UX research doc → `explore/research`

**Next.** Review each branch as it lands, open the phase PRs, then integrate the map and do the
first reflection with screenshots.

## 2026-12-16 06:53 UTC: research in, PR #29

The UX research landed: [PR #29](https://github.com/JoseEstevez520/Kolmi/pull/29),
`docs/explore-research.md` (50 sources; the 2026 preprints were read from abstracts only, and
that's flagged in the doc). I spot-checked the source list and the citations are real.

**Adopted, all seven** (now in the contract): keep J's six gestures, shown only on selection; the
start view is breadth-first (an overview plus 4–7 region doors); no hint copy, but every gesture
has a visible fallback; the latency ladder (<100 ms, cached views instant, `plan` < 2 s, then a
skeleton and a stream); a three-level map with at most four ghosts; at most one preference ask per
view; embeddings plus MMR against repetition.

Nothing in it contradicts J or the running build. These are the details the review checks against.

## 2026-12-16 07:14 UTC: core screen landed (`explore/core-ui`, 4a4a97e)

The frontend agent built `/explore`, `src/lib/explore.js` (actions + SSE client, cached views, trail,
back/forward), the light setup, the streamed focus view, the gesture bar with the piece as a chip in
the bottom input, and a `/dev/explore` gallery that simulates the stream from fixtures. The build
passes and so do the tests (75/75). These are from the gallery, with no backend:

![start](shots/core-ui-start.png)
![focus](shots/core-ui-focus.png)
![gesture](shots/core-ui-gesture.png)
![map fallback](shots/core-ui-map.png)

**Review against J and the research. Fix at integration:**
1. `explore.js` tries two URL shapes per action. That's a patch: once the backend lands, use the
   registry's real paths only.
2. The first-time setup is detected with a browser flag. Add a read-only `explore_profile` action
   that returns saved prefs, so the setup follows the person and not the browser.
3. The bottom input overlaps the view's last block. The view needs bottom room for it.
4. The map is still the fallback (a jump list grouped by region) until `SpatialMap` 0.38.0 lands.
   The fallback is honest and readable. Ghosts are dashed and the trail sits above the input. I'm keeping it as
   the no-JS-canvas path for small screens.

**Next.** Backend and map agents are still running. When the backend lands: integrate, run it
end to end with fakes, open the Phase 1 PRs.

## 2026-12-16 07:21 UTC: SpatialMap 0.38.0 released, elastic-ui PR #5

`SpatialMap` and `TrailScrubber` are built, packed as 0.38.0 and in review as
[elastic-ui#5](https://github.com/JoseEstevez520/elastic-ui/pull/5) (base `feat/quiz`). Typecheck,
library build and site build all pass. The API matches the contract, with one change: `icon` is
a Lucide component, per the library's icon rule, so Kolmi maps its icon names to components.
`TrailScrubber` exists because `Timeline` is a vertical list, not a scrubber.

**Next.** An agent vendors 0.38.0 into `explore/core-ui`, wires the map (open, ghost and compare →
steps; restored viewport; the jump list stays as the narrow-screen path), and fixes the bottom
overlap. The backend agent is still running.

## 2026-12-16 07:34 UTC: the map is in the screen; first look against J

`explore/core-ui` at `a04a6a5`. elastic-ui 0.38.0 is vendored in `frontend/` and `landing/`. The
map is wired: open a view, open a ghost, compare, the viewport restored between openings,
`TrailScrubber` above the input, ghosts capped at 4, the bottom overlap fixed. Builds and the 75
tests pass.

![far](shots/map-far-0380.png)
![mid](shots/map-mid-0380.png)
![near](shots/map-near-0380.png)

**Reflection.** It works, but next to J it reads as a tangle:
- each trail step is drawn twice (its edge and the trail), and the two curve apart;
- edges are as dark as the trail, so nothing leads the eye;
- a black focus ring shows round the whole map after a click;
- ghosts at near zoom are empty dashed boxes, so they look broken instead of half-made.

**Decision.** Fix it in the library (0.38.1, running now), not by overriding styles in Kolmi: draw
one trail per step and keep other edges quiet; show the focus ring only on keyboard focus; give
ghost cards a faint title; bend long edges less. In Kolmi, the trail takes J's warm honey through
the `--spatial-map-trail` token. J is Jose's pick, and the trail is the one thing on the map that
means "where you've been", which fits the rule that colour only carries meaning.

## 2026-12-16 07:37 UTC: backend core landed; latency restructure underway

`explore/core-backend` at `6a6f0a5`: migration, settings, Monid client, orchestrator + UI agent,
replace-one-statement, actions, `/explore/stream`, 778 backend tests passing.

**Monid checked against its OpenAPI spec** (`monid.ai/openapi.json`), since there's no key here to
call it live. Discover uses `POST /v1/discover/endpoints` with `q`, reads `items[]` and each card's
`displayDescription`. Run sends `maxCost` as plain USD. Cost comes from
`billing.reportedCost {value, unit}` on a sync run and from `cost {value}` on a polled run. 202 →
poll `GET /v1/runs/{runId}`, `COMPLETED` plus `providerResponse.httpStatus`. All of these match.
Still to do: ask for `output=slice` to cap big tool outputs at the source.

**Reflection: the backend agent's choice I'm reversing.** It sent `plan` only after the orchestrator,
with Monid, answered, and buffered the tool statuses. That's 10–30 s of a blank screen, against
the research's under-2-s header. It's also the first thing a demo viewer would see. **Contract v2**
([research/contract.md](research/contract.md)):
- a provisional `plan` right away (the title is already known from what was clicked);
- live `status` and `source` events from a worker thread;
- a final `plan` that updates the header in place;
- a new `visual` event that draws `Diagram` briefs after `done`;
- at most 3 Monid calls per view, a 12 s timeout per call, and discovery cached for 10 min;
- an `explore_profile` action, so the setup follows the person and not the browser.

Running: backend latency + visuals, frontend integration with v2 (a contract test replays a
real backend SSE transcript), and SpatialMap polish 0.38.1.

## 2026-12-16 07:50 UTC: contract v2 on both sides; backend PR #31

**Backend** (`explore/core-backend` `25296c7`, [PR #31](https://github.com/JoseEstevez520/Kolmi/pull/31)):
- a provisional `plan` before any model call;
- the orchestrator in a worker thread, with live statuses and sources;
- the final `plan` in place;
- a `visual` pass after `done`;
- `explore_profile`, and the Monid caps (3 calls, 12 s each, discovery cached).

I re-ran the suite: 786 passed. The migration enables RLS with no policies, since only the
service key touches the tables. That matches how the rest of the schema works.

**Frontend** (`explore/core-ui` `d5e198e`): real paths only, v2 events, setup from the server, the
honey trail, slow/error/cancel handling (Esc aborts), 79 tests passing. From the `/dev/explore`
simulator:

| right away | streaming | done | after `visual` |
|---|---|---|---|
| ![](shots/v2-provisional.png) | ![](shots/v2-mid.png) | ![](shots/v2-done.png) | ![](shots/v2-visual.png) |

The latency ladder now matches the research. Header and skeleton are there at once, a real tool
status runs in place, the body streams in, and the drawn diagram swaps in without a jump.

**One backend deviation, accepted.** For `asked` with nothing selected, the orchestrator decides
whether to add to the current view or open a new one. So the final `plan` may carry the
current view's id instead of the provisional one. That's the one case where the id can't be
known up front. The frontend now handles it (running), and its contract test replays the real
backend transcript instead of a hand-written one.

## 2026-12-16 07:58 UTC: Phase 1 closed: reflection

**PRs:** [#29](https://github.com/JoseEstevez520/Kolmi/pull/29) research ·
[#31](https://github.com/JoseEstevez520/Kolmi/pull/31) backend ·
[#32](https://github.com/JoseEstevez520/Kolmi/pull/32) screen ·
[elastic-ui#5](https://github.com/JoseEstevez520/elastic-ui/pull/5) SpatialMap 0.38.1. None merged.
elastic-ui 0.38.1 is vendored in #32 (`35dfde1`). The frontend runs 80 tests, all passing, and
frontend and landing both build.

I walked it myself in the `/dev/explore` simulator: start, then deeper Neuron, deeper Synapse,
beside Dopamine, then the map.

![focus](shots/p1-focus.png)
![map](shots/p1-map.png)

**Compared with J, the brief and the research:**
- ✅ Focus replaced in place, gesture bar on selection, the piece as a chip in the bottom input,
  typed related items ("causes", "leads to"), sources under the header.
- ✅ The map reads like J now: one honey trail, numbered, fog clearing region by region, faint
  ghosts, quiet edges, and the scrubber over the trail.
- ✅ The latency ladder: header and skeleton at once, live tool statuses, streamed body, the
  diagram drawn afterwards.
- ⚠️ **You can't get back to an old session.** The client can list sessions, but no screen does.
  The concept says a session is kept "to come back to another day", so this is a gap, not polish.
- ⚠️ **Monid is invisible in the result.** Sources show as plain chips, so nothing says they came
  through Monid. For "Best Use of Monid" the demo has to *show* the tool layer at work.
- ⚠️ **The views are all text and diagrams.** Nothing real and visual comes in: no images,
  no live data. Monid has image search, maps, finance and news. A view that pulls a real image or
  a real number is the strongest Monid moment for a 1-minute video.
- ⚠️ **Not run live.** There are no keys on this machine. The first real run will happen at Jose's
  deploy. Before it, the risk to cut is the model writing broken OpenUI for these views.
- J's big "86 bn" stat line has no catalogue piece. It's nice but not needed; I'm leaving it.

**Phase 2 (demo-ready with Monid), decided:**
1. Sessions: past sessions nested under Explore in the sidebar, with a delete in place.
2. Monid made visible, minimally: each source chip names its provider (tooltip); the status line
   names what's being searched; tool spend goes to the admin AI log, not the student's screen.
3. Real media: the orchestrator may fetch an image or data through Monid, and the UI agent uses
   it (a `Card` image or the hero), after checking how the catalogue and CSP treat remote images.
4. Monid output capped at the source (`output=slice`), and a robustness pass on the OpenUI the
   model writes: repair or drop a bad statement instead of failing the view.
5. A recording runbook for Jose in this journal: env vars, the migration, a topic that shows Monid.

An integration branch, `explore/integration`, merges backend + screen, so the Phase 2 PRs only
show their own diff.

## Recording runbook (for Jose; updated as phases land)

kolmi.es deploys only from `main`, and nothing here is merged. So record from a local run, or
from a staging deploy of `explore/hardening` (it contains every phase; draft PR #37).

1. **Migrations**, in order: `supabase/migrations/20261216120000_explore.sql`, then `20261216130000_explore_embeddings.sql` (pgvector), then `20261216140000_explore_budget.sql`, to the instance's Supabase
   (SQL editor, or `psql "$SUPABASE_DB_URL" -f <file>`). Safe to run twice.
2. **backend/.env** (no values in git): `MONID_API_KEY=` (from app.monid.ai). Optional:
   `EXPLORE_MODEL=` (orchestrator; empty → chat model → main), `EXPLORE_WEB_MODEL=` (empty →
   `WEB_MODEL` → main), `EXPLORE_MAX_COST_PER_RUN=0.05`, `EXPLORE_SESSION_BUDGET=1.0`. Check the
   Monid wallet has credit (`monid balance` or app.monid.ai).
3. **Run**: `cd backend && uvicorn app.main:app --reload`; `cd frontend && npm install && npm run dev`.
   Sign in as a student, then open Explore in the sidebar.
4. **A topic that shows Monid**: something recent and visual, so the tools clearly add what the
   model can't know, e.g. *"the James Webb telescope's newest discoveries"* or *"how CRISPR is used
   in 2026"*. Pick visual-first in the setup so the orchestrator fetches an image.
5. **A 1-minute arc**: type the topic → the header appears at once and the status says
   "Searching recent papers · Monid" → the view streams in, with source chips (hover one: "via
   Monid · exa") → select a piece → *deeper* → *what if…* on a figure (only that piece changes) →
   zoom out to the map (honey trail, fog clearing, ghosts) → open a ghost.
6. If a view comes out weak, *rewrite* it in place or press `Esc` and pick another door. Both are
   part of the product, not workarounds.

## 2026-12-16 08:22 UTC: Phase 2 closed: reflection

[PR #33](https://github.com/JoseEstevez520/Kolmi/pull/33) (base `explore/integration`), plus
elastic-ui 0.38.2 in [elastic-ui#5](https://github.com/JoseEstevez520/elastic-ui/pull/5)
(`NavTreeItem` actions slot). Verified on the merged branch: backend 795 passed, frontend 85 tests
all passing, build OK.

![view with a real image](shots/p2-view.png)
![source tooltip: via Monid](shots/p2-tooltip.png)

**What changed:** sources say where they came from ("via Monid · wikimedia"); statuses name Monid;
a real image can come in through Monid as a `Card`, guarded on both sides to `sources[].image`;
Monid output is capped at the source; a broken OpenUI statement is dropped instead of failing the
view; past sessions sit under Explore in the sidebar, with a delete in place.

**Housekeeping:** the frontend agent built the `NavTreeItem` slot in a local elastic-ui branch and
never pushed it. I fast-forwarded it onto `explore/spatial-map`, the same 0.38.x line, so it's
reviewed in PR #5.

**Decisions I accepted:**
- **Tool cost goes to a log line plus `cost_usd`, not the admin AI log.** That log is grouped by
  pass and page, and forcing tool runs into it would be a patch. Jose decides whether Explore
  spend gets its own admin view.
- **No hero image piece.** `Card` is the only catalogue part that takes an image, and it's enough
  for the demo.

**Reflection: the real risk now is the model, not the code.** Everything is tested with fakes.
The first real run would be Jose's, on camera. DeepSeek V4.1 Flash (the build agents' model) is
the same family as the instance's `deepseek-flash`. So a build agent can *play the model*: dump the
exact prompts the backend builds, answer them, and run the answers through the real parser and
normalizer. It's not live, but it's the closest thing on this machine.

**Phase 3, decided:**
1. **Prompt dry run** (first): three topics × start/deeper/what-if/asked; measure parse failures,
   dropped statements, plan JSON validity and variety; fix the prompts.
2. **ML** (research decision 7): embeddings on title+summary to reuse near-duplicate views instead
   of regenerating them (cos ≥ .90), MMR + region coverage to rank related items and ghosts, and
   map positions from meaning (a 2-D projection inside each region, which `SpatialMap` honours as
   x/y). Without an embeddings key, today's behaviour stays.
3. **Elicitation** (research decision 6): at most one ambient ask per view, on a piece, retired
   after two are ignored.

## 2026-12-16 08:34 UTC: prompt dry run (the model plays itself)

`explore/prompt-eval` `88cfc1d`. A DeepSeek V4.1 Flash agent answered the exact prompts the backend
builds, standing in for the instance's `deepseek-flash`. It covered 3 topics (neuroscience, JWST,
CRISPR 2026) × start → deeper → what-if → asked, and the answers ran through the real normalizer,
parser, recovery and statement patching. Fixtures and the test are committed (`tests/fixtures/explore_eval/`,
`test_explore_eval.py`); write-up in `docs/explore-eval.md`. Backend: 800 passed.

- Plan JSON 12/12 valid; regions 5–6 on start; relations and icons all from the allowed sets; ≤4 ghosts.
- OpenUI: 0 statements dropped, 0 unknown components, 0 broken roots. `what_if` changed exactly
  one statement every time.
- Views differ across topics (heroes, blocks, lengths), with no template feel.

**Prompt fixes it made:** allowed values listed, 2–5 related items, ≤4 ghosts; the start view is
breadth-first, with the regions as `Cards` doors carrying relation scent (research decision 2, now
actually in the prompt); a hero rule (open with `Figure`/`Chart`, a `Chart` only with real numbers);
images only through `Cards([Card(…, image)])`; the statement-only rule tightened; two worked examples
of different shapes.

**What I'm adding because of it:** its main worry is right. The saved view is checked for parse,
catalogue membership and reachability, but not against the catalogue's strict schema. The repo already
has that check (`openui.problems`, used for pages), so it'll be reused per statement: drop or repair
what fails instead of saving it. That goes in when the ML branch lands and both are merged.

## 2026-12-16 08:35 UTC: ML landed; two of its choices reversed

`explore/ml` (`72ccd67`, `db463fa`): view embeddings (title + summary, reusing the app's embedder),
dedupe at cos ≥ 0.90 (a repeat reopens the existing view instead of generating one), MMR (λ 0.7)
with unseen-region coverage for related items and ghosts, positions from meaning, and stats per
session. With no embeddings key, nothing changes. Backend 802, frontend 85, all passing.

**Reversed, both patches:**
1. A revisit **overwrote** the reused view's parent edge, so the map lost where the view first came
   from. Now: a `links` list on the session holds extra edges, and the view's own edge is untouched.
2. `ExploreMap.vue` copied the library's internal region size (`rx=378`, `ry=207`) to place
   nodes. That geometry belongs to `SpatialMap`. Now: `SpatialMap` takes an `offset` relative to
   the region, in [-1, 1] (elastic-ui 0.38.3), and Kolmi stops knowing box sizes.

Running: merge prompt-eval + ml into `explore/phase-3`, plus the strict catalogue check, the
links and the 0.38.3 offsets.

## 2026-12-16 08:55 UTC: Phase 3 closed: reflection

[PR #34](https://github.com/JoseEstevez520/Kolmi/pull/34) (base `explore/demo`) and elastic-ui
0.38.3 (`offset` on `SpatialNode`) in PR #5. Verified on the branch: backend 812, frontend 88,
builds OK. ML merged cleanly with the prompt fixes. The strict catalogue check (`openui.problems`,
the pages' own) now guards every saved view and statement.

![map with offsets and sidebar sessions](shots/p3-map.png)

**Reflection.** The core is solid and checked as far as this machine allows. What's left from
the brief:
- **Preferences that emerge while exploring** (Elicitive UI, research decision 6). Decided in the
  brief, not built yet. Without it, personalisation is just the first setup.
- **Prefetching the likely click** (latency research). On camera, the gap between a click and the
  header is fine, but the gap until the body arrives is the orchestrator plus Monid. Doing those two
  on hover intent hides most of it.
- Touch and phone gestures come after. The brief says desktop first.

**Phase 4, decided** (two branches, merged after, as in Phase 3):
1. **Elicitation.** The orchestrator may attach at most one `ask` to a view, on one piece: a
   proposition with two options (e.g. "Less text here?" yes/no, or a half-made alternative). Answering
   updates prefs and regenerates only that piece. Ignored twice in a session, it stops asking.
   The Preferences button shows the profile as 3–4 plain controls. What you do (skips, "I know this",
   compares) already feeds the plan through the trail and `known`.
2. **Prefetch.** After 500 ms of hover or keyboard focus on a related item or ghost, the server
   runs the orchestrator (plan + Monid) for it and keeps the plan for 2 min. A click then skips
   straight to writing the view. At most 2 in flight per session; spend counts against the
   session budget; setting `EXPLORE_PREFETCH` (on by default). This is the cost checkpoint for it.

Runbook update: record from `explore/phase-3` (newest), and apply both migrations in order.

## 2026-12-16 09:14 UTC: Phase 4 pieces landed; merging

- **Elicitation** (`explore/elicit` `0296b16`, backend 823, frontend 91): at most one `ask` per
  view, on a piece, in two plain options; a code guard stops it after two are ignored; answering
  merges prefs and rewrites only that piece. Behaviour signals (dwell, back-skips, known, compares)
  are summarised for the orchestrator. The profile is four library radio groups. No elastic-ui change.

  ![ask](shots/p4-ask.png)
  ![profile](shots/p4-profile.png)

- **Prefetch** (`explore/prefetch` `ea8f09f`, backend 821, frontend 93): 500 ms of hover or focus →
  `explore_prefetch` runs the plan + Monid in the background, cached 2 min; a click replays it and
  goes straight to writing. Limits: 2 in flight per session, 6 per view; spend counts against the
  session budget; `EXPLORE_PREFETCH`.

**Fixes going into the merge:**
1. Prefetch warmed only `beside` for a related item, but the click is often `deeper` on the same
   title. The key becomes gesture-agnostic for those two.
2. Ghost hover was read from bubbling events on the map's wrapper, which is a patch. `SpatialMap`
   gets a proper `hover(id|null)` event (elastic-ui 0.38.4).

## 2026-12-16 09:43 UTC: Phase 4 PR #35; a correctness review before the first live run

[PR #35](https://github.com/JoseEstevez520/Kolmi/pull/35) (base `explore/phase-3`). Verified: backend
834, frontend 96, frontend and landing builds OK. The merge had no conflicts. Both migrations hold
every new column exactly once. The ask guard also applies to prefetched plans. elastic-ui#5 is now
at 0.38.4 (`offset`, `hover`).

**Why a review now.** All the planned work is built. What the fake-based tests can't see is
concurrency, cancellation, spend under races and hostile tool output: exactly what a first live
deploy would hit. A reviewer agent (DeepSeek, max effort, read-only) traced the whole diff against
`main`. It reported **15 findings, 14 confirmed** ([research/review-findings.md](research/review-findings.md)).
The ones that matter most:
1. **Raw HTML from tool output could reach the screen.** elastic-ui's Markdown runs with `html: true`
   and inserts HTML with `innerHTML` (I checked it myself). Page notes are written by the class,
   but Explore pulls text from the web through Monid, so that's a real injection path.
2. **The budget could be overshot.** Spend was a read-modify-write, and the budget was snapshotted
   per run, so parallel runs (a prefetch plus a click) could each spend what was left.
3. **A dropped connection left a phantom trail entry**, and the planner kept spending.
4. Frontend races: a stale aborted stream or session load overwrote the current one; an error
   after `done` threw away a saved view; Explore state survived sign-out on a shared tab.

**Decision.** Fix all 14 now, before anything else. A `explore/hardening` branch with two agents:
- backend: sanitise HTML and URLs at save; anchor ghosts and validate ids; atomic reserve and adjust
  of spend through a SQL function (a new migration); cancel on disconnect; bounded caches;
  clean up an empty session;
- frontend: link guards; a reset on sign-out; run and load tokens; `done` is final; `asked` on a
  block streams one statement; a new `reset` event.

## 2026-12-16 09:50 UTC: Monid live, for the first time

Jose sent a Monid key (10 € of credit). It's stored outside every repo (`chmod 600`) and never committed.
I ran Kolmi's own `MonidClient` against the real API: discovery, inspection and four real runs,
each with `maxCost` 0.02 USD. **Total spent: 0.0053 USD** (balance 11 → 10.9947 USD).

| endpoint | time | cost | what came back |
|---|---|---|---|
| exa `/search` (lite, 5) | 2.2 s | $0.004 | real, recent results: Space.com on JWST, 10 Dec 2026 |
| parallel `/image-search` (fast) | 2.9 s | $0.001 | JWST deep-field images, `image_url` + size |
| litescrape `/google/scholar` | **10.4 s** | $0.00015 | papers from days ago, with snippets |
| litescrape `/wikipedia/article` | 4.9 s | $0.00015 | the full article (~20 KB) |

The client is confirmed live: auth, discover → `items[]`, inspect → input schema, run with
`maxCost`, and billed cost read exactly as priced.

**A real bug the fakes couldn't show.** The image search answers with `image_url` (snake_case), and
our extractor only looks for `image`, `imageUrl`, `thumbnail`… So every real image would have been
lost. Also learned:
- discovery ranking is noisy (Zillow came first for "scientific papers"), so the agent should see
  each tool's health, p50 runtime and price;
- Scholar is slow, close to our 12 s cap;
- Wikipedia returns 20 KB, so the output cap is right.

Details: [research/monid-live-run.md](research/monid-live-run.md). These fixes go in right after the
hardening branch lands, since both touch the same code, with the real outputs kept as test fixtures.

## 2026-12-16 10:07 UTC: hardening landed; one regression caught and sent back

`explore/hardening`:
- **backend** (`8b8fcca`, 851 passed, 17 new tests in `test_explore_hardening.py`): HTML and URL
  sanitising at save; id ownership; atomic spend through SQL `explore_reserve_cost` /
  `explore_adjust_cost` (new migration `20261216140000_explore_budget.sql`); each run reserves
  `min(cap, remaining)` and sends it as `maxCost`; cleanup and planner cancel on disconnect; billing
  on failures and timeouts; bounded caches; failed starts leave no empty session.
- **frontend** (`b037cdd`, then `7296dff`, 105 passing): link guards, a reset on sign-out with the
  cache keyed by user, run and load tokens, `done` is final, `asked` on a block streams one
  statement, empty sessions go back to the start field, the `reset` event.
- **elastic-ui 0.38.5**: `Markdown` gets an `html` prop (default `true`). Explore passes `false`, so raw
  HTML shows as text there even if the backend sanitiser ever misses something. Pages are unchanged
  (a regression test covers both).

**Regression caught.** To keep unsafe text off the wire, the backend agent buffered the model's
whole answer and sent it at the end. That's safe, but the body no longer streams, which undoes the
latency ladder, the core of the demo. **Decision:** stream **per statement**. Each statement is sent
as soon as it's complete, sanitised and checked on its own; a retry sends `reset`, which the
frontend already handles. That's running now, together with the Monid live fixes (`image_url`;
tool health, p50 and price shown to the agent; real outputs kept as fixtures).

## 2026-12-16 10:31 UTC: final check on `explore/hardening`

Walked the full flow on the final branch in the `/dev/explore` simulator: start → view (sources,
a real image card, the ask, related items) → select Neuron → deeper → map. Nothing regressed
from hardening.

![final focus](shots/final-focus.png)
![final map](shots/final-map.png)

**State at close.** Every planned phase is built and in a PR: #29, #31–#36, and elastic-ui#5
(0.38.0–0.38.5). The summary is draft PR #37 / [SUMMARY.md](SUMMARY.md). The one thing not done is a
full live run with a real LLM, because there's no LLM key on this machine. The first real run is
Jose's, with the runbook above.

## 2026-12-16 12:19 UTC: a real use case, traced live

At Jose's request: a DAW student explores "passkeys". I played the orchestrator and made real
Monid calls with the instance key: discover, then exa `/search`, parallel `/image-search`,
litescrape `/wikipedia/article` and litescrape `/google/scholar`.
**0.00515 USD** for 3 steps (balance 10.98955 USD).

Real material came back: FIDO's *Passkey Index 2026* (15 Oct), GOV.UK and Amazon passkey news,
web.dev and W3C sign-in diagrams, and the WebAuthn article. **Scholar failed with a provider 503.**
Monid didn't charge for it, our client turned it into "Continue with what you have", and the view
would build from what was already found. That's the failure path working live.

Page: [research/use-case-passkeys.html](research/use-case-passkeys.html). Raw trace:
[research/use-case-passkeys-trace.json](research/use-case-passkeys-trace.json).

Also running: icons instead of words for the ask options, the profile and the relation labels
(Jose: "for Less / More it's better to use icons").

## 2026-12-16 12:26 UTC: icons over text

`explore/hardening` `a215d8b`: the ask's options, the profile and setup, and the relation labels
are icons with tooltips (`Minus`/`Plus`, `Type`/`Image`, `Layers`…, `Turtle`/`Rabbit`;
relations `Puzzle`, `Zap`, `ArrowLeftRight`…). Frontend 109 passing, build OK. In PR #36.

![view](shots/icons-view.png)
![profile](shots/icons-profile.png)

## 2026-12-16 12:59 UTC: video of the flow

A 65 s recording of the `/dev/explore` simulator on `explore/hardening`: start → streamed view →
source tooltip ("via Monid · wikimedia") → the ask's icons → select Neuron → deeper → the map.
[video/explore-simulator-flow.mp4](video/explore-simulator-flow.mp4). The content is simulated; the
live run with keys is still Jose's.

## 2026-12-16 13:26 UTC: inspiration and improvement options (no code)

Jose asked for improvements, UX readings and inspiration from people building similar things.
A research agent covered 20 projects and 14 readings ([research/inspiration.md](research/inspiration.md),
also on `explore/inspiration`). I re-checked the doubtful ones: Orca (Jiang & Xia), Chopin
(GitHub Next) and Wiki Explorer are real. ImaginationVellum (MSR) can't be verified because ACM
returns 403.

Ten options, lettered for Jose to pick ([research/improvement-options.html](research/improvement-options.html)).
**Recommended for the video: A + C + B.** A fills the wait with real Monid material; C turns
"beside" into a fan of real candidates; B is a live "what if" handle. Nothing gets built until
Jose chooses.

## 2026-12-16 14:38 UTC: clickable prototypes of the ten options

Jose asked to see all ten before choosing. Two agents built one standalone HTML prototype per
option ([prototypes/improvements/](prototypes/improvements/)). Each has J's look, real data from
the live passkeys Monid trace, a ▶ demo button, no console errors, and was checked at 1440×900.
Simulated numbers carry a `sim` chip: the adoption curve in B/D and some snippets in C. Their
*source labels are real but the numbers aren't*. In the product, the numbers would come from
what Monid actually fetched.

Video of all ten demos in a row (2:28): [video/explore-options-A-J.mp4](video/explore-options-A-J.mp4).

## 2026-12-16 14:58 UTC: six simulated users

At Jose's suggestion, six DeepSeek agents each role-played one user, independently, from a neutral
description ([research/personas/](research/personas/)):
- Lucía, first-year DAW, visual;
- Marcos, changing careers, uses Notion;
- Iker, dyslexic;
- Sara, a master's student who uses Zotero;
- Ana, the teacher who pays for Monid;
- Nerea, curious, uses Obsidian.

They're synthetic, so this is a thinking aid, not user research.

- **6/6 want to keep a single block** (a diagram, a sentence, a number, some code), not whole
  sessions. It's the top missing thing for every one of them.
- **6/6 want the source on each block**, with a link and a date. Today the labels sit at the top
  and nobody can tell which source backs which block.
- Most wanted ideas: A 6/6, F 5, D 5, E 4–6; C splits them; B, H, G, I and J get almost nothing.
- **Canvas = homework**, for all six. Three accept it only if it fills itself from what they save.
- Where saved blocks should go: inside Kolmi (Lucía, Iker), Notion, Zotero, Obsidian, or **the class
  notes** (Ana, and sometimes Nerea). That last one is a conflict with "Explore never writes into the
  notes".
- The related column: three would fold it away. That matches Jose's "centred, on demand".

## 2026-12-16 15:03 UTC: Jose decides on sources

**Decision (Jose):** no source on every block and no "via Monid" repeated everywhere. At most one
discreet source indicator in a corner of the view. Two corner variants were shown: a count icon that
opens the list, or that plus a minimal name on the one real external image. Jose to pick.
Also from Jose: centre the view, with related items on demand instead of the fixed right column.
**Picked: 1.** One icon with the source count in the top-right corner of the view; clicking it opens the list with links. Nothing per block.

## 2026-12-16 15:34 UTC: Jose's sketch of the interaction

Jose sketched how he imagines it. Decided so far:
- one centred card (image + intro) with **branch cards below** it;
- clicking a branch opens its view;
- concepts in the text are clickable and open a **Curio-style card**; its "see more" opens that
  concept's **own page** (a new view and map node, i.e. "deeper" on a span);
- the secondary gestures (compare, what if, rewrite, I know this) move behind **right-click**,
  replacing the always-visible gesture bar;
- sources sit behind one corner icon (option 1).

Not built yet; waiting for "hagámoslo".

## 2026-12-16 17:25 UTC: Jose's sketch, built and walked through

Built on `explore/sketch` (PR #40, stacked on `explore/hardening`, not merged). Backend 869 tests, frontend 114 tests, build OK.
- Centred view; related items are **branch cards** under the body, each with a one-line hook.
- The model marks 3–6 **concepts** as `concept:` links; a click opens **Curio**; "See more" opens the concept's own page.
- **Right-click** on a block or a card: deeper, beside, compare with…, what if…, rewrite, I know this.
- **Sources**: one book icon with the count in the header corner.

Walked the whole flow in the `/dev/explore` simulator and recorded it:
[video/explore-sketch.webm](video/explore-sketch.webm).

| View | Curio | Concept page | Right-click |
|---|---|---|---|
| ![](shots/sk2-view.png) | ![](shots/sk2-curio.png) | ![](shots/sk2-concept-page.png) | ![](shots/sk2-menu.png) |
| **Sources** | **Branch cards** | **Branch page** | **Map** |
| ![](shots/sk2-sources.png) | ![](shots/sk2-branches.png) | ![](shots/sk2-branch-page.png) | ![](shots/sk2-map.png) |

Bug found while recording, fixed (`6a949d4`): closing the sources popover or Curio with Escape also
reached the view's global Escape, which opened the map underneath and left the popover floating in
the corner. Now any open floating layer owns Escape.

Open UX nits, not fixed: Curio shows two actions ("Explore" expands in place, the arrow "See more"
opens the page), which is one too many; T3's own preview is blocked by AppArmor on this host, so the
recording used `agent-browser`. The live run with a real LLM key is still Jose's.
