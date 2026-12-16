# Explore mode: night journal

Orchestrator log for the Explore mode work. Newest entry last. Screenshots go in `shots/`.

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
