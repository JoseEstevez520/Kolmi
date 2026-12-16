# Explore mode: night summary

**One page for Jose.** This branch (`explore/hardening`) holds the whole Explore mode. The phase PRs below are the reviewable pieces; this draft is the one merge into `main` once you've reviewed it. Nothing has been merged. The night journal, with screenshots, is on `explore/journal` (`JOURNAL.md`).

## What was built
- **Screen** (`/explore`, in the sidebar): a blank start field and a light setup. One generated view is in focus and replaced in place, streamed statement by statement. Selecting a block, a related item or a text span brings up the six gestures: deeper, beside, compare, what if, rewrite and I know this. A bottom input always answers with UI.
- **Map** (prototype J): elastic-ui's new `SpatialMap`. Regions clear their fog as you visit them, edges are typed, there are at most 4 ghosts, the trail is numbered in honey, and there are three zoom levels plus a `TrailScrubber`. Past sessions sit under Explore in the sidebar.
- **Agents** (OpenAI SDK, own loop): a fast orchestrator plans each view and may call Monid; the web model writes it in OpenUI over the page catalogue; a `visual` pass draws diagrams. What-if and rewrite change one statement only.
- **Monid** (REST, `MONID_API_KEY`): the agent picks tools freely and sees each tool's health, p50 and price. Sources show "via Monid · provider". Real images arrive as `Card`s, and only from sources. Without a key, Explore runs on the model alone.
- **Latency:** the header comes before any model call, tool statuses are live, the body streams per statement, likely clicks are prefetched on hover, and repeats are reused.
- **ML:** embeddings for dedupe (cos ≥ 0.90), MMR plus region coverage for related items and ghosts, and map positions from meaning.
- **Personalisation:** the first setup, at most one ambient ask per view (Elicitive UIs), and implicit behaviour signals.

## Decisions and why
- **Contract first, streaming in the core.** I wrote the shared contract before building, so the UI and backend were built in parallel without drift. The header shows at once, because the research puts it under 2 s and it's the demo's first frame.
- **REST over MCP for Monid.** It fits the repo rule of the SDK with an own loop, and gives one key per instance plus hard cost control.
- **Missing UI pieces built in elastic-ui:** 0.38.0–0.38.5 in elastic-ui#5, based on `feat/quiz` because that's where the 0.37.3 Kolmi vendors lives.
- **Reversals.** I reversed several agent choices I judged to be patches:
  - the late header;
  - a parent edge overwritten on a revisit;
  - library box sizes copied into Kolmi;
  - ghost hover read from bubbling DOM events;
  - full-answer buffering, which killed streaming.
- **A review before any live run.** It found 14 real bugs (HTML from tool output, budget races, disconnects, frontend races), all fixed in #36.

## Verified
- On the final branch: backend 862 tests, frontend 105 tests, frontend and landing builds.
- Monid live with our client: 4 real runs, 0.0053 USD. Costs read exactly as priced. That run caught `image_url`.
- A prompt dry run with DeepSeek V4.1 Flash standing in for `deepseek-flash`: 12 of 12 valid plans and no broken views.

**Not verified:** a full live run with a real LLM. There's no LLM key on the build machine, so the first real run is yours.

## PRs (in order)
#29 research · #31 backend · #32 screen · #33 Monid at work, images, sessions · #34 prompts, strict check, ML · #35 elicitation, prefetch · #36 hardening · elastic-ui#5 (0.38.0–0.38.5)

## To record the demo (before 20 Dec)
1. Apply the migrations in order: `20261216120000_explore.sql`, `20261216130000_explore_embeddings.sql`, `20261216140000_explore_budget.sql`.
2. In `.env`: `MONID_API_KEY`. Optional: `EXPLORE_MODEL`, `EXPLORE_WEB_MODEL`, `EXPLORE_MAX_COST_PER_RUN` (0.05), `EXPLORE_SESSION_BUDGET` (1.0), `EXPLORE_PREFETCH` (on), `EMBEDDING_API_KEY` (for the ML).
3. Deploy this branch to staging, or run it locally. kolmi.es deploys only from `main`.
4. A topic that shows Monid: "the James Webb telescope's newest discoveries" (the live run returned a 10 Dec 2026 article). Visual-first in the setup → hover a related item → deeper → what-if on a figure → map → open a ghost.

## For you to decide
1. Merge as is, or review the phase PRs first. Also: merge elastic-ui#5 into `feat/quiz` and then into `main`?
2. Where Explore's tool spend shows to admins. Today it's a log line plus `cost_usd`; the AI log is tied to pages and passes.
3. The default budgets (0.05 USD per run, 1 USD per session) and prefetch on by default.
4. elastic-ui's `Markdown` defaults to `html: true`. Pages are written from class notes, so I left them alone. Decide whether pages should also turn it off.
5. Rotate the Monid key, since it was pasted in a chat. It's stored only outside the repos on the build machine.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
