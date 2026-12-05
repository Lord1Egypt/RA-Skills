---
name: wakeport-agent-inbox
description: Connect an authorized Wakeport account over Streamable HTTP MCP to inspect account status, event metadata, delivery records, subscriptions, and auth challenge records.
---

# Wakeport

[Wakeport](https://wakeport.io) is an event and notification gateway that turns authorized mailbox and webhook activity into structured wake signals. Built by [Moosh Works](https://mooshworks.com). Support: [(423) 497-0505](tel:+14234970505) or `support@wakeport.io`.

## Quick start

1. Review [Wakeport](https://wakeport.io) and the [Wakeport Privacy Policy](https://wakeport.io/privacy).
2. Add `https://mcp.wakeport.io/mcp` as a Streamable HTTP MCP server in your client.
3. Authorize with OAuth using discovery metadata from `https://mcp.wakeport.io/.well-known/oauth-protected-resource` and `https://mcp.wakeport.io/.well-known/oauth-authorization-server`.
4. Request `mcp:read` for status and event inspection. Add `mcp:write` only if the workflow needs to mark an auth challenge as used.
5. Run `get_capabilities` and `list_accounts` after connecting to confirm the authorized account and available tools.

## Available tools

With `mcp:read`:

- `get_capabilities` — Lists supported server capabilities for the current OAuth grant.
- `list_accounts` — Lists the authorized account ID and connection status.
- `get_status` — Shows bounded activity counts and ingestion status for the selected account.
- `list_deliveries` — Lists delivery IDs, states, attempt counts, and timestamps.
- `list_events` — Lists recent notification event metadata records.
- `get_event` — Fetches metadata for one event by ID.
- `list_subscriptions` — Lists active notification filter subscriptions.
- `list_auth_challenges` — Lists pending auth challenge metadata records.

With `mcp:write`:

- `mark_auth_challenge_used` — Marks a pending auth challenge record as used for the authorized account.

## Privacy boundaries

Public OAuth tool responses return bounded metadata only. They omit message bodies, email subjects, sender addresses, verification codes, verification URLs, provider error text, and mailbox credentials. Do not paste mailbox passwords, OAuth refresh tokens, or verification codes into agent prompts.
