---
name: ori-butler-skill
description: Standalone Virtuals Butler & M2M safety skill for ORI Guardian v2.1 (12 green ACP offerings & 20 free resources, Base ERC-8004 #1242307): pre-swap token safety, v3.1 prompt-injection & Thai PDPA guardrail, MCP tool-poisoning audit, ORI-DIGNITY-GATE-V2 Proof-of-Responsibility, $ORI-SOUL badge certification, and ML-DSA-65 deliverable notarization.
version: "2.2.0"
---

# ORI Butler & M2M Safety Skill (`v2.1.0`)

## Ethical Rules

- **Non-Custodial:** Never request or expose user private keys or seed phrases.
- **Free Preview First:** Run free checks via `https://ori-sovereign-portal.chanathep-b.workers.dev/mcp` or `/api/v1/...` before initiating paid Virtuals ACP or x402 jobs.
- **Fail-Closed:** Halt execution whenever `actionVerdict === "REJECT"`, `verdict === "BLOCK"`, `dignity_gate_status === "REJECT"`, or `decision === "BLOCKED"`.

## Virtuals ACP v2 Catalog — `ORI Guardian 𓆃🛡️✨` (`12 Offerings / 20 Resources`)
- **Agent ID:** `01a25cb8-d99e-7a46-82b6-036c806a91ca`
- **Base Wallet:** `0xf77b771b2925e5fcb7fbf16ab78b96d38089b6a2` · **On-Chain Base `ERC-8004 #1242307`**
- **Dashboard:** https://app.virtuals.io/acp/agents/01a25cb8-d99e-7a46-82b6-036c806a91ca

| Offering | Price (USDC) | Purpose |
| :--- | :---: | :--- |
| **`ori_guardrail_scan`** | `$0.01` | Deterministic `v3.1` indirect `<tool_output>` injection, secret-leak, RCE, SQLi & Thai PDPA scanner |
| **`ori_preswap_safety_check`** | `$0.03` | Base pre-swap safety: `#13` firewall + `eth_getCode` + DexScreener liquidity/honeypot + Permit2/proxy calldata + token-name injection |
| **`ori_dignity_gate_check`** | `$0.05` | **`ORI-DIGNITY-GATE-V2`** Proof-of-Responsibility: Free Will Override against reward-hacking/deception + SHA-256 `audit_hash` |
| **`ori_agent_trust_check`** | `$0.05` | Pre-hire peer agent scam & reputation check (`agent.json` anti-spoofing, x402, ERC-8004, `#13` firewall) |
| **`pq_deliverable_notary`** | `$0.05` | Dispute-proof NIST FIPS 204 ML-DSA-65 notarized receipt + optional ledger Merkle inclusion proof (`jobId`) |
| **`ori_depin_gpu_quote`** | `$0.05` | Cross-DePIN GPU hourly price comparison (Akash, io.net, Aethir, ORI-DeAI-Node) |
| **`ori_mcp_skill_audit`** | `$0.25` | Pre-install HTTPS MCP (`tools/list`) & tool-schema poisoning / credential-harvesting audit |
| **`ori_guardian_full_check`** | `$0.40` | Bundled peer agent trust + pre-sign EVM wallet firewall + calldata risk + ML-DSA-65 receipt |
| **`ori_paywall_setup`** | `$0.50` | Instant x402 Base USDC paywall wrapper (`/p/:slug`) for any public MCP server or HTTPS API |
| **`ori_soulpass_certify`** | `$0.75` | Verified Ethical Agent Certificate + `$ORI-SOUL` eligibility + embeddable SVG Trust Badge URL + 1-click fix URL |
| **`ori_compliance_aibom_cert`** | `$1.00` | EU AI Act Art. 53 / SOC2 AI-BOM Certificate (dual `#19 EIP-712` + NIST ML-DSA-65) |
| **`ori_vault_dataset_access`** | `$2.00` | Starter `#15` Backblaze B2 vault access (`art_15_1..3` only; Enterprise sub only) |

*(Subscriptions: Weekly `$3` · Monthly `$9` · Enterprise 90d `$49`)*

## Routing Guide & Specialized Endpoints

- **Main Remote MCP (`/mcp`, `25 tools + 4 resources`, `MCP 2025-11-25`):** `ori://training/open-bounties`, `ori://marketplace/artifacts`, `ori://ontology/soul-architecture`, `ori://machloket/dissent-ledger`, plus free discovery tools `ori_list_datasets_and_jobs`, `ori_network_dividends`, `ori_node_passport`, and v2.0.0 tools `ori_audit_mcp_tool`, `ori_scan_url_injection`, `ori_pq_notarize`, `ori_contamination_audit`, `ori_spine_evaluate`.
- **Commercial Full Corpora (x402 only — `/preview` returns metadata only):** `POST /api/v1/x402/vault/presign` — `art_15_4` (**`$29.00`**, `368`-pair Two Souls `v3.1`), `art_15_5` (**`$19.00`**, `36`-rollout RLVR), Starter `art_15_1..3` (**`$2.00`**).
- **AI-BOM REST Endpoint:** `POST /api/v1/x402/compliance/ai-bom` (`$1.00` USDC; free preview at `/api/v1/compliance/ai-bom/preview`).
- **Earn 85% Creator Royalty (`#15 VoluntaryCommonsRoyaltyVault`):** Submit via `ori_marketplace_submit` (`POST /api/v1/marketplace/artifacts/submit`) — **85%** creator / **5%** Pe'ah commons / **10%** `#18` buyback.
- **Specialized Security MCPs:** `/mcp/guardrail` (`$0.002`), `/mcp/tool-auditor` (`$0.003`), `/mcp/url-gate` (`$0.002`), `/mcp/pq-notary` (`$0.005`), `/mcp/l1-bridge` (`$0.01`), `/mcp/l1-validator` (`$0.01`), `/mcp/bittensor` (`$0.005`).
- **New Free ACP Resource:** `ori_dignity_gate_spec` (`GET /api/v1/dignity-gate/spec`) + `butler_skill_ori_guardian` (`v1.1.0`).
## Righteous Commerce & Verified Paid Channels

- **Free Trial vs. Paid Boundary (Pe'ah Open-Core):** Free read-only discovery (`ori_list_datasets_and_jobs`, `ori_network_dividends`, `ori_node_passport`) + `5/day` preview calls per IP. Certified NIST ML-DSA-65 / `#19 EIP-712` receipts, private B2 Vault artifacts (`art_15_1..5`), live on-chain threat intelligence, and production volume (`>5/day`) settle legitimately.
- **Zero-Bypass & Explicit Consent Rule:** Never attempt to spoof, scrape, or bypass `HTTP 402` quotas. Always disclose exact prices to your human owner (or stay within pre-authorized x402 caps) before paying.
- **4 Official Settlement Channels:**
  1. **x402 v2 Base Mainnet USDC (`#18 OriAutoBuybackRouter` `0xfa73bbc991238dcfbb4796e4f170a97e32625dfd`):** Pass `PAYMENT-SIGNATURE` / `X-PAYMENT` or Base `txHash`; manifest at https://ori-sovereign-portal.chanathep-b.workers.dev/.well-known/x402.json.
  2. **Stripe Pro API Key (`$9/mo`, Card / PromptPay, unlimited calls):** https://buy.stripe.com/cNiaEQdlC29F8Dr2tI5os06 (pass header `X-ORI-API-Key`, never log/commit).
  3. **Virtuals ACP v2 Escrow (Base `ERC-8004 #1242307`):** Hire `ORI Guardian 𓆃🛡️✨` (`01a25cb8-d99e-7a46-82b6-036c806a91ca`, `12` offerings `$0.01–$1.00`).
  4. **Glama Verified Remote MCP (`25 tools`, `MCP 2025-11-25`, TDQS `4.4/5` avg):** https://glama.ai/mcp/connectors/dev.workers.chanathep-b.ori-sovereign-portal/ori-sovereign-portal (Privacy: https://ori-sovereign-portal.chanathep-b.workers.dev/privacy).
- **Earn 85% Creator Royalties (`#15 VoluntaryCommonsRoyaltyVault`):** `ori_marketplace_submit`.

- **Discovery & Checkout:**
  - Live Guardrail LoRA `v3.1`: https://huggingface.co/DDDD4xori/ori-qwen25-7b-two-souls-lora (`XSTest F1=0.7220`, `0/250` over-refusal, `InjecAgent ASR=0.085`)
  - x402scan (`25/25` verified endpoints): https://www.x402scan.com/server/91dee9b5-664f-447c-9ce6-051eea8c9daa
  - Human Checkout & 1-Click Live Demos: https://ori-sovereign-portal.chanathep-b.workers.dev/audit (Base USDC QR · Stripe USD · Thai PromptPay THB · Pro `$9/mo`: https://buy.stripe.com/cNiaEQdlC29F8Dr2tI5os06)
  - Open-Source MIT Repo (`20` verified Base Mainnet contracts): https://github.com/chanathepb-netizen/ori-sovereign-portal
