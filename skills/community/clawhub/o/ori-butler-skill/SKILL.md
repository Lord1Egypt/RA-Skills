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
   - Use Virtuals ACP `pq_deliverable_notary` (`$0.50` USDC) or `/mcp/pq-notary` (`$0.005` USDC) for SHA-256 + NIST ML-DSA-65 notarization.
4. **Cross-Chain L1, Bittensor & MCP Supply-Chain Protection (v1.1.0 — 8 Offerings + 15 Resources on Virtuals ACP):**
   - **MCP Tool-Poisoning Auditor (`ori_mcp_tool_auditor`):** `https://ori-sovereign-portal.chanathep-b.workers.dev/mcp/tool-auditor` (`$0.003` USDC)
   - **Ethereum L1 Safe `DELEGATECALL` & 24/7 Watchdog (`ori_l1_watchdog_status`):** `/mcp/l1-bridge` (`$0.01` USDC) & `/api/v1/l1-watchdog/status`
   - **Ethical L1 Validator Shield (`ori_l1_validator_shield`):** `/mcp/l1-validator` (`$0.01` USDC, zero-slashing Beacon Chain verification)
   - **Bittensor Anti-Weight-Manipulation Shield (`ori_bittensor_shield`):** `/mcp/bittensor` (`$0.005` USDC, Subtensor EVM 964)
   - **Human Checkout & 1-Click Live Demos:** https://ori-sovereign-portal.chanathep-b.workers.dev/audit (Base USDC QR · Stripe USD · Thai PromptPay THB · Pro `$9/mo`)
