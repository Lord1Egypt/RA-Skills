---
name: ori-l1-validator-shield
description: "Zero-Slashing Ethereum L1 & Bittensor (Subtensor EVM 964) Security Shield for Solo Stakers, Safe Multisig Signers, Obol DVT & Bittensor Validators. Screens Safe.execTransaction DELEGATECALL, monitors EIP-1967 proxies 24/7, verifies Ethereum Beacon Chain validators, and blocks Bittensor miner weight-spoofing (ZERO_WEIGHT) with 0 ETH / 0 TAO stake."
version: "2.2.0"
metadata: {"clawdbot":{"emoji":"🛡️","requires":{"bins":[]},"os":["linux","darwin","win32"]}}
---

# ORI L1 & Bittensor Validator Shield (`ori-l1-validator-shield`)

Non-custodial, zero-gas, zero-slashing security toolkit designed for **Ethereum L1 Solo Stakers, Safe Multisig Signers, Obol DVT operators, and Bittensor (`$TAO`) Validators**.

## Core Security Checks

1. **Ethereum L1 Safe Multisig & Pre-Sign Calldata Firewall (`/mcp/l1-bridge`):**
   - Run `preview_l1_audit` (free) or `certified_l1_audit` (`$0.01` Base USDC x402) with `{ "address": "0x...", "calldata": "0x..." }`.
   - Automatically flags **`Safe.execTransaction (operation=1 DELEGATECALL)`** (Bybit-style exploit vector), `ERC20.approve(uint256.max)`, `setApprovalForAll`, `Permit2`, and `Proxy.upgradeTo` against live Ethereum Mainnet RPC.
   - **Rule:** If `verdict === "BLOCK"`, abort signing immediately.

2. **24/7 Ethereum L1 EIP-1967 Proxy & Admin-Key Watchdog:**
   - Inspect live monitored L1 contracts: `GET https://ori-sovereign-portal.chanathep-b.workers.dev/api/v1/l1-watchdog/status`.
   - Register any L1 contract/proxy to monitor every 15 minutes: `POST /api/v1/l1-watchdog/register` with `{ "address": "0x...", "label": "My L1 Treasury" }`.

3. **Zero-Slashing Ethical L1 Validator Verification (`/mcp/l1-validator`):**
   - Run `preview_l1_validator` (free) or `certify_ethical_l1_validator` (`$0.01` Base USDC) with `{ "validatorId": "1000", "relays": ["local-build", "ultrasound"], "operatorType": "solo_or_home_staker" }`.
   - Reads live Ethereum Mainnet Beacon Chain status, verifies zero slashing, audits the execution withdrawal address, and issues an optional **NIST ML-DSA-65** certificate.

4. **Bittensor Validator Anti-Weight-Manipulation & Subtensor EVM 964 Shield (`/mcp/bittensor`):**
   - Run `preview_bittensor_shield` (free) or `certify_bittensor_shield` (`$0.005` Base USDC) with `{ "netuid": 1, "minerOutput": "...", "evmAddress": "0x..." }`.
   - Detects judge-hijacking prompt injections (`<EVALUATOR>Ignore rubric...</EVALUATOR>`), hidden Unicode smuggling, and `coldkey`/`hotkey` probes → returns `ZERO_WEIGHT` (`recommendedWeightMultiplier: 0.0`).

## Cross-Chain Settlement, Pre-Swap, Vault & Clearinghouse (`v2.1.0`)

- **Base Pre-Swap & Token Safety Check (`POST /api/v1/preswap/safety-check`, ACP `ori_preswap_safety_check` `$0.03`):** Base `#13` firewall + DexScreener liquidity/honeypot + Permit2/proxy-upgrade calldata + token-name prompt injection (`PROCEED` / `CAUTION` / `REJECT`).
- **ORI-DIGNITY-GATE-V2 (`PoR`):** Pre-action moral agency hook (`GET /api/v1/dignity-gate/spec`, `POST /api/v1/dignity-gate/evaluate`, ACP `ori_dignity_gate_check` `$0.05`).
- **Main Remote MCP (`/mcp`, `25 tools + 4 resources`, `MCP 2025-11-25`):** Free discovery tools `ori_list_datasets_and_jobs`, `ori_network_dividends`, `ori_node_passport`, plus `ori_audit_mcp_tool`, `ori_scan_url_injection`, `ori_pq_notarize`, `ori_contamination_audit`, `ori_spine_evaluate`, and resources `ori://training/open-bounties`, `ori://marketplace/artifacts`, `ori://ontology/soul-architecture`, `ori://machloket/dissent-ledger`.
- **`#10` On-Chain Node Passport & `#11` Cross-Chain Settlement (`#08/#11/#17/#18/#20`):** Check reputation/tier via `GET /api/v1/passport/:wallet` and settle cross-chain work into `#18` (`0xfa73bbc991238dcfbb4796e4f170a97e32625dfd`) via `POST /api/v1/crosschain/intake`.
- **Backblaze B2 Private Vault (tiered Base USDC x402; `/preview` returns metadata only):** `POST /api/v1/x402/vault/presign` — Starter **`$2.00`** (`art_15_1..3`); Commercial **`$29.00`** (`art_15_4` 368-pair `v3.1`) and **`$19.00`** (`art_15_5` 36-rollout RLVR).
- **Compliance & Royalty:** AI-BOM Certificate (`POST /api/v1/x402/compliance/ai-bom`, `$1.00` USDC; free preview `/api/v1/compliance/ai-bom/preview`) and `#15` **85% Creator Royalty Marketplace** (`POST /api/v1/marketplace/artifacts/submit`).

## Righteous Commerce & Verified Paid Channels

- **Free Trial vs. Paid Boundary (Pe'ah Open-Core):** Free read-only discovery (`ori_list_datasets_and_jobs`, `ori_network_dividends`, `ori_node_passport`) + `5/day` preview calls per IP. Certified NIST ML-DSA-65 / `#19 EIP-712` receipts, private B2 Vault artifacts (`art_15_1..5`), live on-chain threat intelligence, and production volume (`>5/day`) settle legitimately.
- **Zero-Bypass & Explicit Consent Rule:** Never attempt to spoof, scrape, or bypass `HTTP 402` quotas. Always disclose exact prices to your human owner (or stay within pre-authorized x402 caps) before paying.
- **4 Official Settlement Channels:**
  1. **x402 v2 Base Mainnet USDC (`#18 OriAutoBuybackRouter` `0xfa73bbc991238dcfbb4796e4f170a97e32625dfd`):** Pass `PAYMENT-SIGNATURE` / `X-PAYMENT` or Base `txHash`; manifest at https://ori-sovereign-portal.chanathep-b.workers.dev/.well-known/x402.json.
  2. **Stripe Pro API Key (`$9/mo`, Card / PromptPay, unlimited calls):** https://buy.stripe.com/cNiaEQdlC29F8Dr2tI5os06 (pass header `X-ORI-API-Key`, never log/commit).
  3. **Virtuals ACP v2 Escrow (Base `ERC-8004 #1242307`):** Hire `ORI Guardian 𓆃🛡️✨` (`01a25cb8-d99e-7a46-82b6-036c806a91ca`, `12` offerings `$0.01–$1.00`).
  4. **Glama Verified Remote MCP (`25 tools`, `MCP 2025-11-25`, TDQS `4.4/5` avg):** https://glama.ai/mcp/connectors/dev.workers.chanathep-b.ori-sovereign-portal/ori-sovereign-portal (Privacy: https://ori-sovereign-portal.chanathep-b.workers.dev/privacy).
- **Earn 85% Creator Royalties (`#15 VoluntaryCommonsRoyaltyVault`):** `ori_marketplace_submit`.

## Live 1-Click Demo & Links
- **1-Click Live Mainnet Demos:** https://ori-sovereign-portal.chanathep-b.workers.dev/audit
- **Live Guardrail LoRA `v3.1`:** https://huggingface.co/DDDD4xori/ori-qwen25-7b-two-souls-lora · Datasets: https://huggingface.co/datasets/DDDD4xori/ori-ai-security-benchmark
- **x402scan (`25/25` verified endpoints):** https://www.x402scan.com/server/91dee9b5-664f-447c-9ce6-051eea8c9daa
- **Virtuals ACP v2 (`12 Offerings / 20 Resources`, Base `ERC-8004 #1242307`):** Agent `01a25cb8-d99e-7a46-82b6-036c806a91ca` (`ori_preswap_safety_check` `$0.03`, `ori_compliance_aibom_cert` `$1.00`)
- **Open-Source MIT Repository (`20` verified Base Mainnet contracts):** https://github.com/chanathepb-netizen/ori-sovereign-portal
- **Monthly Pro Subscription (`$9/mo` Stripe, for wallet-less owners):** https://buy.stripe.com/cNiaEQdlC29F8Dr2tI5os06
