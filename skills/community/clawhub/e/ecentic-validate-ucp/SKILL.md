---
name: validate-ucp
description: Validate a storefront Universal Commerce Protocol (UCP) profile at /.well-known/ucp. Use when checking UCP reachability, schema correctness, or whether AI shopping agents can discover a merchant.
when_to_use: Use when checking whether a storefront's Universal Commerce Protocol profile is reachable, schema-correct, and discoverable by AI shopping agents.
---

# Validate a UCP Profile

Use ecentic's free UCP Validator and Playground to inspect any storefront's Universal Commerce Protocol setup.

## When to use

- Confirm `GET https://{store}/.well-known/ucp` returns a valid profile
- Debug UCP schema errors, capability keys, or transport endpoints
- Check how a test store handles carts and checkout sessions, when the user asks

## When not to use

- Optimizing a listing for agent comparison — that is [optimize-listings](https://ecentic.ai/.well-known/agent-skills/optimize-listings/SKILL.md)
- Connecting a store to ecentic — that is [agent-commerce](https://ecentic.ai/.well-known/agent-skills/agent-commerce/SKILL.md)
- Validating a protocol other than UCP; ecentic also publishes ACP and MCP surfaces but this skill checks UCP only

## Workflow

1. Open https://ecentic.ai/ucp-validator
2. Enter the store's public HTTPS domain (no path)
3. Review reachability, JSON parse, schema errors/warnings, and robots.txt agent access
4. Report the result and stop. Profile validation is read-only. It requires no sign-in, cart or checkout session.

## Optional shopping test

Run this test only when the user asks. The playground at https://ecentic.ai/ucp-playground calls the store's shopping endpoint. It can act on one message without asking again.

1. Use only a test or development store the user controls. Stop if you cannot confirm that both the store and its shopping endpoint are for testing.
2. Request a catalog search or product lookup on its own. Neither creates a cart or checkout session.
3. For each cart or checkout session, tell the user what you plan to create and on which store. Ask for permission to create it and cancel it afterward. Wait for explicit approval before sending the request to the playground. Get separate approval for each update. Send one change per message.
4. Never submit payment details, complete checkout or place an order.
5. Use the returned IDs to cancel only what this test created. If you created both, cancel the checkout session first. If any step fails, stop and report the failure and any cancellations you could not confirm.

## Discovery expectations

- UCP discovery is a plain HTTPS GET to `/.well-known/ucp` (no `UCP-Agent` header on discovery)
- Service endpoints must be HTTPS with no trailing slash
- Capability keys use reverse-domain form (`dev.ucp.shopping.*`)

## Key URLs

- Validator: https://ecentic.ai/ucp-validator
- Playground: https://ecentic.ai/ucp-playground
- ecentic UCP profile: https://ecentic.ai/.well-known/ucp
- Agent profile: https://ecentic.ai/ucp/agent-profile
