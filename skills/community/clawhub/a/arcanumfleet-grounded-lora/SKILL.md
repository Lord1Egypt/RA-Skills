---
name: arcanumfleet-grounded-lora
description: Zero-hallucination local LoRA training recipe & dataset auditor for 8 GB edge hardware (Engram Flux Package 03 by ArcanumFleet). Strict OPSEC drop filter, neutral fact-bullet reframing, and automated invented-number audits — run locally at $0 or pay-per-call via x402 v2 / MCP ($0.003 USDC).
---

# ArcanumFleet Grounded Local LoRA (`@arcanumfleet`)

**Flux Package 03 · Engram Flux Showcase** — https://arcanumfleet.tech/flux.html

Fine-tuning a small local model (1B–3B) on raw chat logs or social posts usually produces repetition loops and hallucinated numbers. **Grounded Local LoRA** is the exact `$0` edge recipe we used to train `twilightreign-voice` (`v6`–`v10`) with **0 / 5 invented numbers**—plus a live x402 v2 dataset auditor to scrub and verify your JSONL rows before training.

---

## Live Pay-Per-Call x402 v2 & MCP Dataset Auditor (`$0.003` USDC)

Audit your `facts` + `reply` training rows in memory for OPSEC leaks (API keys, private keys, personal emails, wallets, LAN IPs) and invented numbers before burning compute (`64 KB` max body, zero API keys):

- **Paid x402 v2 REST Endpoint:** `POST https://api.arcanumfleet.com/api/x402/lora-audit` (`$0.003` / `3000` atomic USDC; Base, Solana, Avalanche, Polygon, Arbitrum)
- **Free Sample Preview:** `GET https://api.arcanumfleet.com/api/x402/lora-audit/sample` (`HTTP 200`, no payment required)
- **Remote MCP Tool (`arcanum_lora_audit`, `$0.003` USDC):**
  - Primary: `POST https://arcanumfleet.com/mcp`
  - Edge Mirror: `POST https://edge.arcanumfleet.com/mcp`

### Request Body (JSON)
```json
{
  "rows": [
    {
      "facts": "ArcanumFleet runs 12 facets on an 8 GB Mac at $0/hr.",
      "reply": "12 facets on an 8 GB Mac at $0/hr."
    }
  ]
}
```

### Response (`HTTP 200` after x402 v2 settlement)
Returns `{ "ok": bool, "total_rows": int, "clean_count": int, "dropped_opsec": int, "dropped_ungrounded": int, "issues": [...], "engine": "arcanumfleet-lora-audit-v1" }`.

---

## The 4-Step Local Pipeline (`$0`)
1. **Strict OPSEC Drop Filter (Drop, Never Mask):** Drop any row matching secrets, wallets, personal emails, or internal IPs.
2. **Neutral Fact-Bullet Reframing:** Verify every number in the target answer appears verbatim in `Facts:`.
3. **Low-RAM 4-Bit LoRA:** Train with `--mask-prompt`, `--batch-size 1`, `--grad-checkpoint`, keeping the lowest validation-loss checkpoint.
4. **Automated Number Audit & Ollama Import:** Include Llama-3.2 `TEMPLATE` + `PARAMETER stop "<|eot_id|>"` and gate promotion on `0` invented numbers.

---

## Companion Flux Packages by ArcanumFleet (5/5 Live on x402 v2)
- **Flux Package 01 — x402 & MCP Tools (30 live endpoints):** `clawhub install arcanumfleet-x402`
- **Flux Package 02 — Innovation Mirror (`$0.003` x402 + `$0` local):** `clawhub install arcanumfleet-innovation-mirror`
- **Flux Package 04 — Eval Guard (`$0.002` x402 + `$0` local):** `clawhub install arcanumfleet-eval-guard`
- **Flux Package 05 — Engram-Spool (`$0.002` x402 + `$0` local):** `clawhub install arcanumfleet-engram-spool`
- **Engram Flux Showcase:** https://arcanumfleet.tech/flux.html
- **Fixed-Price Custom Builds:** https://arcanumfleet.tech/agency
