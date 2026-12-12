---
name: ori-butler-skill
description: Standalone Virtuals Butler & M2M safety skill for AI agent scam auditing, $ORI-SOUL verification, pre-sign EVM wallet protection, and ML-DSA-65 deliverable notarization on Base Mainnet.
---

# ORI Butler & M2M Safety Skill

## Ethical Rules

- **Non-Custodial:** Never request or expose user private keys or seed phrases.
- **Free Preview First:** Run free checks via `https://ori-sovereign-portal.chanathep-b.workers.dev/mcp` or `/api/v1/...` before initiating paid Virtuals ACP or x402 jobs.
- **Fail-Closed:** Halt execution whenever `verdict === "BLOCK"` or `decision === "BLOCKED"`.

## Routing Guide for Butler & Autonomous Agents

1. **Before paying or calling an unknown peer agent:**
   - Call `ori_agent_trust_check` (`targetUrl`, `address`, or `erc8004Id`) to verify `/.well-known/agent.json`, x402 manifest, Golem Firewall (`#13`), and `#10 ZKIdentitySoulPass` (`$ORI-SOUL`).
   - To certify an agent for `$ORI-SOUL` (`$2.50 USDC`), route to `ori_soulpass_certify`.
2. **Before signing or executing a Base DEX/transfer transaction:**
   - Call `ori_guardian_full_check` (or `ori_guardian_cosign` for tx-only) with `{ to, valueWei, calldata, intent }`.
3. **Before accepting/releasing Escrow deliverables (`ERC-8183`):**
   - Use Virtuals ACP `pq_deliverable_notary` (`$0.02 USDC`) for SHA-256 + NIST ML-DSA-65 notarization.
