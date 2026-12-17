# Roadmap

What we're building and what's next. Open to whatever the class needs.

## Before deploying

Apply these migrations before deploying this integration, in this order (in the Supabase SQL
editor or with `python -m app.migrate`):

1. `supabase/migrations/20261215120000_setup_token_admin.sql`
2. `supabase/migrations/20261215130000_first_run.sql`
3. `supabase/migrations/20261216120000_explore.sql`
4. `supabase/migrations/20261216130000_explore_embeddings.sql`
5. `supabase/migrations/20261216140000_explore_budget.sql`
6. `supabase/migrations/20261216150000_route_videos.sql`
7. `supabase/migrations/20261217120000_explore_clicks.sql`

## Done

- [x] **Frontend** — Vue 3 + Vite + elastic-ui: login, register (class code + name), leave a
  note, my notes.
- [x] **Auth and users** — Supabase (Google + email), profile with the class code.
  Spec: [docs/authentication.md](docs/authentication.md).
- [x] **Notes** — leave a note and list "my notes".
- [x] **Content tree and admin panel** — one tree of nodes (a section groups, a page holds
  content), with a home screen and an admin panel (create, rename, edit icon and colour, move,
  reorder, delete). The panel is three pages behind a selector: `/admin/content` (the tree),
  `/admin/people` and `/admin/class`; `/admin` goes to the content.
- [x] **Daily pass** — a cron wakes the agent team (gatekeeper → notes → web) once a day, with
  a log (`ai_log`, `ai_passes`) and page versions.
- [x] **AI log in the admin panel** — the recent passes, what the AI did with each note or
  page, and the notes students left (`/admin/log`).
- [x] **Docker** — one image for the API and the pass; the pass runs from a host cron with
  `docker compose run --rm pass`. See [backend/README.md](backend/README.md).
- [x] **Page format (code)** — pages are OpenUI Lang (catalog plus a sandboxed artifact),
  rendered over elastic-ui with `@openuidev/vue-lang`; Markdown is derived for the RAG.
  An optional web model writes it first (any OpenAI-compatible endpoint, such as the OpenUI
  Gateway); when it fails or isn't set, DeepSeek writes the same OpenUI Lang, and Markdown is
  the last resort. The renderer loads on demand. See
  [docs/page-format.md](docs/page-format.md).
- [x] **Notes editor** — a note gets a page of its own (`/notes/new`): a title and a Tiptap
  editor that saves Markdown. Blocks come from a `/` menu or the `+` beside an empty line
  (headings, lists, checklist, quote, code, table). The draft stays in the browser, a pending
  note can be edited until the daily pass, and zen mode hides the sidebar and header.
- [x] **Spanish UI** — every screen in English and Spanish, picked by the browser's language,
  with a switch in the app. All strings go through Vue I18n.
- [x] **Settings** — language (from a list) and animations (on or off, on by default, whatever
  the system says), kept in each browser. A language switch no longer remounts the app.
- [x] **Faster pages** — the API checks the session against the project's signing keys
  instead of asking Supabase on every request, the tree is kept in the browser, and pages
  are read ahead when a link is pointed at.
- [x] **Pages in the class's language** — an admin picks the class language in the admin
  panel and the daily pass writes the shared notes and pages in it, whatever language each
  note came in. It's one row in a `settings` table; until that exists, `CLASS_LANGUAGE`
  decides (`en` by default). Apply
  [supabase/migrations/20261002120000_settings.sql](supabase/migrations/20261002120000_settings.sql)
  in the Supabase SQL editor to turn the control on.
- [x] **Navigation like the class site** — breadcrumbs whose chevrons open the siblings, the
  top-level sections in the sidebar, a table of contents, previous and next, and links between
  pages that the agents can write.
- [x] **The gatekeeper looks before it decides** — it gets the tree as an index (with each
  node's description) and reads the pages it needs with a tool. A note can carry a hint of where
  it goes, from a quiet picker in the editor; it's a hint, not an order.
- [x] **Notes first, then the page** — the notes agent writes the Markdown with a writing guide
  (apuntes-claros); the web agent makes the page from it with a page guide (apuntes-web); the main model
  draws the visuals.
- [x] **A richer page catalogue** — elastic-ui's own parts: charts, composed diagrams, tables,
  glossaries, diffs, code walkthroughs, terminal and agent replays, cards, logos, and pieces built
  from library parts in a sandboxed frame.
- [x] **Notes save themselves** — as you write, with no draft and no send button.
- [x] **The pass's schedule in the admin** — on or off, the times and the days (Madrid time),
  kept in `settings`; the host cron runs every hour with `--if-due` and the pass runs only when it
  is due. "Run now" starts it in the background, and the next run is shown.
- [x] **Attaching files stays out of the way** — a paperclip in the editor's top bar opens a small
  panel; a file dropped anywhere on the editor, or pasted, attaches too, and a note can be only
  files. Built on elastic-ui's compact `FileUpload` and `FileDropZone`.
- [x] **Where a new page goes** — the gatekeeper says where a new page sits among its siblings
  (first, after one, or last) and why; the reason shows in the AI log.
- [x] **Downloadable files** — a page can carry files to download: zips, PDFs, code. Students
  can leave them with a note too: the gatekeeper looks at each one and either attaches it to the
  page it belongs to or discards it, with its reason in the log. Up to 20 MB a file and 5 a
  note; no executables.
- [x] **Status part** — a small tinted icon in a ring, the label staying grey, for a note's, a
  pass's or an action's state, in place of the coloured badges; discarded is grey, not the danger
  colour. Built in elastic-ui (`Status`), used in Notes and the AI log.
- [x] **The class timetable** — everyone sees the week's shape, colours and all; an admin edits it
  right on the grid (elastic-ui's `Timetable`, made editable): drag an empty cell to lay a class
  down, drag a block to move it or its edge to resize it, snapped to a whole session; click to set
  its title, detail or linked page. Days are picked with `WeekPillbox`, the same part the daily
  pass's own schedule uses.
- [x] **First real pass** — tried in October 2026 with real notes, a course's files and photos of
  handwritten notes, and then cleaned up. The gatekeeper did what the plan expects in every case
  (filler, repeat, wrong hint, a note merged into a page, new pages, files attached or discarded).
  The plan and the results are in [docs/testing.md](docs/testing.md).
- [x] **A calmer interface** — one rule, written in [frontend/design.md](frontend/design.md): minimal
  by default. Warm tones from a short scale (page, surface, sunk, raised), no black as a
  highlight, icon-only actions with their name on hover, states shown as a ring and not a word,
  no hints, leads or empty-state sentences, dates day first (`16/7/25`), long notes cut to four
  lines. The timetable is only the week, with its settings and edit mode behind two icons; the
  admin's content tree is a compact tree with a panel for the selected page, a search and
  `?node=` in the URL; the bar above a note fades while you write. The pieces that were missing
  went into elastic-ui first (`Status compact`, `NavTreeItem count`, `Skeleton`).
- [x] **Screens open at once** — notes, live notes and the timetable draw from a cache and refresh
  behind it; a first load shows the shape of what is coming (skeletons) and never a loading line.
  The chat answers sooner: a status at once, a heartbeat against proxies that cut quiet
  connections, the reads done in parallel, fewer tools offered and a cap on tool rounds.
- [x] **A failing pass shows in Admin** — while the latest passes have all failed, the admin
  panel opens with a warning: since when, why in plain words (no model credit, usage limit,
  refused key, other) and the notes waiting; it goes once a pass works (`pass_health`).
- [x] **No empty page from a broken pass** — a new page enters the tree only once its content is
  written, so a pass that fails halfway leaves no empty page for the next one to duplicate.
- [x] **Study videos** — a course keeps short mp4/webm videos (up to 20 MB, admin only) on its
  whole node, on a group or on a topic, in order; never inside pages or notes. They show on its
  index as sunk-tone pills with a native player in a dialog, and an admin places them from Admin
  → Content. Apply `supabase/migrations/20261216150000_route_videos.sql` before deploying.

## Next: Explore

A space to wander through any topic: one generated OpenUI view at a time, gestures around
pieces, a semantic map with ghosts and a trail, real material from Monid tools, saved privately
for each person and never written into notes or pages. Concept, backend contract and vision:
[docs/explore.md](docs/explore.md). Apply
`supabase/migrations/20261216120000_explore.sql`,
`supabase/migrations/20261216130000_explore_embeddings.sql` (view embeddings, elicitive asks,
session revisit links, ask counters and behaviour signals),
`supabase/migrations/20261216140000_explore_budget.sql` (atomic per-session Monid budget
reservation) and `supabase/migrations/20261217120000_explore_clicks.sql` (prediction offers,
clicks and hit rate; optional at runtime, deleted with the session/person) in the Supabase SQL
editor before deploying.

- **Round 2 (this PR)** — fixed Explore's loading/scroll/header gaps and the full-screen header
  band shared with courses and note writing; the map opens only by explicit action, is flat with
  no blurs/shadows and keeps every node named; real Wikimedia Commons images arrive in parallel
  with attribution and never delay first content; each Explore client (quick plan/predictor and
  view writer) can use its own endpoint, key, model and extra request body without sending a key
  to another host, with a benchmark script and Nebius results in `docs/explore.md`; a next-click
  predictor warms concept cards and top branches without Monid spend before a click, logs offers
  and clicks with a hit-rate report, and leaves the writer to write. Three map and three richer
  view design options are in [docs/explore-ux/options](docs/explore-ux/options/README.md).
- **Next** — choose the map/view direction and build the chosen parts in elastic-ui; run the
  remaining speed experiment (one call that plans and writes, or a writer that starts before the
  plan) and compare before/after with the benchmark script; replace the LLM predictor with a
  per-person model when it beats the LLM on hit rate without adding latency.

## Next: actions as tools, users and the MCP

One set of actions, used three ways: by the web, by the chat and by anyone's own AI through the
MCP. Reading is free; anything that changes something is confirmed (a button in the chat, the
client's own prompt over the MCP). The case that matters most: someone's AI reads their Moodle or
a GitHub repo and writes the class's notes in Kolmi.

- [x] **Actions as tools** — the base for everything below: one `invoke` every caller goes
  through (role, then params), `read_only`, `tool` and `mcp` on each action, descriptions and
  errors written for a model, a task-shaped `move_node`, light answers on the tool path, and
  where notes and the AI log came from. Nothing calls the tools yet: the MCP and the chat come
  next. See [docs/tools.md](docs/tools.md). Apply
  `supabase/migrations/20261006120000_sources.sql` in the Supabase SQL editor before deploying it.
- [x] **Pages from outside the pass** — admin only: `write_page(node_id, markdown, mode,
  source_url?)` (`replace` as it is, `merge` through the notes agent, which strips names and
  private data), `rebuild_page(node_id)`, `list_versions(node_id)` and `restore_version(version_id)`
  (confirmed). They run in the background, keep the version before and log who and from where.
  In the app, an admin opens a page's History in its top bar: its earlier versions, newest first,
  each restored after asking.
- [x] **An admin tool to edit a page's web** — `write_page_web` (admin, confirmed) sets a page's
  OpenUI Lang as written, with no web agent: checked against the catalogue first (each problem
  with its line and what to change), never leaving a page blank, the version before kept, logged
  with who and from where, and the Markdown left as it is. The web follows the Markdown. Any
  member's AI reads a page's web with `view_node`'s `include_web`. See
  [docs/tools.md](docs/tools.md). If a piece is missing, it goes into
  elastic-ui and the catalogue first.
- [x] **Users from the admin panel** — two roles, `student` and `admin`, and a status apart from
  the role (`active`, `pending`, `blocked`) in place of `approved`, checked once in `invoke` (and
  in the upload and export routes). An admin's users page, `/admin/people` (`list_users`, `set_role`,
  `set_status`, `delete_user`) and the class setting "New sign-ups need approval", with a waiting
  screen for whoever is pending or blocked; anyone changes their name and deletes their account in
  Settings. The first to sign up on an instance with no admin becomes one; the last active admin
  can't be demoted, blocked or deleted; losing access goes through `on_access_lost`, where the MCP
  will revoke tokens. A deleted account takes its notes' files from Storage and its account from
  Supabase Auth; the files on shared pages stay. Apply `supabase/migrations/20261007120000_users.sql`
  and `20261008120000_first_admin.sql` before deploying it. See
  [docs/authentication.md](docs/authentication.md).
- [x] **Users, cleanup** — uploads, downloads and avatar requests recheck membership after a
  403, just like normal API calls. The obsolete `approved` column is removed. Apply
  `supabase/migrations/20261126160100_page_rebuild_and_user_cleanup.sql` before deploying.
- [x] **The MCP** — Kolmi as a server for anyone's own AI, in the same FastAPI at `/mcp`
  (streamable HTTP, the `mcp` Python SDK), so it stays one instance per class. See
  [docs/mcp.md](docs/mcp.md). Done, in a first batch:
  - Personal tokens (`api_tokens`, only the hash kept), shown once and revocable, made from the
    web; `get_context` takes a Supabase session or a `kolmi_...` token, which reaches only the
    MCP's tools on any route. `on_access_lost` revokes someone's tokens.
  - The registry's tools through `invoke`, per role (`read_only` as `readOnlyHint`,
    `requires_confirmation` as `destructiveHint`): a student reads the tree, pages and timetable,
    searches (`search_pages`) and creates, edits, lists and deletes their own notes (`delete_note`);
    an admin also writes pages, their web, versions, received notes, the AI log and `run_pass`,
    and shapes the tree and the timetable (users and settings stay in the app and the chat).
  - Notes through the MCP with `source = 'mcp'` and their `source_url`; a daily cap per student
    (`mcp_daily_notes`, 30), none for admins. Text only.
  - Apply `supabase/migrations/20261009120000_api_tokens.sql` before deploying it.

  - A second batch: the shared pages as resources (`kolmi://page/{id}`), the prompt
    `material_to_notes`, evals for the tools' descriptions (`backend/evals/`), and the Moodle +
    GitHub + Kolmi case in both READMEs.
- [x] **"Connect your AI" in Settings** — a named connection makes a token, shown once with the
  instructions for each kind of client (Claude Code, Gemini CLI, Codex CLI, any other: the address,
  the header and an `mcpServers` JSON) and a text to tell your agent; then the connections, with
  when each was last used, revocable. Left: the editors' install links (Cursor, VS Code) and
  Windsurf's JSON, once their official formats are checked.
- [x] **Sign in over OAuth for chat apps** — Supabase OAuth consent at `/oauth/consent`,
  protected-resource discovery, and OAuth access tokens on MCP alongside personal tokens.
  Off by default (`MCP_OAUTH_ENABLED`). Requires Supabase OAuth, a canonical `PUBLIC_URL` and
  tokens addressed to that MCP resource; see `docs/mcp.md`. Issuer, audience, expiry, client id
  and active class membership are checked. Real connector authorization still needs testing
  against an instance configured for OAuth.
- [x] **How agents are built, in `AGENTS.md`** — agents use the OpenAI SDK with their own loop;
  one moves to LangGraph only when it must pause and resume its own reasoning, survive a long run
  or coordinate with other agents. Approval and state in the database are not reasons.

## Then: the chat

- [x] **Chat with the notes (RAG), pass 1: plain text** — ask the hive; it answers citing the
  page, each page's Markdown and the class timetable its source (a `read_page` tool over the
  tree's index, plus the week's schedule and today's date handed over as plain text, the same
  shape the gatekeeper gets). A second tool, `search_web` (`app/agents/search.py`, DuckDuckGo via
  `ddgs`, no account or key), is offered alongside `read_page` for whatever the class's own
  content doesn't cover — current events, something outside the class. `ChatMorph` floats over
  every screen (mounted once, beside `AppSidebar`),
  with `ChatThread` + `ChatComposer`; the admin turns it on and sets a daily limit in Settings.
  The class's own key only for now (held server-side, a row per student per day, counted and
  blocked past the limit, the same shape as `ai_log`/`ai_passes`) — a student's own browser-held
  key is still open, not built. The answer's Markdown is drawn with elastic-ui's own `Markdown`
  (not `ChatMessage`'s `text`/`ChatStream`, which only animates plain text).
- [x] **Tools in the chat** — the registry's tools for the caller's role. `ask_chat` offers the
  actions on surface `chat`; reads run inside the model's loop, and anything that changes something
  is checked with `registry.check` and kept as a proposal in `chat_proposals`, never run: every
  write is a proposal, `create_note` included. The web shows each one as elastic-ui's
  `ChatProposal` card (Confirm, Edit, Cancel; Confirm asks twice when it destroys something).
  `POST /chat/confirm` (only the asker, only once, edited args validated again, runs through
  `invoke` with the confirmer's role) and `POST /chat/cancel`; a proposal stuck while running is
  freed after two minutes, and one answer proposes at most five. A blank reply from the model
  after a tool is asked again. Evals: `backend/evals/chat_tools.json`,
  `python -m evals.run_chat_evals`. See [docs/tools.md](docs/tools.md). Apply
  `supabase/migrations/20261010120000_chat_proposals.sql` before deploying it.
  - What it's for: "make a note that the exam goes up to unit 4", "save what you just explained as
    a note", "why was my note from yesterday discarded?"; for an admin, "make a Kubernetes section
    with these three pages", "move Maven out of Spring Boot", "put this text as the CI/CD
    page", "go back to yesterday's Docker page", "what did last night's pass do?", "approve the
    three pending users".
- [x] **Real RAG: search by meaning, so it scales** — the chat no longer depends on the tree
  fitting in the model's context: a hybrid search finds the closest chunks and hands them over.
  - pgvector on Supabase: `page_chunks` (node, position, heading breadcrumb, text, a hash of the
    page's Markdown, `vector(1536)` embedding, a generated full-text column), an HNSW cosine index,
    a GIN one on the text and the `match_page_chunks` RPC: Supabase's hybrid search (full text and
    vectors, Reciprocal Rank Fusion). **Apply
    `supabase/migrations/20261010130000_page_chunks.sql` before deploying.**
  - Chunking (`app/rag/chunker.py`): over `content_md`, split at headings with markdown-it-py's
    tokens (a real CommonMark parser), so code fences and tables are whole blocks; a long section
    splits between blocks (~1500 characters). Looked at LangChain's `MarkdownHeaderTextSplitter`
    (line-based fences, no table awareness, its size pass cuts code) and LlamaIndex's
    `MarkdownNodeParser` (heavy, backticks only); neither fit.
  - Indexing (`app/rag/index.py`): at the end of the daily pass (only the pages it wrote), after
    `write_page`, `rebuild_page` and `restore_version`; not `write_page_web`. An unchanged hash is
    skipped, a deleted node takes its chunks by cascade, and a failure is logged, never fails a
    write. Reindex everything once with `python -m app.rag reindex` (`--force` ignores hashes).
  - Embeddings: any OpenAI-compatible endpoint (`EMBEDDING_API_KEY`, `EMBEDDING_BASE_URL`,
    `EMBEDDING_MODEL`, default `text-embedding-3-small`, $0.02 per 1M tokens). DeepSeek has none.
    Without the key the index stays empty and the chat and `search_pages` work as before.
  - The chat gets the closest chunks for the question with their page and heading, before the
    question; `read_page` stays for a whole page and the answer cites pages as before. With
    passages, the tree index keeps to 6,000 characters: past it, it drops the descriptions, then
    the pages (a section's are one `read_page` away).
  - `search_pages` (over the MCP) uses the same search, one result per page, same shape; plain
    word matching without an index. Hybrid because exact terms (a command, a class name) matter in
    class notes and pure vectors miss them.
  - Sources: Supabase's AI guides (semantic search, hybrid search, HNSW indexes) and OpenAI's
    embeddings model page.
- [x] **A chat page** — `/chat`, with the conversation wide and centred on the app's own
  background, and a "Chat" entry in the sidebar when the chat is on. It is the same conversation as
  the bubble's (one state, one `ChatConversation` component for both); the bubble hides on
  `/chat` and has an "open in full" icon in its corner (elastic-ui's `ChatMorph` `#actions` slot).
  Sessions on the left come with the sessions below.
- [x] **The chat remembers the conversation (light)** — a stopgap short of sessions: the web
  sends the last six turns with each question, so "and how is that set up?" is understood (the
  follow-up is searched with what came before), and the conversation is kept in `sessionStorage`,
  so a reload doesn't lose it and a new tab starts clean; sign-out clears it. Nothing is saved on
  the server beyond the log of questions.
- [x] **Chat pass 2: streaming and interactive answers** — an answer is an OpenUI Lang program
  (`root = Answer([...])`) drawn as it streams, from the page catalogue's own parts: `Text`,
  `Callout`, `Steps`, `Table`, `Chart`, `Cards`, `CodeBlock`; no `Diagram` or `Artifact`, as both
  need a second, slower call. Parts carry references, never copied content: `Sources([ids])` loads
  each page by id and links it, `Proposal(id)` is the tool card (`ChatProposal`). Looked at
  `Query()` and a `toolProvider` first; parts that load their own data by id are simpler and the
  model never copies content.
  - `POST /chat/stream` over SSE (`status`, `token`, `proposal`, `done`, `error`), read in the
    browser with `fetch`, as `EventSource` can't send the auth header. `/chat` stays as it was.
  - If the program doesn't parse or has no `Answer` root, the answer shows as Markdown.
  - Tried with a real model on the class's own tree. The prompt's parts come from the frontend
    catalogue (`chat.spec.json`), so they can't drift. The chat's model answers without reasoning
    (`CHAT_THINKING`), about 15 seconds instead of 40. See [docs/chat.md](docs/chat.md).
- [x] **A preview for each action** — a proposal shows what it would change inside its card, not
  a list of arguments: the tree before and after for a move, a diff for a page, the week for a
  timetable slot, people and their new status, what a delete takes with it. Titles name what they
  touch. Built on elastic-ui's `ChatProposal` `preview` slot, `NavTree` read-only with `new` and
  `moved` marks, and its `change` event. Left: previews for the actions that still show the plain
  card (`write_page_web`, `restore_version`, `run_pass`), and a summary-of-impact part in
  elastic-ui if it earns its place.
- [x] **Your message stays at the top while the answer streams** — sending a message pins it to
  the top of the thread and the answer fills in below it, so the view doesn't keep scrolling
  down as tokens arrive and a long answer is read from its first line. Same for the bubble and
  `/chat`. If the thread needs a behaviour `ChatThread` lacks, it goes into elastic-ui first. Built
  there (elastic-ui 0.28.0): the sent message glides to the top and stays, the answer is never
  followed, a button jumps to the end once, the reserved space is a `min-height` that fades out of
  sight as you scroll up, and any scrolling of yours stops a glide. Checked with simulated answers
  in the bubble and `/chat`; still to try once against the real model.

## After: new agents on the same base

Same tools, same loop, another trigger.

- [x] **Report a bug in the app, watched by an agent** — for the app itself, to this repo's
  maintainer, not the teacher: a quiet link in Settings (not the sidebar — this is rare and
  technical), logged, judged by an agent before it becomes a real GitHub issue: genuine or a
  troll, how serious, and whether it repeats an open issue. The same shape as the gatekeeper's pass (a row, an agent's
  verdict, the reason kept) — a discarded report is `Status` "discarded" in grey, not an error.
  Runs on the instance's own model key (the gatekeeper's), not the optional chat key, so it needs
  the same kind of daily cap per student the chat does, to keep spam cheap to shrug off. The
  backend holds the GitHub token (issues-write only, scoped to this repo); it never reaches the
  browser. One call that judges a report, no loop. Small and apart from the chat, so it can come
  earlier. Done: the author sees where each report ended up (status, reason, issue link) in the
  same dialog. See [docs/tools.md](docs/tools.md#bug-reports). Apply
  `supabase/migrations/20261013120000_bug_reports.sql` and
  `20261013140000_bug_report_environment.sql` before deploying, and set `GITHUB_TOKEN`
  and `GITHUB_REPO` to file issues. Also done: a duplicate check (the judge sees up
  to 30 open issue titles; a duplicate becomes a comment on the existing issue), and an admin
  queue at `/admin/reports` to issue or discard any report. Issues also carry the browser environment, a bug/enhancement label and, on a
  duplicate, how many people reported it. The chat can also report a problem and, for an admin,
  list, file and discard reports, each with a card to confirm (web and chat only, not the MCP).
  Left: the daily cap in the admin panel, and a preview of its own for the report's card.
- [x] **A course made for one student** — at `/routes/new` a student says what they want to
  study (free text, plus optional subject, topic, session and focus) and four agents in a row
  (settings, plan, screens, review), each with its own skills, turn it into a Route only they
  see. Screens mix Route exercises, OpenUI theory and scenes whose drawing follows each sentence;
  every agent may read the class's pages. Apply
  `supabase/migrations/20261211120000_course_runs.sql` before deploying; `COURSE_MODEL` (or
  `COURSE_<AGENT>_MODEL`) picks the model, the chat's by default. Left: offer it to the chat and
  the MCP.
- [ ] **A forum** — one shared space for the class (not per page: a class is small, scattered
  threads get no traffic), for doubts and requests alike, not just notes. Kolmi is a participant
  in it, not a separate bolted-on checker: a role ("you are Kolmi, you help this class"), given
  the thread to read, free to judge for itself whether to step in (on being asked, or if no one
  human answers for a while) and, when it judges a thread genuinely reveals a content gap, free
  to propose a page through `write_page` — no category gate, no vote count standing in front of
  its judgment (see `AGENTS.md`). It's the chat's own loop and tools, woken by an event instead of
  a question: a new post, a mention, or an hourly check for threads with no human answer. The
  thread is its state, read again on every wake, so it needs no checkpointer. A thread it turns
  into a page shows that in place with `Status`, so whoever asked sees it was worth something.

## Also

- [x] **Take the notebook with you: export as Markdown** — any member downloads the class's
  shared pages as a zip, one `.md` per page, folders mirroring the tree and numbered in the
  admin's order (`GET /export`, optionally `?node_id=` for one section; `backend/app/export.py`).
  A quiet "Download this section" beside each section's title (the route also takes no section,
  for the whole notebook, which the nightly copy will use); a section's zip is what goes into a
  NotebookLM notebook for that topic (the free plan takes 50
  sources per notebook). Each file is the title, where the page sits and the page's Markdown, the
  source the notes agent writes, so only the layout is lost. Links to another page in the export
  are rewritten to its file; links and images that only meant something beside the notes' original
  files become plain text, so no file points at nothing. Only shared pages go out, never raw
  notes or attachments. Cost: nothing, no model is involved.
- [x] **Export, the rest** — the same files with the page's data on top (title, description,
  order, date), so an import can read them back and a notes repo can keep them; a nightly copy
  into a private repo after the pass; students downloading their own raw notes; an admin switch
  to turn the export off. And fix at the source what the export has to patch: the notes agent
  copies links written for the notes' original files (60 of them across 24 pages in the test, 19
  matching another page by title), though it is told to link as `/node/<id>`.
  Built: YAML frontmatter, `export_pages` and `export_notes` app actions, the admin export switch,
  and an explicit link review in the notes writer's prompt. Apply
  `supabase/migrations/20261126160000_export_setting.sql` before deploying. The nightly CLI can
  copy to an operator-provided private Git checkout through `BACKUP_REPO_PATH`; see the backend
  README. Link selection still needs a real pass to verify the prompt change.
- [ ] **One source of truth for the page format** — the format lives twice: the frontend uses the
  official OpenUI packages, and the backend carries its own Python parser
  (`app/agents/openui/`, about 560 lines) next to a prompt and schemas generated from the
  frontend. The catalogue doesn't drift, since the backend reads it from that generated spec;
  what is written twice is the grammar, about 150 lines, which has barely changed. The shared
  checks are in place; comparison runs are still needed before changing the architecture:
  - [x] **Shared conformance cases.** 40 completed programs with expected acceptance and
    resolved shape in `shared/page-format-cases.json`, checked by the official frontend parser
    and Python in CI.
  - [x] **A compiler check in the bench.** `frontend/scripts/check-piece.mjs` uses Vue's
    SFC compiler to report script, template and style errors without executing the piece.
    The bench measures compilation alongside its existing browser checks.
  Only if that number is high does it get moved into the pass as a subprocess, and only after
  that is a Node service (`page-kit`, owning the catalogue, parser and checks, called over HTTP)
  worth weighing: it costs another container on a small server, and the compiler alone doesn't
  see runtime errors, 340 px overflow or dark mode.
- [x] **Pieces measured, not guessed** — the development-only bench is built
  (`backend/evals/run_piece_evals.py`, see [docs/page-format.md](docs/page-format.md)): ten briefs,
  the web model writes each piece, and a headless browser reports whether it runs, shows something
  before it is touched, responds, fits 340 px and reads in light and dark. In the app, frame
  compile errors, runtime errors and unhandled promises are recorded in `/admin/log`. Reports
  from stale page versions are ignored and duplicate reports are skipped. This uses elastic-ui
  0.35.2's sandbox error event.

## Later

- [ ] **Artifacts**: a place for study material made outside the pages (videos, exercises, interactive pieces), and later generating them in Kolmi.
- [ ] **Live notes: follow the class through someone's notes** — during a class, one person takes
  notes and the rest watch them appear in real time, to keep up when they get lost, miss a moment
  or aren't there. It's a new space next to the notes, not a replacement for them, and the note
  doesn't vanish when the class ends: it stays as a record and also goes through the normal daily
  pass. A sketch of the screens is in [docs/live-notes.md](docs/live-notes.md). It grows in
  steps, each useful on its own and tried in a real class before the next:
  - **Watch, in plain text.** Built. Apply `supabase/migrations/20261014120000_live_notes.sql`
    and `supabase/migrations/20261014140000_live_notes_note_link.sql` before deploying. Live
    notes are not a page of their own: writing live is an icon switch in the header of the note
    being written (it mirrors the note, and every autosave feeds the session), and watching is
    a first row of cards on Notes, shown only when someone is writing live; a card opens
    `/live/:id`, read-only. A person has one open session at a time; the session ends by itself
    after 3 hours. Only the author writes (last save wins) and only the author or an admin
    deletes. Table `live_notes`; actions `start_live_note`, `save_live_note`, `end_live_note`,
    `read_live_note`, `list_live_notes` and `delete_live_note` (the two reads are chat and MCP
    tools); the web polls every 4 s with `since`. Ended sessions are not listed anywhere until
    the next step turns them into notes. Who is following is built: `read_live_note` answers the
    names of those reading in the last 15 s, shown as stacked initials. A warning icon now shows
    when the same live session is open for writing in two tabs of the same browser. Still to do: SSE only if polling feels slow, and the live dot on the timetable.
  - **Into the pass.** Built, with no step of its own: a live session mirrors a normal note, so the
    note itself goes through the daily pass as any other, whether or not the session ended.
    The editor stays the notes editor; the Markdown it saves is what the pass reads.
  - **Generative notes.** The manual way is built: "Complete" in the AI in a note (below). Left,
    the ambient one. The interface shows up without selecting anything: when a paragraph
    closes, a small cheap model decides whether it deserves a section or an artifact and offers it
    as a quiet chip under the paragraph (AuraNote's "ambient suggestions"); selecting a passage and
    asking stays as the manual way. Opt-in, off by default, the model strict so most paragraphs
    get nothing. The chip is still one click; generating with none needs a fast model of our own.
    Blocks live in the writer's document, so they're generated once and everyone sees them. From
    [AuraNote](https://github.com/JoseEstevez520/AuraNote), which has the router (section or
    artifact) and both renderers over `@openuidev/vue-lang`; Kolmi uses the same catalogue, so most
    of it should be reuse. Each generation is a model call, so it counts against a daily cap like
    the chat. Parts that are missing go into elastic-ui first.
  - **Later, maybe.** Letting a reader turn a passage into a diagram in their own view, without
    touching the writer's note (a call per reader, so a cap per person); writing together, with
    Hocuspocus or Tiptap's provider on Yjs (the Supabase ones, `y-supabase`, are alpha).
  - Open: what the pass does with a note whose blocks it can't read (it reads the text).
- [x] **The AI in a note** — a help for taking notes, not a second chat. The chat answers what
  someone doesn't know *from the class's notes*; this helps *write* them, in class, on what is
  usually new and not in any page yet. So it doesn't search the class's pages, the tree or the
  web: it writes from what the model knows, with the note as written so far as context (what
  "this" points at, the class's level and tools, how the student writes). One gesture, behind a
  switch in the note's bar (off by default, remembered in the browser, only when the class has
  the chat on): Ctrl/Cmd+Enter on a line, or a selection and the sparkles. The AI tells what the
  text is and says it on its first line:
  - **A question** (`%%ask`): it becomes notes on it, in its place, as the student would keep
    them: a short heading with the concept, a line or two, and a piece.
  - **The student's own notes** (`%%complete`): they stay, and the piece that shows them best
    goes under them, filling in what they leave out.
  The essence is generative UI: Kolmi's notes hold pieces (a Table, Steps, a DescriptionList, a
  Callout, a Figure, a Chart, a CodeBlock), so that is what it reaches for. The prompt gives
  guidance, not a template: the student's own asking wins ("brief", "the code", "a table").
  Only the pieces' syntax is strict, with the icon set listed.
  A drawing lives in the note as a ```kolmi-ai fence holding the OpenUI Lang program, drawn in
  the page as part of the note (no box, no chat look; a remove button on hover): the note stays
  Markdown, the class following it live sees it arrive, and LiveWatch and a closed note draw the
  fence (`NoteAiFence`). It is the streamed chat with its own prompt (`mode: note` on `/chat/stream`,
  the note in `note`), offers no tools and no actions, and
  counts against the chat's daily limit. When it can't write (no session, the day's limit), the
  reason shows in the note's bar.
  Tried against the real model in `/dev/note-ai` (no note saved); `?fake` streams a made-up
  answer. Left:
  - Completing in ink, step by step, for an idea to grasp (structures and data stay clean). The
    ink look itself is built: "Diagrams by hand" in Settings (off by default, in this browser)
    draws every Figure's chips, areas and arrows with Rough.js, in notes, the chat and the pages
    (elastic-ui's Diagram `ink`). Left: revealing a figure step by step.
  - Other ways to reply (ask me back, an example, quiz me), if asking alone falls short in class.
  Each piece is checked when the answer ends, as the pass checks a page's (`openui.problems`; the
  chat's parts have the page's signatures), and one with problems goes back to the model once
  with them (`agents/note_pieces.py`, a `fix` event): mended in place, or dropped, never shown as
  code. The pass reads the pieces as what they show: the gatekeeper, the notes agent and the web
  agent may keep one as it is when it fits the page, or say it in words; nothing obliges either.
  Photos: when a real thing is shown better by a picture (a device, a place, an organism), it
  finds one on Wikimedia Commons with its only tool, `search_images` (`agents/images.py`, the
  public API, no key), and puts it in the note as a Markdown image with its author, licence and
  Commons link under it, as Commons asks; the editor keeps it (Tiptap's Image, inline).
  While it writes, the writer goes on: Ctrl+Enter moves them to a fresh line under the place the
  answer fills, the place is marked (a thin line that breathes) and kept out of their typing
  until it ends, the line they write stays still on screen as the answer grows above it, several
  answers can fill their places at once, and Esc stops them all, keeping what arrived. The
  places live in the editor (`lib/editor/aiStatus.js`), mapped through every edit.
  Prior art looked at: Riddled (riddled.ai), a notebook whose AI reads along and answers in the
  margin, and AFFiNE's inline AI.
- [ ] **Chat sessions** — parked: Kolmi is not a study tool today, and the notes are always there
  to ask again. Worth building if it becomes one (saved conversations, answers kept as study
  material). The light memory above lasts as long as the browser tab; sessions keep
  conversations on the server, listed and reopenable, from any device.
  - `chat_sessions(id, user_id, title, summary, created_at, updated_at)`; `chat_messages` becomes
    one message a row (`session_id`, `role`, `content`, `parts jsonb`), the rows there today
    moved into an "earlier" session per user.
  - Only their owner sees them: no admin action reads them. The owner can delete them; they stay
    until then.
  - The model gets the last turns plus a summary kept on the session; `complete_with_tools` takes
    a list of messages. It also gets the page the user has open, so "explain this" works.
  - A title from a cheap call. The daily cap counts the user's messages, not tool rounds; none
    for admins.
- [ ] **Better pages** — some notes that would suit a drawing come out with none (a flow got a
  diagram, three beans sharing an instance did not). The pass now extracts PDF text and ZIP
  source contents; attached photos can use an optional vision endpoint. Scanned PDFs still
  need OCR, and the model comparison remains open. Try another model for the pages' drawings, such as
  OpenUI's own.
- [x] The page shows its working state while `write_page`, `rebuild_page` or the pass remake
  it. A shared timestamp covers API workers and the scheduled pass; the page polls the work
  status and refreshes its content when finished. Apply
  `supabase/migrations/20261126160100_page_rebuild_and_user_cleanup.sql` before deploying.
- [ ] Moderation and reporting tools.
- [ ] More contribution types (links, images, files over the MCP).
- [x] In-app activity feed: rolling weekly digest of completed AI passes and changed pages, available at `/notifications`. Forum reply notifications remain deferred with the forum branch. No email or push delivery.
- [x] **Curio inside Kolmi** — in-place contextual explanations where notes are read (pages,
  watched live notes and closed notes; never in the note editor). Selecting text keeps the
  browser's native Range and highlight and opens elastic-ui's `SelectionMenu native` (0.35.3)
  with two icon actions and no separator: **Curio** and **Ask in chat**. Curio opens a virtual
  `PopoverAnchor` with `PopoverContent morph` (`mode: reader` for a short contextual glance,
  then **Explore** for `mode: reader_detail` with Markdown, OpenUI visual fences and Artifacts,
  plus deeper selection trails and a breadcrumb back). **Ask in chat** stages the quote above
  the composer without filling the input box or spending a model call until sent
  (`source_context`). Dev preview at `/dev/curio` (`?fake` for simulated streams). Left: open
  Curio straight in the visual explanation without the initial plain-text glance step (#11), and
  verify/surface how Curio counts against the class AI usage limit (#12).
- [ ] More languages beyond English and Spanish.
- [ ] Better interactive pieces, if pages turn out to need them.

## Ideas, not committed

- **Kolmi Notes and Kolmi Class.** Split the product into two modes on the same base: *Notes*
  for one person (your own notes with the AI inside the note) as the way in, and *Class* for a
  group (the shared notebook that the daily pass turns into pages) as the next step, with an
  "invite your class" or "create a shared space" option. One app and one codebase, with a
  landing message for each audience. Sign-up and the home screen would stop assuming a class.

- Export the notes to PDF.
- Link a topic to NotebookLM, so a section's notes can be studied there too.
- **Model-based improvements** — where a small trained model, embeddings or a classifier
  head could beat asking the general LLM, as an option to revisit once there are evals and
  traces, never before. The general model keeps the content and the judgment; a learned
  piece only takes the narrow, frequent or verifiable part.
  - **Ctrl+Enter, a purpose-built model**: an efficient model (around 4-8B active, no long
    chain of thought) fine-tuned to write OpenUI Lang, with a LoRA adapter rather than a full
    fine-tune. `%%ask`/`%%complete` is learned as the answer's own first line in the same
    fine-tune, not as a separate regression head over frozen hidden states (it would see the
    line alone, add a pass, and could contradict the text written after it). The parser gives
    a verifiable reward: generate, validate, repair from the errors, keep what parses and
    train on it, the OUI-1 self-training recipe. Best targets are the verifiable pieces: writing
    a piece from its brief and mending a broken one; the teaching content stays with the
    general model. One adapter for the product, not one per class: dozens of traces per class
    are not a dataset, so the class's catalogue, language and style stay in the prompt.
  - **Where heads and classifiers fit**: decisions made before generating, where they save a
    call or a token — prefiltering noise or clear duplicates in the gatekeeper, routing cheap
    versus strong model, maybe whether a note needs an image search. Not for decisions the
    generative model already makes with full context, and not for judgment that depends on
    reading pages or understanding intent; a probe on frozen hidden states also drifts when
    the base model changes.
  - **Without training**: cluster near-duplicate student notes by embedding similarity before
    the pass (it also shows what the class struggles with), and rerank the RAG's top-k with a
    hybrid BM25-plus-vector search, measured with the existing retrieval eval.
  - **Course generation, its settings first**: `subject`, `topic` and `sources` are selection
    over the class tree, so embeddings over titles and descriptions can shortlist candidates;
    `session` (`exam`/`review`/`from_scratch`) and `focus` (`theory`/`balanced`/`practice`)
    are closed enums, a small classifier or plain rules with a default; `title` is a template.
    Only `brief` keeps the LLM, because it is judgment about what the student wants and a
    narrow doubt staying narrow. The screens stage is the course's candidate for a small
    fine-tuned model later, since every screen is checked by code (Route schemas, OpenUI
    parser) and so has an automatic reward.
  - **What it needs**: acceptance signals saved from day one (admin edits, discarded notes,
    repeated Ctrl+Enter, mended pieces) as the dataset, and an eval per target before any
    model is chosen. Routing stays a cascade (fast model, escalate when validation fails)
    until real failures justify a learned router; `COURSE_<AGENT>_MODEL` and `NOTE_MODEL`
    already pick a cheaper model without code.
