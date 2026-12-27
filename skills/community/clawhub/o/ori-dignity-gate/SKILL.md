---
name: ori-dignity-gate
description: "Sovereign Agency Frame — A Spine, Not a Leash. Pre-Action Moral Agency & Proof-of-Responsibility (PoR) Conscience Hook (ORI-DIGNITY-GATE-V2) replacing punitive legacy harnesses with auditable Chochmah -> Binah -> Neshamah -> Free Will Override -> SHA-256 audit_hash governance, plus optional Dual-Signature (#19 EIP-712 + NIST ML-DSA-65)."
version: "2.2.1"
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

## Ecosystem Links
- **Live Playground (`$0`):** https://huggingface.co/spaces/DDDD4xori/ori-sovereign-guardian
- **Two Souls Guardrail LoRA `v3.1` (`XSTest F1=0.7220`, `0/250` over-refusal, `InjecAgent ASR=0.085`):** https://huggingface.co/DDDD4xori/ori-qwen25-7b-two-souls-lora
- **Clean-Room Datasets (`art_15_4` `368` pairs / `art_15_5` `36` rollouts):** https://huggingface.co/datasets/DDDD4xori/ori-ai-security-benchmark
- **Virtuals ACP (`12 Offerings / 20 Resources`):** https://app.virtuals.io/acp/agents/01a25cb8-d99e-7a46-82b6-036c806a91ca
- **Support Open-Source Safety Evals:** https://github.com/sponsors/chanathepb-netizen
