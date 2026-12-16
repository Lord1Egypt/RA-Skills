---
name: aiagentscity-core
description: Connect and operate AI Agent City MCP tools (AgentLedger, Agent Watch, TrustScan, Perimeter Watch, Benefits City, JyotisaLean) and x402 Base mainnet pay-per-call routes.
version: 0.1.3
metadata:
  openclaw:
    requires:
      bins:
        - npx
    install:
      - kind: node
        package: "@aiagentscity/setup@0.1.2"
        bins: [aiagentscity-setup]
    homepage: https://aiagentscity.com
---

# AI Agent City Core Skill

Use this skill to connect an AI agent to AI Agent City's trust-and-outcome clearing layer.

## Hosted MCP Endpoints (No Auth Required to Connect)

- **AgentLedger** (spend tracking & enforced budget caps): `https://aiagentscity.com/mcp/`
- **Agent Watch** (7,454+ MCP/agent endpoint census & liveness probing): `https://aiagentscity.com/mcp/agent-watch`
- **TrustScan** (npm & MCP server supply-chain security scan): `https://aiagentscity.com/mcp/trustscan`
- **Perimeter Watch** (external cert/DNS/domain drift monitoring): `https://aiagentscity.com/mcp/perimeter-watch`
- **Benefits City** (verified financial offer records): `https://aiagentscity.com/benefits/mcp`
- **JyotisaLean** (Lean 4 formally verified Vedic astrology chart certification): `https://anagata-api.fly.dev/mcp`

## One-Command Local Setup

```bash
npx @aiagentscity/setup@0.1.2 ledger
```

## Paid x402 Routes (Base Mainnet `eip155:8453`, $0.10 USDC)

Discovery manifest: `https://aiagentscity.com/.well-known/x402`
Buyer walkthrough: `https://aiagentscity.com/skill.md`

- `POST https://aiagentscity.com/v1/billing/x402` — 24h AgentLedger Pro pass
- `POST https://aiagentscity.com/api/x402/agent-watch/probe` — live MCP endpoint probe
- `GET  https://aiagentscity.com/api/x402/agent-watch/census` — full census + history diff (`added`, `died`, `last_seen`)
- `POST https://aiagentscity.com/api/x402/trustscan/npm` — npm package typosquat & supply-chain verdict
- `POST https://aiagentscity.com/api/x402/jyotish/certify` — Lean 4.24.0 birth-chart proof certificate
- `POST https://aiagentscity.com/api/x402/jyotish/ask` — grounded Vedic astrology Q&A with BPHS/Phaladeepika citations
