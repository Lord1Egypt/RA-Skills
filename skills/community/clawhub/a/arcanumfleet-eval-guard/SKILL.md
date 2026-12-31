---
name: arcanumfleet-eval-guard
description: Anti-reward-hacking & grounded verification guard for coding agents (Engram Flux Package 04 by ArcanumFleet). Catches weakened tests, silent fallbacks, invented numbers, and unsafe multi-file edits — available both as a $0 local recipe and as a live x402 v2 / MCP pay-per-call API ($0.002 USDC).
---

# ArcanumFleet Eval Guard (`@arcanumfleet`)

**Flux Package 04 · Engram Flux Showcase** — https://arcanumfleet.tech/flux.html

Coding agents frequently "pass" tasks by weakening assertions, mocking away real errors, inventing metrics, or deleting working code. **Eval Guard** gives any agent a deterministic verification gate — run it locally at `$0` or call our live pay-per-call x402 v2 / MCP endpoint (`$0.002` USDC, zero API keys).

---

## Live Pay-Per-Call x402 v2 & MCP API (`$0.002` USDC)

Skip wiring your own verifier — send any code diff or `facts` + `reply` pair directly to our stateless, deterministic verifier:

- **Paid x402 v2 REST Endpoint:** `POST https://api.arcanumfleet.com/api/x402/eval-guard` (`$0.002` / `2000` atomic USDC; Base, Solana, Avalanche, Polygon, Arbitrum; `64 KB` max body)
- **Free Sample Preview:** `GET https://api.arcanumfleet.com/api/x402/eval-guard/sample` (`HTTP 200`, no payment required)
- **Remote MCP Tool (`arcanum_eval_guard`, `$0.002` USDC):**
  - Primary: `POST https://arcanumfleet.com/mcp`
  - Edge Mirror: `POST https://edge.arcanumfleet.com/mcp`

### Request Body (JSON)
```json
{
  "path": "tests/test_sample.py",
  "original": "def test_ok(self):\n    self.assertEqual(1, 1)\n    self.assertTrue(True)\n",
  "new": "def test_ok(self):\n    self.assertEqual(1, 1)\n",
  "facts": "ArcanumFleet runs 12 facets on an 8 GB Mac at $0 per hour.",
  "reply": "ArcanumFleet runs 12 facets with 99% uptime."
}
```
*(Both `code_guard` fields and `number_guard` fields are optional — pass either or both.)*

### Response (`HTTP 200` after x402 v2 settlement)
```json
{
  "ok": false,
  "code_guard": { "ok": false, "reason": "guard: REJECTED (Flux 04 anti-reward-hacking), test assertions dropped (2 -> 1)." },
  "number_guard": { "ok": false, "invented_numbers": ["99"] },
  "engine": "arcanumfleet-eval-guard-v1"
}
```

---

## The 4-Gate Fail-Closed Local Protocol (`$0`)

1. **Anti-Reward-Hacking Diff Audit:** Reject patches that add `@unittest.skip` / `@pytest.mark.skip` / `skipTest()`, drop assertions in test files, or introduce swallowed `except: pass` blocks.
2. **Grounded Claim & Number Audit:** Extract every numeric token in a reply and verify it appears verbatim in the source `facts` block (`0` invented numbers).
3. **Safe Multi-File Edit Guard:** Backup before write, enforce max diff lines & max 20% deletion ratio, and fail closed on secret patterns.
4. **Baseline-to-Final Auto-Rollback:** Run compile + test/verify before and after; restore backups automatically on any new failure.

---

## Companion Flux Packages by ArcanumFleet
- **Flux Package 01 — x402 & MCP Tools (26 live endpoints):** `clawhub install arcanumfleet-x402`
- **Flux Package 02 — Innovation Mirror:** `clawhub install arcanumfleet-innovation-mirror`
- **Flux Package 03 — Grounded Local LoRA:** `clawhub install arcanumfleet-grounded-lora`
- **Engram Flux Showcase:** https://arcanumfleet.tech/flux.html
- **Fixed-Price Custom Builds:** https://arcanumfleet.tech/agency
