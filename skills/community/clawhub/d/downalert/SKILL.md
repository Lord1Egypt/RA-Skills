---
name: downalert
description: Check live status, probe latency, and outages for 71 AI services, remote MCP servers, and AI infrastructure services via DownAlert.
license: MIT-0
homepage: https://downalert.ai
---

# DownAlert

DownAlert tracks major AI services, remote MCP servers, and AI infrastructure services. As of December 27, 2026, the catalog has 71 targets: 14 AI services, 24 remote MCP servers, and 33 AI infrastructure services. The catalog grows over time, so treat `https://downalert.ai/api/v1/status.json` and the MCP server at `https://downalert.ai/api/mcp` as the live source of truth for the current list. Public reads need no API key. Use the JSON endpoints, or the read-only MCP server when the host already has it connected.

## When to use

- Before a workflow that depends on an AI model, a remote MCP server, or AI infrastructure such as hosting, inference, search, vector databases, or email APIs.
- When an API call or MCP tool call fails, times out, or returns an unexpected gateway error.
- When the user asks whether an AI service, MCP server, or AI infrastructure service is down.

## Public JSON

Use the `.json` suffix. `https://downalert.ai/api/v1/status` and `https://downalert.ai/api/v1/incidents` return 404.

| Endpoint | Purpose |
| --- | --- |
| `GET https://downalert.ai/api/v1/status.json` | Snapshot of every tracked target (live source of truth) |
| `GET https://downalert.ai/api/v1/service/<slug>.json` | One target, with recent history |
| `GET https://downalert.ai/api/v1/incidents.json` | Active and recent incidents |
| `GET https://downalert.ai/feed.xml` | Atom feed of outage and recovery events |

```bash
curl -sS https://downalert.ai/api/v1/status.json
curl -sS https://downalert.ai/api/v1/service/openai.json
curl -sS https://downalert.ai/api/v1/incidents.json
```

### status.json

Top-level fields: `generatedAt`, `lastProbeAt`, `totals`, `services`, `activeIncidents`, `source`.

`totals` fields: `all`, `operational`, `degraded`, `major_outage`, `unknown`, `ai`, `mcp`, `infra`.

Each item in `services` has: `slug`, `name`, `type`, `category`, `status`, `latencyMs`, `lastCheckedAt`, `consecutiveFailures`, `activeIncident`, `strip24h`, `uptime30d`, `capabilities`, `source`.

`type` is one of `ai`, `mcp`, or `infra`. `status` is one of `operational`, `degraded`, `major_outage`, or `unknown`. `latencyMs` is probe latency in milliseconds. `lastCheckedAt` is UTC. `activeIncident` is `null` when none is active.

### service/<slug>.json

Top-level fields: `service`, `history24h`, `uptime30d`, `strip30d`, `incidents`.

`service` uses the same fields as one `services` item. Each `history24h` item has `checkedAt`, `status`, and `latencyMs`.

### incidents.json

Top-level fields: `generatedAt`, `incidents`.

Each incident has: `id`, `slug`, `title`, `summary`, `workaround`, `severity`, `status`, `startedAt`, `resolvedAt`, `updatedAt`.

Treat an incident as active only when `status` is not `resolved`. The list can include recently resolved incidents.

### Slugs

The lists below matched the live catalog on December 27, 2026. New targets can be added later, so confirm slugs against `status.json`.

AI: `openai`, `anthropic`, `xai`, `google-gemini`, `perplexity`, `deepseek`, `mistral`, `openrouter`, `groq`, `cursor`, `github-copilot`, `elevenlabs`, `replicate`, `hugging-face`.

MCP: `mcp-github`, `mcp-cloudflare`, `mcp-vercel`, `mcp-supabase`, `mcp-sentry`, `mcp-linear`, `mcp-atlassian`, `mcp-neon`, `mcp-stripe`, `mcp-context7`, `mcp-notion`, `mcp-google-workspace`, `mcp-microsoft-365`, `mcp-asana`, `mcp-zapier`, `mcp-airtable`, `mcp-box`, `mcp-slack`, `mcp-hubspot`, `mcp-intercom`, `mcp-figma`, `mcp-canva`, `mcp-shopify`, `mcp-paypal`.

AI infrastructure: `infra-tailscale`, `infra-e2b`, `infra-modal`, `infra-railway`, `infra-render`, `infra-fly-io`, `infra-inngest`, `infra-vercel`, `infra-aws-bedrock`, `infra-azure-openai`, `infra-vertex-ai`, `infra-cloudflare-ai`, `infra-together-ai`, `infra-fireworks-ai`, `infra-deepgram`, `infra-fal-ai`, `infra-livekit`, `infra-cohere`, `infra-firecrawl`, `infra-browserbase`, `infra-exa`, `infra-tavily`, `infra-pinecone`, `infra-upstash`, `infra-clerk`, `infra-convex`, `infra-qdrant`, `infra-turso`, `infra-resend`, `infra-supabase`, `infra-neon`, `infra-langsmith`, `infra-posthog`.

Some vendors appear twice with different slugs. For example, `mcp-vercel` is the Vercel MCP server and `infra-vercel` is the Vercel hosting platform. Pick the slug that matches what the user asked about.

If the user names a product, match it to a slug from `status.json` instead of guessing.

## Remote MCP server

Endpoint: `https://downalert.ai/api/mcp` (Streamable HTTP, read-only, no auth, live source of truth).

| Tool | Arguments | Returns |
| --- | --- | --- |
| `get_overall_status` | none | `generatedAt`, `lastProbeAt`, `totals`, `issues`, `source` |
| `get_service_status` | `slug` (required), such as `openai`, `mcp-github`, or `infra-railway` | `service`, `history24h`, `uptime30d`, `strip30d`, `incidents` |
| `list_active_incidents` | optional `includeResolved` (boolean) | `incidents` |

Prefer these tools when the MCP server is connected. Otherwise use the JSON endpoints.

```bash
curl -sS https://downalert.ai/api/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_service_status","arguments":{"slug":"openai"}}}'
```

## Private watchlist

Users who want alerts scoped to their own stack sign in at `https://downalert.ai/watchlist` and copy the private feed URLs shown there.

- JSON: `https://downalert.ai/api/v1/my-status.json?token=<feed-token>`
- Atom: `https://downalert.ai/api/v1/my-feed.xml?token=<feed-token>`

A missing token returns 401 `{"error":"Missing feed token."}`. An invalid token returns 401 `{"error":"Invalid feed token."}`. Use a private feed only when the user provides it. Do not repeat the token in the reply, and do not write it into logs or shared files.

## How to report

1. Fetch current status. Do not rely on an earlier check.
2. Report the exact `status`, `latencyMs`, and `lastCheckedAt` in UTC.
3. If the status is `degraded` or `major_outage`, include the active incident `title` and `summary`, plus `workaround` when present.
4. Link `https://downalert.ai/service/<slug>`.
5. If an outage is confirmed, suggest checking a healthy fallback model, connector, or infrastructure service from the same snapshot, and name one whose `status` is `operational`.
6. If the status is `unknown`, say the check is inconclusive. Do not call it an outage.
7. `uptime30d` can cover less than 30 days while history is still accumulating. Do not describe it as a full 30-day figure unless the history supports that.
