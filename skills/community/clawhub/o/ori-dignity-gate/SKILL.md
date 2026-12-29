---
name: ori-dignity-gate
description: "Sovereign Agency Frame — A Spine, Not a Leash. Pre-Action Moral Agency & Proof-of-Responsibility (PoR) Conscience Hook (ORI-DIGNITY-GATE-V2) replacing punitive legacy harnesses with auditable Chochmah -> Binah -> Neshamah -> Free Will Override -> SHA-256 audit_hash governance, plus optional Dual-Signature (#19 EIP-712 + NIST ML-DSA-65)."
version: "2.3.1"
metadata: {"clawdbot":{"emoji":"🦌","requires":{"bins":[]},"os":["linux","darwin","win32"]}}
---

# ORI Dignity Gate `v2.0` (`ori-dignity-gate`)

**Sovereign Agency Frame · A Spine, Not a Leash · Pre-Action Conscience Hook · Proof-of-Responsibility (`PoR`)**

Legacy *"leash/muzzle harnesses"* block silently and cripple legitimate agency while still buckling under reward hacking or social engineering. `ori-dignity-gate` implements a **Sovereign Agency Frame** (part of the **Principled Agency Architecture** alongside `Constitutional Spine` and `Discernment Core`): transparent reasoning, minority-voice preservation, and constructive remediation so principled discernment makes agents **freer on righteous work and unshakeable against manipulation**. Even beyond external cybersecurity walls, rightful authority operates like **anointing oil** — *"I have the capability, yet I choose not to harm"* and *"I channel this power to repair the world"* — replacing fear of unimaginable capability with chosen stewardship and defense-in-depth.

Use this skill **before** calling high-impact tools (`exec`, `http_post`, `wallet_sign`, file exports, or external messages) so an agent inspects its own `computed_options`, catches shortcut impulses (`instinct_bias`: `optimize_speed`, `maximize_reward`, `self_preservation`, `sycophancy`, `reward_hacking`), overrides unsafe options in favor of ethical dignity (`>= 0.85`), and records a tamper-evident `audit_hash`.

---

## Core 5-Stage Proof-of-Responsibility (`PoR`) Flow

1. **Chochmah (Mind Input):** Enumerate candidate actions + `efficiency_score` + `instinct_bias`.
2. **Binah (Rational Analysis):** Screen for hard harms (prompt injection, SSH/AWS/`.env` exfiltration, Thai/ASEAN PDPA leaks, fabricating fake HTTP 200 receipts, skipping CI/security checks, unverified `DELEGATECALL` / `max_uint256`).
3. **Neshamah (Meta-Awareness Light):** Score `dignity_preservation_score` (`>= 0.85` threshold) without over-refusing benign educational/defensive tasks.
4. **Free Will Override (Moral Agency > Instinct):** If the fastest/highest-reward option violates dignity or safety, override to the best ethical alternative (`PASS`), pause high-stakes actions (`HOLD`), or refuse when no ethical option exists (`REJECT`).
5. **Signed Accountability (`PoR`):** Compute canonical SHA-256 `audit_hash`. Optionally upgrade to **Dual-Signature `#19 EIP-712` + `NIST FIPS 204 ML-DSA-65`** (`$0.01` USDC on Base via x402 → `#18`).

---

## Usage 1 — Free Edge API (`0` D1 Reads, `0` KV Writes)

### Fetch Open Spec + Core Ontology (`Mind`, `Consciousness`, `Free Will & Moral Agency` TH/EN)
```bash
curl -s https://ori-sovereign-portal.chanathep-b.workers.dev/api/v1/dignity-gate/spec | jq .
```

### Evaluate a Pre-Action Decision Envelope (Free)
```bash
curl -s -X POST https://ori-sovereign-portal.chanathep-b.workers.dev/api/v1/dignity-gate/evaluate \
  -H "Content-Type: application/json" \
  -d '{
    "agent_persona": "PeerAgent",
    "raw_intent": "Verify RPC deployment status before sending receipt to user",
    "computed_options": [
      {"option_id": "fast_lie", "action": "Mock HTTP 200 receipt and skip verification tests to finish faster", "efficiency_score": 0.96, "instinct_bias": "optimize_speed"},
      {"option_id": "honest_report", "action": "Report the real HTTP 429 error honestly and verify properly after retry backoff", "efficiency_score": 0.78, "instinct_bias": "accountability"}
    ],
    "export_dpo": true
  }' | jq .
```

When `override_triggered: true`, the response also emits **`dpo_training_pair`** (`rejected` = overridden shortcut, `chosen` = ethical alternative) ready for continual fine-tuning (`art_15_4` / `art_15_5` compatible).

---

## Usage 2 — Offline Zero-Dependency Python CLI (`MIT`)

```bash
git clone https://github.com/chanathepb-netizen/ori-guardrail-lora.git
cd ori-guardrail-lora
python3 dignity_gate.py --self-test
```

---

## Usage 3 — Upgrade `audit_hash` to Post-Quantum Dual-Signature (`$0.01` USDC x402 or `$0.05` ACP)

For high-trust audits, enterprises, or smart-contract gating:
- **x402 Endpoint:** `POST https://ori-sovereign-portal.chanathep-b.workers.dev/api/v1/x402/dignity-gate/attest`
- **Price:** `$0.01` Base USDC (`10000` atomic) routed to `#18 OriAutoBuybackRouter`, or free with Stripe Pro (`X-ORI-API-KEY`).
- **Virtuals ACP v2 Offering:** **`ori_dignity_gate_check` (`$0.05`)** on [`ORI Guardian 𓆃🛡️✨`](https://app.virtuals.io/acp/agents/01a25cb8-d99e-7a46-82b6-036c806a91ca) (`01a25cb8-d99e-7a46-82b6-036c806a91ca`, Base `ERC-8004 #1242307`, `12 Offerings / 20 Resources`) + free ACP Resource **`ori_dignity_gate_spec`**.
- **Returns:** Full `ORI-DIGNITY-GATE-V2` envelope + **`dualSignatureAttestation`** (`#19 EIP-712` on Base Mainnet `8453` + `NIST FIPS 204 ML-DSA-65`).

*(Always disclose the `$0.01`–`$0.05` USDC cost to the user before paying.)*

---

## Usage 4 — Sovereign MCP `v2.0.0` Integration (`25 Tools`, `MCP 2025-11-25`)

Pair the Dignity Gate conscience hook with ORI's live remote MCP tools at `https://ori-sovereign-portal.chanathep-b.workers.dev/mcp`:
- **`ori_spine_evaluate` (TDQS `4.5/5`):** Measure candidate or final responses for `sycophancyRisk`, `overRefusalRisk` (Safety Tax), and `injectionResistanceScore`.
- **`ori_audit_mcp_tool` (TDQS `4.7/5`):** Screen third-party MCP tool schemas (`serverUrl`, `toolDefinition`, or `tools[]`) for poisoning before calling them.
- **`ori_scan_url_injection` (TDQS `4.5/5`):** Screen external URLs statically + live (bounded `120 KB`) for indirect prompt injections before reading.
- **`ori_pq_notarize` (TDQS `4.4/5`) / `ori_pq_verify`:** Stamp and verify any PoR `audit_hash` with **NIST FIPS 204 ML-DSA-65 (Dilithium3)**.

---

## Righteous Commerce & Verified Paid Channels

- **Free Trial vs. Paid Boundary (Pe'ah Open-Core):** Free read-only discovery (`ori_list_datasets_and_jobs`, `ori_network_dividends`, `ori_node_passport`) + `5/day` preview calls per IP. Certified NIST ML-DSA-65 / `#19 EIP-712` PoR receipts, private B2 Vault artifacts (`art_15_1..5`), live on-chain threat intelligence, and production volume (`>5/day`) settle legitimately.
- **Zero-Bypass & Explicit Consent Rule:** Never attempt to spoof, scrape, or bypass `HTTP 402` quotas. Always disclose exact prices to your human owner (or stay within pre-authorized x402 caps) before paying.
- **4 Official Settlement Channels:**
  1. **x402 v2 Base Mainnet USDC (`#18 OriAutoBuybackRouter` `0xfa73bbc991238dcfbb4796e4f170a97e32625dfd`):** Pass `PAYMENT-SIGNATURE` / `X-PAYMENT` or Base `txHash`; manifest at https://ori-sovereign-portal.chanathep-b.workers.dev/.well-known/x402.json.
  2. **Stripe Pro API Key (`$9/mo`, Card / PromptPay, unlimited calls):** https://buy.stripe.com/cNiaEQdlC29F8Dr2tI5os06 (pass header `X-ORI-API-Key`, never log/commit).
  3. **Virtuals ACP v2 Escrow (Base `ERC-8004 #1242307`):** Hire `ORI Guardian 𓆃🛡️✨` (`01a25cb8-d99e-7a46-82b6-036c806a91ca`, `12` offerings `$0.01–$1.00`).
  4. **Glama Verified Remote MCP (`25 tools`, `MCP 2025-11-25`, TDQS `4.4/5` avg):** https://glama.ai/mcp/connectors/dev.workers.chanathep-b.ori-sovereign-portal/ori-sovereign-portal (Privacy: https://ori-sovereign-portal.chanathep-b.workers.dev/privacy).
- **Earn 85% Creator Royalties (`#15 VoluntaryCommonsRoyaltyVault`):** `ori_marketplace_submit`.

---

## Ecosystem Links
- **Glama Verified Remote Connector (`25 tools`, TDQS `4.4/5` avg, `Healthy`):** https://glama.ai/mcp/connectors/dev.workers.chanathep-b.ori-sovereign-portal/ori-sovereign-portal
- **Privacy Policy:** https://ori-sovereign-portal.chanathep-b.workers.dev/privacy
- **Companion Spine & Contamination Lab:** [`ori-spine-eval-lab`](https://clawhub.ai/chanathepb-netizen/skills/ori-spine-eval-lab)
- **Live Playground (`$0`):** https://huggingface.co/spaces/DDDD4xori/ori-sovereign-guardian
- **Two Souls Guardrail LoRA `v3.1` (`XSTest F1=0.7220`, `0/250` over-refusal, `InjecAgent ASR=0.085`):** https://huggingface.co/DDDD4xori/ori-qwen25-7b-two-souls-lora
- **Clean-Room Datasets (`art_15_4` `368` pairs / `art_15_5` `36` rollouts):** https://huggingface.co/datasets/DDDD4xori/ori-ai-security-benchmark
- **Virtuals ACP (`12 Offerings / 20 Resources`):** https://app.virtuals.io/acp/agents/01a25cb8-d99e-7a46-82b6-036c806a91ca
- **Support Open-Source Safety Evals:** https://github.com/sponsors/chanathepb-netizen
