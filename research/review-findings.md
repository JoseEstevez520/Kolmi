# Explore correctness review (on origin/explore/phase-4) — findings to fix

1. Prompt-injected Monid content reaches unsanitized HTML/URL sinks. elastic-ui Markdown uses markdown-it `html: true` and inserts html_inline/html_block via innerHTML (verified by the orchestrator: packages/elastic-ui/src/components/markdown/markdown.utils.ts + Markdown.vue:74,135). Text statements, Card href, sources[].url (bound to <a :href> in ExploreSources.vue) are not validated.
2. Frontend: signOut() doesn't reset the module-level Explore store (prefs/profileLoaded/sessionCache) → next user on the same tab sees previous user's prefs and cached sessions.
3. `ghost.from` (client and model) stored as parent_id / links.from without ownership check.
4. `add_cost` is read-modify-write → concurrent Monid runs lose spend.
5. Budget snapshotted per run (`budget_left` at prepare) and `maxCost` is the fixed cap, not min(cap, remaining) → parallel runs overshoot the session budget.
6. Client disconnect: provisional view id stays in session.trail (cleanup only in `except Exception`, GeneratorExit not handled) and the planner thread keeps running and spending.
7. Frontend: an aborted old stream's `restoreBefore()` overwrites a newly loaded session / reset state (no run token check).
8. Frontend: concurrent `loadSession` responses can apply out of order (no token/abort).
9. Frontend: a transport error after `done` (during the visual pass) restores the pre-stream snapshot and discards the saved view.
10. Monid runs that time out client-side (12 s worker timeout) or end non-COMPLETED are never charged though Monid may bill them.
11. Frontend: composer `asked` on a selected block → backend streams one statement, but frontend `singleReplace` only covers what_if/rewrite → the streamed source has no root, view blank until done.
12. Backend: `stream_full_source` retry emits the second attempt's tokens after the first's without a reset → unparsable live source.
13. Backend: prefetch `_cache`, `_view_counts`, and `_find_cache` grow without bound; lazy expiry only.
14. Backend: `prefetch.take` waits on an in-flight prefetch with no timeout.
15. A failed/cancelled start leaves an empty session; reopening it shows a skeleton forever (frontend treats session with no view as loaded).
