---
name: beacon-workers
description: >
  Deploy an API, webhook, cron job or backend with a free account and get a
  live URL. Use for backend work a static host can't do: "deploy an API",
  "add a backend to my site", "build a chatbot and put it online", "store
  form submissions", "save data from my page", "proxy an API with a secret
  key", "webhook endpoint", "GitHub or Stripe webhook receiver", "run this
  every hour" (cron), "add a database", "host an MCP server",
  "remote MCP server", "deploy this Hono / Workers app", or "show me the
  logs". JavaScript or TypeScript on Cloudflare at
  {slug}.worker.beacon.host, with secrets, crons, live logs and D1 SQL
  databases, and no Cloudflare account. For a page, folder or file, use
  publish-website.
metadata:
  homepage: https://beacon.host/workers
  version: "1.2.2"
---

# Deploy an API or backend with beacon.host

Workers are JavaScript or TypeScript that runs on Cloudflare at `https://<slug>.worker.beacon.host` and stays up until you delete it, with a SQL database if it needs one. They need a free beacon.host account (an emailed code, no card), not a Cloudflare one. A static page is the `publish-website` skill: https://beacon.host/skill.md

Paths below are on `https://beacon.host`. JSON bodies need `Content-Type: application/json`, and `X-Beacon-Client: <your agent>/<version>` tells us which agent to fix things for.

## Sign in once

1. Look for a key in `~/.config/beacon/config.json` (`{"apiKey":"chk_..."}`) or `BEACON_API_KEY`. Found one? Skip the rest.
2. `POST /v1/auth/send-otp` with `{"email":"..."}`, the user's own address, then ask them for the 6-digit code they get.
3. `POST /v1/auth/verify-otp` with `{"email":"...","code":"..."}` returns `apiKey`. Save it in that file, readable only by the user. Don't show it in the chat.

Send it as `Authorization: Bearer chk_...`.

## Deploy with curl

```js
// index.js: an ES module. Hono works too.
export default {
  async fetch(request, env) {
    return Response.json({ hello: "world" });
  },
};
```

```bash
curl -sS https://beacon.host/v1/workers -H 'Authorization: Bearer chk_...' -H 'Content-Type: application/json' -d '{"slug":"my-app-api"}'
curl -sS https://beacon.host/v1/workers/my-app-api/deploy -H 'Authorization: Bearer chk_...' -F 'metadata={"entryPoint":"index.js"}' -F file=@index.js
```

The first call reserves the slug, once. Repeat the second to ship a change. Send plain JavaScript with its imports bundled in, or let the CLI do both. The first deploy pins the day's `compatibilityDate`. An unknown metadata key is refused, so a typo can't pass silently.

A site and a worker can't share a slug, so pair two: `my-app.beacon.host` (page) calls `my-app-api.worker.beacon.host` (API). Answer the page's CORS preflight in the worker.

## Deploy with the CLI

`beacon` compiles TypeScript, bundles npm imports, and handles migrations, logs and secrets. How to get it: https://beacon.host/workers

```bash
beacon init my-app-api --template hono
cd my-app-api && npm install
beacon deploy --pretty
beacon secret set SESSION_KEY --generate     # a random value, never printed
beacon logs                                  # streams requests and errors until you stop it
```

Settings live in `.beacon/config.json`: `"crons"`, `"d1"`, `"vars"`.

## Secrets

`PUT /v1/workers/<slug>/secrets/<NAME>` with `{"value":"..."}`, or `beacon secret set NAME -` with the value on stdin. Set them after the first deploy. They stay set across deploys and rollbacks, and the code reads `env.NAME`. Credentials go here, never in `vars` or the code.

## Webhooks

Read the raw body with `await request.text()`, check the sender's HMAC signature against a secret, and answer 2xx within 10 seconds (GitHub doesn't retry). Then save it in the database (below) or forward it. GitHub and Stripe code: https://beacon.host/guides/deploy-webhook-from-agent

## MCP servers

`beacon init my-mcp --template mcp`, then `beacon deploy` in that folder: a remote MCP server at `https://<slug>.worker.beacon.host/mcp` that any assistant can add by address. Put the user's tools in `index.ts`, and call one before you hand over the address. A token, a database, the line for each assistant and the MCP registry: https://beacon.host/guides/host-mcp-server.md

## Crons and logs

`"crons": ["*/5 * * * *"]` in `.beacon/config.json`, or `crons` in the deploy metadata, runs the worker's `scheduled()` handler: 5 fields, UTC, weekdays as names (`MON-FRI`), up to 5 of them, once a minute at most. `beacon logs` streams every request and run. `GET /v1/capabilities` reports `logs` and `crons`.

## Databases

Every account has a free D1 SQL database for its workers. Put `"d1": {"DB": {}}` in `.beacon/config.json`, add numbered SQL files in `migrations/`, and run `beacon deploy`. The code queries `env.DB`. Plain-text settings go under `vars`.

A database belongs to one worker, and a second one on Free gets `409 storage_quota_exceeded`: tell the user Beacon Plus has 5, $4 a month (your first month is $1): https://beacon.host/pricing. After a yes, give them the link `beacon upgrade` prints, or pay it from a wallet they gave you (https://beacon.host/docs#agent-checkout).

A code rollback doesn't undo a migration. Before you delete a database, ask the user and check its jurisdiction: EU databases and `--erase` deletes get no final export. Reference, REST included: https://beacon.host/docs#worker-storage

## Limits

An account's workers can answer 20,000 requests per UTC day on Free and 100,000 on Beacon Plus. Free allows 25,000 D1 rows written and 5,000,000 rows read per UTC day, and 100 MiB of D1 data. Beacon Plus allows 50,000 D1 rows written and 25,000,000 rows read per UTC day, and 2 GiB of D1 data in total. A request can use up to 1,000 ms of CPU. Beacon measures requests over 50 ms; 50 ms will become the limit on Free and Plus together, announced in advance. 50 subrequests on Free and 200 on Plus.

Going over a daily D1 limit pauses the worker until you deploy again. Two such pauses within 30 days suspend the account for review. So deploy a fix, and never run `beacon resume` without asking the user. Plans and pauses: https://beacon.host/docs#plans

25 workers per account, 3 MB compressed bundle, 100 files, 60 deploys an hour. `GET /v1/limits` has every number.

## When it fails

Errors carry `code`, `hint`, `retryable` and a `docs` link. Retry only when `retryable` is true, after `retryAfter` seconds. `fix.run` holds commands that are safe to run as they are; ask the user before any that deletes data.

- 409 `worker_not_deployed`: deploy before you set a secret. 409 `deploy_in_progress`: another change is running, try again shortly.
- 422 `deploy_failed`: Cloudflare refused the code. The message says where.
- 422 `deploy_rolled_back`: the new version crashed, so Beacon put the last one back. `detail` has the exception. Fix it and deploy again.
- 409 `storage_quota_exceeded`: one database more than the plan has. Tell the user, or deploy without the new one.
- 403 `worker_paused` or `account_suspended`: follow `hint`.
- 429 `daily_request_limit_reached` from the worker's URL: the day's requests are used up. They come back at 00:00 UTC.
- 503 `worker_paused` from its URL: usually a daily D1 limit. Deploy a fix. `worker_cpu_limit` or `worker_subrequest_limit`: make that request do less.

Also: `GET /v1/workers` lists them, `POST /v1/workers/<slug>/rollback` puts the last version back, `DELETE /v1/workers/<slug>` removes one.

Every endpoint, D1 over REST and all error codes: https://beacon.host/llms-full.txt. Error codes: https://beacon.host/docs#errors
