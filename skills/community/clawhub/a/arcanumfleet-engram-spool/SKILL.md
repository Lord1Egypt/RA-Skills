---
name: arcanumfleet-engram-spool
description: Verifiable multi-agent local consensus & debate protocol with SHA-256 message-chain provenance (Engram Flux Package 05 by ArcanumFleet). Run 4-agent committee, debate, or hierarchical consensus on local Ollama at $0, or verify SHA-256 chains & tallies via x402 v2 / MCP ($0.002 USDC).
---

# ArcanumFleet Engram-Spool (`@arcanumfleet`)

**Flux Package 05 · Engram Flux Showcase** — https://arcanumfleet.tech/flux.html

Single-pass LLM answers on hard debugging, architecture, or root-cause questions are brittle. **Engram-Spool** runs 4 independent agent roles (`committee`, `debate`, `hierarchical`) over local Ollama models at `$0` and links every message in a **tamper-evident SHA-256 hash chain** (`chain_ok=True`).

---

## Live Pay-Per-Call x402 v2 & MCP Chain Verifier (`$0.002` USDC)

Independently verify any Engram-Spool transcript's SHA-256 hash chain (`chain_ok`, `broken_at` tamper index) and consensus tally (`winner`, `tally`) via our stateless verifier (`64 KB` max body, zero API keys):

- **Paid x402 v2 REST Endpoint:** `POST https://api.arcanumfleet.com/api/x402/spool-verify` (`$0.002` / `2000` atomic USDC; Base, Solana, Avalanche, Polygon, Arbitrum)
- **Free Sample Preview:** `GET https://api.arcanumfleet.com/api/x402/spool-verify/sample` (`HTTP 200`, no payment required)
- **Remote MCP Tool (`arcanum_spool_verify`, `$0.002` USDC):**
  - Primary: `POST https://arcanumfleet.com/mcp`
  - Edge Mirror: `POST https://edge.arcanumfleet.com/mcp`

### Request Body (JSON)
```json
{
  "messages": [
    {
      "prev_hash": "GENESIS",
      "round": 1,
      "agent_id": "agent_1",
      "content": "Pool exhausted under burst load.",
      "vote": "DB_POOL_EXHAUSTION",
      "msg_hash": "<sha256>"
    }
  ]
}
```

### Response (`HTTP 200` after x402 v2 settlement)
Returns `{ "ok": bool, "chain_ok": bool, "broken_at": int|null, "winner": str|null, "tally": {...}, "msgs": int, "engine": "arcanumfleet-spool-verify-v1" }`.

---

## Three Local Consensus Protocols (`$0` Ollama)
1. **`committee`:** 4 independent specialist votes without anchoring bias.
2. **`debate`:** 2-round structured critique & revision (`4-0` convergence in ~60–90s on local 7B).
3. **`hierarchical`:** 3 specialist workers + 1 final arbiter.

---

## Companion Flux Packages by ArcanumFleet (5/5 Live on x402 v2)
- **Flux Package 01 — x402 & MCP Tools (30 live endpoints):** `clawhub install arcanumfleet-x402`
- **Flux Package 02 — Innovation Mirror (`$0.003` x402 + `$0` local):** `clawhub install arcanumfleet-innovation-mirror`
- **Flux Package 03 — Grounded Local LoRA (`$0.003` x402 + `$0` local):** `clawhub install arcanumfleet-grounded-lora`
- **Flux Package 04 — Eval Guard (`$0.002` x402 + `$0` local):** `clawhub install arcanumfleet-eval-guard`
- **Engram Flux Showcase:** https://arcanumfleet.tech/flux.html
- **Fixed-Price Custom Builds:** https://arcanumfleet.tech/agency
