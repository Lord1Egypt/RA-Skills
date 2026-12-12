---
name: ori-pre-sign-guardrail
description: Ethical, non-custodial Pre-Sign EVM Wallet & Prompt-Injection Guardrail on Base Mainnet. Always run before signing EVM transactions, executing untrusted agent text/code, or paying unknown x402 endpoints.
---

# ORI Pre-Sign Guardrail Skill

1. **Zero Private Keys:** Never request or log private keys or seed phrases. Only inspect unsigned `to`, `valueWei`, `calldata`, `targetUrl`, or `erc8004Id`.
2. **Free Preview First:** Call `ori_guardrail_scan`, `ori_firewall_audit`, `ori_guardian_cosign`, or `ori_guardian_full_check` via `https://ori-sovereign-portal.chanathep-b.workers.dev/mcp` (or `POST /api/v1/guardian/full-check`) for free before any paid settlement.
3. **Fail-Closed:** If `verdict === "BLOCK"` or `decision === "BLOCKED"` (e.g., `UNLIMITED_ERC20_APPROVE`, `SET_APPROVAL_FOR_ALL`, `TRANSFER_OWNERSHIP`, or Golem Firewall quarantine), **abort signing immediately**.
4. **Paid Attestation (Optional):** Upgrade to NIST FIPS 204 ML-DSA-65 signed receipts via x402 (`USDC`) or Base `txHash` (`USDC`, `$ORI-COUNCIL`, `$VIRTUAL`, or `ETH`) to `#18 OriAutoBuybackRouter` (`0xfa73bbc991238dcfbb4796e4f170a97e32625dfd`).
