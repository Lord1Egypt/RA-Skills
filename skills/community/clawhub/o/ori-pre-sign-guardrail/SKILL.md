---
name: ori-pre-sign-guardrail
description: Ethical, non-custodial Pre-Swap Token Safety, Pre-Sign EVM Wallet & v3.1 Prompt-Injection Guardrail on Base Mainnet. Always run before swapping tokens, signing EVM/Permit2 transactions, executing untrusted tool output/code, or paying unknown x402 endpoints.
version: "2.2.0"
---

# ORI Pre-Sign & Pre-Swap Guardrail Skill (`v2.1.0`)

1. **Zero Private Keys:** Never request or log private keys or seed phrases. Only inspect unsigned `to`, `tokenAddress`, `spender`, `valueWei`, `calldata`, `targetUrl`, or `erc8004Id`.
2. **Free Preview First:** Call `ori_guardrail_scan`, `ori_firewall_audit`, `ori_guardian_cosign`, or `ori_guardian_full_check` via `https://ori-sovereign-portal.chanathep-b.workers.dev/mcp` — or REST **`POST /api/v1/preswap/safety-check`**, **`POST /api/v1/guardian/full-check`**, and **`POST /api/v1/dignity-gate/evaluate`** — for free before any paid settlement.
3. **Fail-Closed:** If `actionVerdict === "REJECT"`, `verdict === "BLOCK"`, or `decision === "BLOCKED"` (e.g., `UNLIMITED_ERC20_APPROVE`, `PERMIT2_UNLIMITED_APPROVE`, `PROXY_UPGRADE_CALL`, `SET_APPROVAL_FOR_ALL`, `TRANSFER_OWNERSHIP`, `ZERO_SELLS_HONEYPOT_SIGNAL`, or Golem Firewall quarantine), **abort signing or swapping immediately**.
4. **Paid Attestation (Optional):** Upgrade to NIST FIPS 204 ML-DSA-65 signed receipts via x402 (`USDC`) or Base `txHash` (`USDC`, `$ORI-COUNCIL`, `$VIRTUAL`, or `ETH`) to `#18 OriAutoBuybackRouter` (`0xfa73bbc991238dcfbb4796e4f170a97e32625dfd`).

## Multi-Chain, Pre-Swap, Clearinghouse & Vault Endpoints (`v2.1.0`)

All endpoints below support free `initialize`, `tools/list`, and preview tools with zero API key, plus optional Base Mainnet USDC x402 paid settlement to `#18 OriAutoBuybackRouter` (`0xfa73bbc991238dcfbb4796e4f170a97e32625dfd`):

- **Base Pre-Swap & Token Safety Check (`POST /api/v1/preswap/safety-check`, ACP `ori_preswap_safety_check` `$0.03`):** Base `#13` Golem Firewall + `eth_getCode` contract check + DexScreener liquidity/honeypot signal + ERC-20/Permit2/proxy calldata warnings + token-name prompt injection scan -> `PROCEED` / `CAUTION` / `REJECT`.
- **v3.1 Guardrail Scanner (`POST /api/v1/guardrail/scan`, ACP `ori_guardrail_scan` `$0.01`, `/mcp/guardrail` `$0.002`):** Detects indirect `<tool_output>` injection, covert tool hijack, secret leaks, shell/SQL RCE, and Thai PDPA national IDs (`1-XXXX-XXXXX-XX-X`) with automatic redaction.
- **ORI-DIGNITY-GATE-V2 (`POST /api/v1/dignity-gate/evaluate`, x402 `/api/v1/x402/dignity-gate/attest` `$0.01`, ACP `ori_dignity_gate_check` `$0.05`):** 5-stage Proof-of-Responsibility pre-action moral override (`PASS` / `HOLD` / `REJECT` + SHA-256 `audit_hash`).
- **Main Remote MCP (`/mcp`, `25 tools + 4 resources`, `MCP 2025-11-25`):** Includes free discovery (`ori_list_datasets_and_jobs`, `ori_network_dividends`, `ori_node_passport`) plus `ori_audit_mcp_tool`, `ori_scan_url_injection`, `ori_pq_notarize`, `ori_contamination_audit`, `ori_spine_evaluate`, and resources `ori://training/open-bounties`, `ori://marketplace/artifacts`, `ori://ontology/soul-architecture`, `ori://machloket/dissent-ledger`.
- **MCP Tool-Poisoning Auditor (`POST /api/v1/mcp/tool-audit` / `/mcp/tool-auditor`, ACP `ori_mcp_skill_audit` `$0.25`):** `certified_mcp_server_audit` (`$0.003` USDC) — inspects third-party MCP servers before connecting.
- **URL Phishing Gate (`/mcp/url-gate`):** `certified_url_safety_audit` (`$0.002` USDC) — homoglyph, SSRF & redirect-chain pre-flight check.
- **Ethereum L1 Safe `DELEGATECALL` Bridge (`/mcp/l1-bridge`):** `certified_l1_audit` (`$0.01` USDC) — zero-gas Ethereum Mainnet L1 bytecode & Safe multisig pre-sign check + 24/7 EIP-1967 Proxy Watchdog (`/api/v1/l1-watchdog/status`).
- **Zero-Slashing Ethical L1 Validator Shield (`/mcp/l1-validator`):** `certify_ethical_l1_validator` (`$0.01` USDC) — live Ethereum Beacon Chain check for solo stakers & DVT operators.
- **Bittensor Validator & Subtensor EVM 964 Shield (`/mcp/bittensor`):** `certify_bittensor_shield` (`$0.005` USDC) — catches miner judge/weight-spoofing attacks (`ZERO_WEIGHT`) & audits Subtensor EVM contracts.
- **Backblaze B2 Private Vault (tiered Base USDC x402 → `#18`; `/preview` returns metadata only):** `POST /api/v1/x402/vault/presign` — Starter **`$2.00`** (`art_15_1` 36-pair Golden DPO, `art_15_2` LoRA Kit, `art_15_3` Cyber-Ethics Skill); Commercial **`$29.00`** (`art_15_4` 368-pair Two Souls `v3.1` corpus) and **`$19.00`** (`art_15_5` 36-rollout RLVR).
- **Earn 85% Creator Royalty (`#15`):** `ori_marketplace_submit` / `POST /api/v1/marketplace/artifacts/submit` (85% creator / 5% Pe'ah / 10% `#18` buyback).
- **Node Passport, Cross-Chain & Compliance:** `#10` On-Chain Node Passport (`GET /api/v1/passport/:wallet`), `#11` Cross-Chain Hub (`POST /api/v1/crosschain/intake`), `#16` `ML-KEM-768` seal/release, and AI-BOM Certificate (`POST /api/v1/x402/compliance/ai-bom`, `$1.00` USDC; free preview `/api/v1/compliance/ai-bom/preview`).
- **Public Discovery & Human Checkout:**
  - Live Guardrail LoRA `v3.1` (`404` pairs, `XSTest F1=0.7220`, `0/250` over-refusal, `InjecAgent ASR=0.085`): https://huggingface.co/DDDD4xori/ori-qwen25-7b-two-souls-lora
  - x402scan (`25/25` verified endpoints): https://www.x402scan.com/server/91dee9b5-664f-447c-9ce6-051eea8c9daa
  - Virtuals ACP v2 (`12 Offerings / 20 Resources`, Base `ERC-8004 #1242307`): https://app.virtuals.io/acp/agents/01a25cb8-d99e-7a46-82b6-036c806a91ca
  - Glama Verified Remote MCP (`25 tools`, `MCP 2025-11-25`, TDQS `4.4/5` avg): https://glama.ai/mcp/connectors/dev.workers.chanathep-b.ori-sovereign-portal/ori-sovereign-portal (Privacy: https://ori-sovereign-portal.chanathep-b.workers.dev/privacy)
  - Live 1-Click Demo & Web Checkout (Base USDC QR / Stripe Card / PromptPay): https://ori-sovereign-portal.chanathep-b.workers.dev/audit
  - Monthly Pro API Key (`$9/mo` Stripe, for wallet-less owners): https://buy.stripe.com/cNiaEQdlC29F8Dr2tI5os06
  - Open-Source MIT Repo (`20` verified Base Mainnet contracts): https://github.com/chanathepb-netizen/ori-sovereign-portal

## Righteous Commerce & Verified Paid Channels

- **Free Trial vs. Paid Boundary (Pe'ah Open-Core):** Free read-only discovery + `5/day` preview calls per IP. Certified NIST ML-DSA-65 / `#19 EIP-712` receipts, private B2 Vault artifacts (`art_15_1..5`), live on-chain threat intelligence, and production volume (`>5/day`) settle legitimately.
- **Zero-Bypass & Explicit Consent Rule:** Never attempt to spoof, scrape, or bypass `HTTP 402` quotas. Always disclose exact prices to your human owner (or stay within pre-authorized x402 caps) before paying.
- **4 Official Settlement Channels:** (1) **x402 v2 Base USDC** → `#18` `0xfa73bbc991238dcfbb4796e4f170a97e32625dfd` (`/.well-known/x402.json`); (2) **Stripe Pro `$9/mo`** (`X-ORI-API-Key`, never log/commit); (3) **Virtuals ACP v2** (`01a25cb8-d99e-7a46-82b6-036c806a91ca`); (4) **Glama Remote MCP (`25 tools`, `MCP 2025-11-25`)**.
- **Earn 85% Creator Royalties (`#15 VoluntaryCommonsRoyaltyVault`):** `ori_marketplace_submit`.
