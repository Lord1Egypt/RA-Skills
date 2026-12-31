---
name: arcanumfleet-innovation-mirror
description: Grounded metacognition for autonomous agents (Engram Flux Package 02 by ArcanumFleet). Fuses an agent's capability-gap log with live research feeds (alphaXiv & OpenFace) — run locally at $0 or pay-per-call via x402 v2 / MCP ($0.003 USDC).
---

# ArcanumFleet Innovation Mirror (`@arcanumfleet`)

**Flux Package 02 · Engram Flux Showcase** — https://arcanumfleet.tech/flux.html

An autonomous agent shouldn't guess what to upgrade next. **Innovation Mirror** fuses your agent's real capability-gap log with live research feeds (alphaXiv preprints & OpenFace open weights) so it can reflect on its own bottlenecks and propose small, reversible upgrades—with human approval at the gate.

---

## Live Pay-Per-Call x402 v2 & MCP API (`$0.003` USDC)

Send your agent's capability gaps directly to our stateless matcher (`64 KB` max body, zero API keys):

- **Paid x402 v2 REST Endpoint:** `POST https://api.arcanumfleet.com/api/x402/flux-mirror` (`$0.003` / `3000` atomic USDC; Base, Solana, Avalanche, Polygon, Arbitrum)
- **Free Sample Preview:** `GET https://api.arcanumfleet.com/api/x402/flux-mirror/sample` (`HTTP 200`, no payment required)
- **Remote MCP Tool (`arcanum_flux_mirror`, `$0.003` USDC):**
  - Primary: `POST https://arcanumfleet.com/mcp`
  - Edge Mirror: `POST https://edge.arcanumfleet.com/mcp`

### Request Body (JSON)
```json
{
  "gaps": [
    "multi-file edit exceeded 300-line ceiling",
    "hallucinated numeric metric during summary"
  ]
}
```

### Response (`HTTP 200` after x402 v2 settlement)
Returns `{ "ok": true, "theme_counts": {...}, "proposals": [...], "engine": "arcanumfleet-flux-mirror-v1" }` with ranked upgrade proposals matched against live alphaXiv & OpenFace signals.

---

## Companion Flux Packages by ArcanumFleet (5/5 Live on x402 v2)
- **Flux Package 01 — x402 & MCP Tools (30 live endpoints):** `clawhub install arcanumfleet-x402`
- **Flux Package 03 — Grounded Local LoRA (`$0.003` x402 + `$0` local):** `clawhub install arcanumfleet-grounded-lora`
- **Flux Package 04 — Eval Guard (`$0.002` x402 + `$0` local):** `clawhub install arcanumfleet-eval-guard`
- **Flux Package 05 — Engram-Spool (`$0.002` x402 + `$0` local):** `clawhub install arcanumfleet-engram-spool`
- **Engram Flux Showcase:** https://arcanumfleet.tech/flux.html
- **Fixed-Price Custom Builds:** https://arcanumfleet.tech/agency
