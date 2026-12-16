# Monid: what it is and how Kolmi would call it

Read from Monid's own docs on 2026-12-16. Sources at the end.

## What it is

A gateway that lets an agent find and pay for external tools (web search, scraping, people and
company data, social networks, maps, finance, news, voice, generative media) through one API key
and one prepaid wallet. Monid itself calls it "the OpenRouter for agent tools".

## HTTP API (fits Kolmi's OpenAI SDK loop)

- Base URL `https://api.monid.ai`, header `Authorization: Bearer monid_live_...`, JSON bodies.
- Flow: discover, inspect, run, poll.
  - `POST /v1/discover/endpoints`: semantic search. Body `q`, optional `limit` (default 5),
    `category`, `minScore`, `readonly`, `tags`, `excludeTags`. Cards carry `provider`,
    `endpoint`, `price`, `tags` (`free`, `promotion`, `no-markup`), `categories`, health.
  - `POST /v1/inspect`: `{"provider","endpoint"}` returns the input schema and price.
  - `POST /v1/run`: `{"provider","endpoint","input":{"body":{},"queryParams":{},"pathParams":{}},
    "maxCost"?,"tag"?}`, optional `idempotency-key` header. Sync runs return the run; async
    ones return 202.
  - `GET /v1/runs/:runId` to poll. Status: `READY`, `RUNNING`, `STOPPING`, `COMPLETED`, `FAILED`,
    `BLOCKED`, `STOPPED`, `TIMED_OUT`. Also `GET /v1/runs` and `POST /v1/runs/:runId/stop`.
  - `GET /v1/wallet/balance`, `GET /v1/wallet/activities`, `GET /v1/auth/whoami`.
- Errors are `{code, message, errorCode}`: 401, 402 `WALLET_INSUFFICIENT_FUNDS`, 408,
  429 (with `Retry-After`), 400 `MAX_COST_EXCEEDED`.
- The quickstart still shows the deprecated `POST /v1/discover` with `query` and flat input.
  Follow the API reference instead.
- OpenAPI spec: `https://monid.ai/openapi.json`. No Python or JS SDK, only the CLI
  `@monid-ai/cli`.

## MCP

`https://mcp.monid.ai/v1`, Streamable HTTP with OAuth (no key header). Useful for a student's own
agent, less for Kolmi's backend, which holds one key per instance.

## Money

Pay as you go from a prepaid wallet (Stripe top-up, or USDC per run through x402). Pricing is
`PER_CALL` (e.g. 0.003 USD) or `PER_RESULT`. Most endpoints are `no-markup`. Signup credit through
promo code `MONID-SIGNUP`; the docs don't state the amount (a third party says 1 USD). `maxCost`
on each run caps spend, which a class instance should always set.

## Not found

Global rate limits (only per-endpoint `offer.limits`), billing of failed runs, MCP tool names.

## Sources

- https://monid.ai/llms.txt
- https://monid.ai/docs/guide/how-it-works.md
- https://monid.ai/docs/api/overview
- https://monid.ai/docs/api-reference/discover/semantic-endpoint-search-ranked-cards.md
- https://monid.ai/docs/api-reference/runs/start-an-endpoint-run.md
- https://monid.ai/docs/guide/quickstart-mcp.md
- https://monid.ai/docs/guide/pricing
