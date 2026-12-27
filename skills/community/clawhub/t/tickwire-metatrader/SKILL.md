---
name: tickwire-metatrader
description: Use Tickwire's hosted MetaTrader 4 and 5 MCP server or REST API safely for account data, market data and explicitly approved trading.
metadata:
  openclaw:
    homepage: https://tickwire.io/metatrader-mcp-server/
    envVars:
      - name: TICKWIRE_AGENT_KEY
        required: false
        description: Scoped Tickwire agent key for local stdio MCP or direct agent API use. Prefer OAuth on the hosted remote MCP server when the client supports it.
---

# Tickwire for MetaTrader

Use this skill when a user asks an agent to inspect or trade a MetaTrader 4 or MetaTrader 5 account through Tickwire. Tickwire runs a real hosted terminal for each account and exposes it through a hosted MCP server, REST API and WebSocket stream.

Real money can be at stake. Start read-only, use a demo or sandbox account, and never place, modify or close a trade unless the user has explicitly approved that action and the key is allowed to trade.

## Connection choices

Prefer the hosted remote MCP server when the client supports Streamable HTTP and OAuth:

```text
https://api.tickwire.io/mcp
```

The OAuth flow lets the user choose the accounts and choose Look only or Look and trade. Do not ask the user to share a broker password with you.

For a client that only supports local stdio MCP servers, use the optional open-source bridge:

```bash
uvx tickwire-mcp stdio
```

It expects `TICKWIRE_AGENT_KEY`, a scoped `twag_` agent key. Never write that key into a repository, prompt, log or commit.

Direct REST and WebSocket access uses:

```text
https://api.tickwire.io
```

Machine-readable references:

- Agent rules: https://tickwire.io/AGENTS.md
- LLM index: https://tickwire.io/llms.txt
- OpenAPI: https://tickwire.io/openapi.json
- Sandbox guide: https://tickwire.io/docs/sandbox/

## Safe test setup

Use the free sandbox before any live account. For direct REST experiments, this keyless signup creates a restricted sandbox key and one simulated account. Keep the returned key in a shell variable or secret store without printing it:

```bash
signup_json=$(curl -fsS -X POST https://api.tickwire.io/v1/sandbox/signup \
  -H 'content-type: application/json' \
  -d '{"platform":"mt5"}')
TICKWIRE_SANDBOX_KEY=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["apiKey"])' <<<"$signup_json")
export TICKWIRE_SANDBOX_KEY
unset signup_json
```

Use `"mt4"` for MT4. Do not echo, log or commit `TICKWIRE_SANDBOX_KEY`. Anonymous sandbox keys are restricted. They can manage sandbox accounts, trade, stream and read, but cannot create agent keys, webhooks or hooks.

For end-to-end MCP testing with agent keys, use the dashboard sandbox from a Tickwire account and create a scoped sandbox agent key there. Keep it read-only unless a person deliberately enables trading for a test.

## Required trading discipline

Every trading or account-changing API call needs these headers:

- `Idempotency-Key`: one stable key per intended action, derived from your own signal or workflow id.
- `X-Actor`: a short label for the actor, such as `openclaw-agent`.
- `X-Reason`: one short line explaining why the action is being attempted.

A retry with the same idempotency key and same body is protected while Tickwire retains the replay record. It returns the first result and never creates a second broker action during that retention window. `/v1` and account-management replay records are retained for 24 hours, up to 10,000 stored results per credential. Never reuse an old key for a separate action, and never treat replay protection as permanent. A new key means a new intended action.

When a trading MCP tool accepts `client_request_id`, pass a unique one for every distinct intended action. Without it, the stdio server derives a key from the normalized arguments inside a 60-second window. Two intentionally identical orders in that window can therefore collapse into one, with the second call returning the first result instead of placing the second order.

## Outcomes

Every trading result has an outcome. Treat them exactly:

- `applied`: confirmed. Continue.
- `no_change`: nothing needed doing. Continue.
- `partial`: partly filled. Read the filled volume before acting again.
- `rejected`: not sent or not accepted. Read the error. Do not loop.
- `held`: the owner's pre-trade hook is holding it. Wait. Never resend.
- `unknown`: it may have executed. Stop and verify before any new action.

After `unknown` or a timeout, never retry with a new idempotency key. First check the agent request status, open positions, pending orders and deals. `409 idempotency_in_flight` means the first request may still be running. Wait for `Retry-After`, then repeat only with the same key.

## Owner controls are final

Never work around these responses:

- `kill_switch_engaged`
- `hook_denied`
- `read_only_key`
- `read_only_token`

They are owner decisions. Report them to the user. Do not use another key, another route or a changed order to bypass them. `hook_unavailable` is different: nothing was sent because the hook did not answer correctly, and the user or hook owner must fix it first.

## Normal workflow

1. List accounts with `list_accounts` or the REST accounts endpoint.
2. Confirm the exact account id, platform and whether access is read-only.
3. Check `get_account_health` before trading. Do not treat a missing or stale answer as connected.
4. Read positions, orders, portfolio and quote state before proposing any action.
5. Explain the intended action, size, symbol, stop loss, take profit and risk in plain language.
6. Get explicit user approval for that specific action.
7. Send once with a stable idempotency key, actor and reason.
8. Read the outcome and audit log. Handle `unknown` as described above.

Useful MCP tools include `list_accounts`, `get_account_health`, `get_portfolio`, `get_positions`, `get_quote`, `get_candles`, `get_history`, `get_audit_log`, `search_tickwire_docs`, `place_order`, `modify_position`, `close_position`, `modify_order` and `cancel_order`. Read-only keys can discover tools, but the server refuses trading calls with `403 read_only_key`.

## Time, symbols and health

Broker server time is not UTC. Read the server-time offset instead of assuming it. Use broker time for broker trading-day rules and UTC fields only when the API names them as UTC.

Symbol names, contract sizes, volume steps, netting and hedging rules are account and broker specific. Read symbol specifications before sizing. Do not infer that two brokers use the same symbol suffix or contract size.

A health state of `degraded` can mean quotes are stale. New market orders may be refused with `409 quote_stale` before anything reaches the broker. Treat that refusal as protective, not as an error to bypass.

## Content boundaries

Do not promise profit, performance, execution quality or compliance approval. Do not give financial advice. Present calculations and risks as information, and leave the trading decision to the user.
