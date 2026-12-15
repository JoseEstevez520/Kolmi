# The MCP

Kolmi is an MCP server for each member's own AI: the assistant someone already uses (a coding
agent, an editor, a chat app) reads the class's pages and leaves notes in Kolmi as that person. The
case it is for: someone's AI reads their Moodle or a GitHub repo and writes it up as class notes.
Reading is free; what changes something the client confirms first, from the tool's own hints.

It is the same instance and the same FastAPI app as the rest, at `/mcp`. There is no other service.

## How it is built

The official Python SDK (`mcp`, 2.x): its low-level `Server`, with the tools listed and called by
two handlers, on its streamable HTTP transport (`StreamableHTTPSessionManager`), stateless and
answering JSON. Stateless means no session store, so it runs in the API's one worker as any route
does. `app/mcp_server.py` holds it; `app/main.py` adds the `/mcp` route and runs the transport in
the app's lifespan.

The SDK's high-level `MCPServer` infers each tool from a Python function's signature. Kolmi's tools
are its registry's actions, and which ones a caller gets depends on their role, so the low-level
server lists them per caller (`tools.offered(ctx, "mcp")`) with each action's own JSON Schema and
description, and runs them with `tools.run_tool`, through `invoke`.

| Action | Tool |
|---|---|
| `read_only` | `readOnlyHint` |
| `requires_confirmation` | `destructiveHint`: the client asks before calling |
| the params' model | `inputSchema` |
| the description, written for a model | `description` |

## Tokens

A personal token is `kolmi_` and 32 random bytes from `secrets` (256 bits). It is shown once, when
it is made, and only its SHA-256 hash is kept in `api_tokens`, with a prefix to tell tokens apart in
a list. A token this long can't be guessed, so a slow password hash buys nothing; a plain hash lets
each request be checked with one lookup. Each use sets `last_used_at`. A token never goes into a
log, an error or a tool's answer.

- **Made, listed and revoked from the web** (`create_my_token`, `list_my_tokens`,
  `revoke_my_token`): never tools, so an AI can't make or see a token.
- **Acts as its owner**, with their role and status. A token whose owner is pending or blocked gets
  a 401 at `/mcp`.
- **Revoked when its owner loses access:** `on_access_lost`, called when someone is blocked, made a
  student or deleted, revokes all their tokens.
- **Only the MCP's tools:** with a token, `invoke` refuses every action not offered over the MCP,
  whatever the route, and so do the upload and export routes. Managing people, settings, tokens or
  one's account is done in the app.

The bearer token goes in the `Authorization` header, as the MCP spec has it. It is checked with the
SDK's own middleware (`BearerAuthBackend`, `RequireAuthMiddleware`) and Kolmi's verifier. A request
without a good one gets a 401 with `WWW-Authenticate: Bearer`.

### Why personal tokens, not OAuth yet

The MCP authorization spec makes an HTTP server an OAuth 2.1 resource server: the client finds
the authorization server from the server's protected-resource metadata (RFC 9728), signs the
person in there, and gets a token issued for this server. Kolmi has no authorization server yet,
so it serves no metadata (pointing at one that isn't there would mislead a client), and it issues
its own tokens instead. Each is minted by this instance and good only here, which is what the
spec's audience rule is for. The coding agents and editors take a bearer token in their config;
the chat apps' connectors expect the OAuth sign-in, which is the ROADMAP's "Sign in over OAuth for
chat apps".

## What each role is offered

| | Tools |
|---|---|
| Everyone | `list_nodes`, `view_node` (with `include_web`, a page's web), `search_pages`, `list_schedule_events`, `create_note`, `update_note`, `my_notes`, `delete_note`, `list_live_notes`, `read_live_note`, `get_route_exercise`, and making a course for themselves (`create_course`, followed with `get_course_run`; an admin also sees each stage's output) |
| Admins, too | `write_page`, `write_page_web`, `rebuild_page`, `list_versions`, `restore_version`, `list_notes`, `view_ai_log`, `list_passes`, `run_pass`, the tree (`create_node`, `update_node`, `move_node`, `delete_node`) and the timetable (`create_schedule_event`, `update_schedule_event`, `delete_schedule_event`) |
| Never | the class's people, the settings, the tokens, the account, `ask_chat` (the client brings its own model), files |

A note left through the MCP has `source = 'mcp'` and, when the AI gives one, the `source_url` it
came from.

## Pages as resources

Each shared page is a resource, `kolmi://page/{id}` (the id `list_nodes` gives), with a template for
it: a client can read a page without calling a tool. It reads as the export writes it
(`export.page_markdown`): the title, where it sits, its Markdown, with a link to another page going
to that page's own resource. Only pages with content; never a raw note, a file or the web. Any
active member reads them; anything else is the spec's "resource not found" (-32002).

Admins also get `kolmi://catalogue`, the guide to `write_page_web`: the page's components with their
parameters and allowed values, when to use each, examples, and the rules for writing a figure's SVG
and an interactive piece by hand (there is no drawing model behind the MCP). It is built on each
read from the web agent's own prompt (`agents/openui/page.txt`, generated from the frontend's
catalogue) by `app/agents/catalogue.py`, so the two never disagree; the drawing rules are
`PIECE_RULES` and the figure prompt in `agents/prompts.py`, shared with the agent. Students are
told it doesn't exist (-32002), since they have no tool that needs it. `INSTRUCTIONS` and the
`write_page_web` description point to it, because a client that only reads the tools would not find it.

## The prompt

`material_to_notes` ("Turn this material into class notes"), with an optional `material` (pasted,
or where it is), walks an AI through what Kolmi expects: read the tree first, check what the pages
already say (`search_pages`, `view_node`), one note per topic in its own words with its
`source_url` and a page hint, nothing personal or secret, and a word at the end on what it did. An
admin's version folds the material into the page with `write_page` in `merge` mode instead of
leaving notes. The text is in `app/mcp_server.py`.

## Connect your AI

Settings → Connect your AI makes a token with a name and shows it once, with the instructions for
each kind of client already holding the instance's address and the token. After that only its
prefix is listed, with when it was last used, and it can be revoked. The clients and their
formats live in `frontend/src/lib/mcp-clients.js`, each with the official page it was taken from:

| Client | How | Source |
|---|---|---|
| Claude Code | `claude mcp add --transport http kolmi <url> --header "Authorization: Bearer <token>"` | https://code.claude.com/docs/en/mcp |
| Gemini CLI | `gemini mcp add --transport http --header "Authorization: Bearer <token>" kolmi <url>` | google-gemini/gemini-cli, `docs/tools/mcp-server.md` |
| Codex CLI | the token from an environment variable: `codex mcp add kolmi --url <url> --bearer-token-env-var KOLMI_TOKEN` | openai/codex, `codex-rs/cli/src/mcp_cmd.rs` |
| Any other | the address, the `Authorization` header, and an `mcpServers` JSON in Claude Code's `.mcp.json` shape | https://code.claude.com/docs/en/mcp |

Codex keeps the token in an environment variable rather than its config; an `export` typed in a
shell stays in its history, so it is better set where the shell's own secrets go.

On top of that sits a row of one-click buttons (`ConnectQuick`), also offered in a new student's
first steps (`WelcomeView`, shown once; `profiles.first_run_done_at`):

| Client | The click | Source |
|---|---|---|
| Cursor | opens `cursor://anysphere.cursor-deeplink/mcp/install?name=kolmi&config=<URL-encoded base64 of the JSON>` | https://cursor.com/docs/plugins/mcp/install-links (now served from docs.grok.com) |
| VS Code | opens `vscode:mcp/install?<URL-encoded JSON with name, type, url, headers>` | microsoft/vscode, `mcpWorkbenchService.ts` (`handleURL`, `parseMcpInstallUriPayload`) and its tests; its docs don't describe the link |
| Claude, ChatGPT | copies the address and opens the app's connector page (`claude.ai/customize/connectors`, chatgpt.com); only when OAuth is on | https://claude.com/docs/connectors/custom/add-unlisted, https://help.openai.com/en/articles/12584461-developer-mode-and-mcp-connectors |

With OAuth on (`get_mcp_connection` says so) the links carry no token: the client signs the person
in. Without it, a token named after the client is made on the click and goes inside the link.
Windsurf's JSON stays in the manual list below.

## Evals

`backend/evals/mcp_tools.json` holds requests a member might make of their AI, each with the tool
(and arguments) its first call should go to, and what it must not call. `run_mcp_evals` gives a
model the tools exactly as `/mcp` lists them for the role, the server's instructions and the
class's tree, and judges the first call; it calls no Kolmi tool and touches no database. From
`backend/`, with `LLM_*` set as for the pass (or `--model`, `--base-url`, `--api-key-env` for another):

```bash
.venv/bin/python -m evals.run_mcp_evals
.venv/bin/python -m evals.run_mcp_evals --role student --repeat 3
.venv/bin/python -m evals.run_mcp_evals --only admin-merge --verbose
```

A failing case points at a description to rewrite, not at the model. `tests/test_evals.py` keeps
the cases in step with the tools each role is offered.

## The daily cap

Each note costs a gatekeeper call, so a student's AI leaves at most `mcp_daily_notes` notes a day
(a class setting, 30 by default), counted from midnight, Madrid time. Past it, `create_note` answers
a 429 that says when they can write again, and that the app has no cap. Admins have none; notes
from the app don't count.

## Not yet

Text only: files over the MCP come later.

## OAuth connectors (optional)

Personal tokens continue to work. For browser consent with chat connectors, enable the
Supabase OAuth server, configure its authorization path as `/oauth/consent`, and enable dynamic
client registration if the connector needs it. Kolmi uses Supabase's authorization details,
approval and denial SDK methods; it does not issue authorization codes itself.

Set `MCP_OAUTH_ENABLED=true` and `PUBLIC_URL=https://class.example.com/api` on the backend.
The resulting resource is `https://class.example.com/api/mcp`. Supabase must issue OAuth access
tokens with that exact audience, the project's `/auth/v1` issuer and a `client_id`. Configure
an OAuth access-token hook if needed; normal `authenticated` audience app sessions are rejected
by MCP. Without a canonical `PUBLIC_URL`, OAuth JWTs are rejected. Configure the issuer and
resource following Supabase's OAuth MCP guide before turning the flag on.

The frontend proxy exposes protected-resource discovery at the domain root and under `/api`.
The consent page requires an active class account and displays the requesting app and scopes.
Admin actions retain their existing confirmation and role checks. OAuth is off by default.
