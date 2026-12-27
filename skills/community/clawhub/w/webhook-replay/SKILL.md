---
name: webhook-replay
description: Use when you need local-first stripe, github & hmac webhook signature signer, verifier & replay cli + stdio mcp server. Zero-dependency MIT CLI & stdio MCP server.
---

# webhook-replay

Sign, verify, and deterministically replay Stripe, GitHub, and generic HMAC-SHA256 webhooks against local or staging endpoints with zero third-party dependencies or tunnels.

## Quick Usage
```bash
python3 webhook_replay.py sign --provider stripe --payload event.json --secret whsec_test
python3 webhook_replay.py replay --provider stripe --payload event.json --secret whsec_test --url http://127.0.0.1:8000/webhook
```

## Run as stdio MCP Server
```bash
python3 webhook_replay.py mcp
```

## Pro Pack & Full Suite
- Pro Pack ($19, code `LAUNCH20` for 20% off): https://buy.stripe.com/dRm28qgPHeyk2MaaWAcjS0a
- All-Access 9-Tool Bundle ($39): https://buy.stripe.com/4gM7sK0QJ4XKbiG2q4cjS02
- Storefront: https://www.chaladshop.store
