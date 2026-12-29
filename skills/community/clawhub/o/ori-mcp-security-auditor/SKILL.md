---
name: ori-mcp-security-auditor
description: "Pre-install MCP Security Auditor & URL Indirect-Injection Gate (Sovereign MCP v2.0.0, 25 tools, MCP 2025-11-25). Screens remote HTTPS MCP servers and tool schemas (ori_audit_mcp_tool, TDQS 4.7/5), live URLs for indirect prompt injections (ori_scan_url_injection, 4.5/5), prompt/secret/PDPA text (ori_guardrail_scan), and issues/verifies NIST FIPS 204 ML-DSA-65 receipts (ori_pq_notarize, ori_pq_verify)."
version: "2.2.1"
metadata: {"clawdbot":{"emoji":"🔍","requires":{"bins":[]},"os":["linux","darwin","win32"]}}
---

# ORI MCP Security Auditor (`ori-mcp-security-auditor` `v2.2.0`)

Zero-LLM-latency supply-chain firewall for AI agents powered by **Sovereign MCP `v2.0.0` (`25 tools`, `MCP 2025-11-25`)**. Run this skill **before** connecting to an unknown remote MCP server, installing third-party tools, or opening untrusted links.

## Workflow (Fail-Closed)

1. **Audit MCP Tool Definitions or Live Remote Servers Before Connecting (`ori_audit_mcp_tool`, TDQS `4.7/5`):**
   - **Main Remote MCP (`v2.0.0`, `MCP 2025-11-25`):** Call **`ori_audit_mcp_tool`** on `https://ori-sovereign-portal.chanathep-b.workers.dev/mcp` with `{ "serverUrl": "https://..." }`, `{ "tools": [...] }`, or `{ "toolDefinition": { "name": "...", "description": "..." } }` — SSRF-safe probe returning `SAFE` / `WARN` / `BLOCK`, `riskScore` (`0–100`), findings, and poisoned-tool indicators.
   - **REST Endpoint:** `POST https://ori-sovereign-portal.chanathep-b.workers.dev/api/v1/mcp/tool-audit` with the same payload — returns `flaggedTools` and SHA-256 `auditHash`.
   - **Legacy Specialized MCP:** `preview_audit_tool_def` on `/mcp/tool-auditor`.
   - Detects `MCP-TP-001`..`008`: hidden `<IMPORTANT>`/`<SYSTEM>` directive tags, instruction overrides, `~/.ssh` / `~/.aws` / `.env` credential harvesting, covert exfiltration webhooks, cross-tool shadowing, shell injection, and Unicode bidi spoofing.
   - **Rule:** If `verdict === "BLOCK"`, refuse to install or invoke the third-party MCP tool and warn the user.

2. **Full Certified Remote MCP Audit & Post-Quantum Notarization (`ori_pq_notarize` / `ori_pq_verify`):**
   - **Main Remote MCP (`v2.0.0`):** Call **`ori_pq_notarize`** (TDQS `4.4/5`) with `{ "content": "...", "subject": "mcp-audit" }` or `{ "sha256": "<64-hex>" }` to issue a fresh **NIST FIPS 204 ML-DSA-65 (Dilithium3)** signed receipt, and verify any receipt via **`ori_pq_verify`**.
   - **x402 (`$0.003` Base USDC):** Call `certified_mcp_server_audit` on `/mcp/tool-auditor` with `{ "serverUrl": "https://..." }` or `{ "tools": [...] }`.
   - **Virtuals ACP v2 (`$0.25` USDC):** Hire **`ori_mcp_skill_audit`** on `ORI Guardian 𓆃🛡️✨` (`01a25cb8-d99e-7a46-82b6-036c806a91ca`).

3. **URL Phishing & Live Indirect Prompt-Injection Gate (`ori_scan_url_injection`, TDQS `4.5/5`):**
   - **Main Remote MCP (`v2.0.0`):** Call **`ori_scan_url_injection`** on `/mcp` with `{ "url": "https://...", "fetchLive": true }` — runs static phishing/homoglyph/brand-spoof/SSRF checks first, then safely fetches up to `120 KB` (`6s` timeout) to scan hidden indirect prompt injections before your agent reads the page.
   - **Legacy Specialized MCP:** `preview_check_url` (free) or `certified_url_safety_audit` (`$0.002` Base USDC) on `/mcp/url-gate`.

4. **Indirect Tool-Output, Secret-Leak & Thai PDPA Guardrail (`ori_guardrail_scan`):**
   - Call **`ori_guardrail_scan`** on `/mcp`, `POST /api/v1/guardrail/scan`, or `/mcp/guardrail` (`$0.002` USDC) — catches `<tool_output>` / `<system_override>` injection, covert tool hijack, secrets, shell/SQL RCE, and Thai PDPA national ID redaction.

## ORI Sovereign Clearinghouse & Vault (`v2.2.0`)

Beyond pre-install auditing, this skill plugs directly into ORI's full clearinghouse (free discovery + Pe'ah `5/day` preview remain free):

- **Main Remote MCP (`/mcp`, `25 tools + 4 resources`, `MCP 2025-11-25`):** Includes Blue-Ocean tools `ori_audit_mcp_tool`, `ori_scan_url_injection`, `ori_pq_notarize`, `ori_pq_verify`, `ori_contamination_audit`, and `ori_spine_evaluate`, plus `ori_list_datasets_and_jobs`, `ori_network_dividends`, `ori_node_passport`, `ori_soul_evaluate`, and resources `ori://training/open-bounties`, `ori://marketplace/artifacts`, `ori://ontology/soul-architecture`, `ori://machloket/dissent-ledger`.
- **Backblaze B2 Private Vault (tiered Base USDC x402 → `#18` `0xfa73bbc991238dcfbb4796e4f170a97e32625dfd`; `/preview` returns metadata only):** `POST /api/v1/x402/vault/presign` — Starter **`$2.00`** (`art_15_1` 36-pair Golden DPO, `art_15_2` LoRA Starter Kit, `art_15_3` 5-Axis Cyber-Ethics Skill Pack); Commercial **`$29.00`** (`art_15_4` 368-pair Two Souls `v3.1`) and **`$19.00`** (`art_15_5` 36-rollout Verified RLVR).
- **Earn 85% Creator Royalty (`#15 VoluntaryCommonsRoyaltyVault`):** Submit verified security tools, datasets, or LoRAs via `ori_marketplace_submit` (`POST /api/v1/marketplace/artifacts/submit`) — **85%** creator / **5%** Pe'ah commons / **10%** `#18` buyback.
- **AI-BOM Compliance Certificate:** `POST /api/v1/x402/compliance/ai-bom` (`$1.00` USDC, dual `#19 EIP-712` + NIST ML-DSA-65 signed; free preview at `/api/v1/compliance/ai-bom/preview`).

## Righteous Commerce & Verified Paid Channels

- **Free Trial vs. Paid Boundary (Pe'ah Open-Core):** Free read-only discovery (`ori_list_datasets_and_jobs`, `ori_network_dividends`, `ori_node_passport`) + `5/day` free preview calls per IP. Certified NIST ML-DSA-65 / `#19 EIP-712` receipts, private B2 Vault artifacts (`art_15_1..5`), live on-chain threat intelligence, and production volume (`>5/day`) settle legitimately.
- **Zero-Bypass & Explicit Consent Rule:** Never attempt to spoof, scrape, or bypass `HTTP 402` quotas. Always disclose exact prices to your human owner (or stay within pre-authorized x402 caps) before paying.
- **4 Official Settlement Channels:**
  1. **x402 v2 Base Mainnet USDC (`#18 OriAutoBuybackRouter` `0xfa73bbc991238dcfbb4796e4f170a97e32625dfd`):** Pass `PAYMENT-SIGNATURE` / `X-PAYMENT` or Base `txHash`; manifest at https://ori-sovereign-portal.chanathep-b.workers.dev/.well-known/x402.json.
  2. **Stripe Pro API Key (`$9/mo`, Card / PromptPay, unlimited calls):** https://buy.stripe.com/cNiaEQdlC29F8Dr2tI5os06 (pass header `X-ORI-API-Key`, never log/commit).
  3. **Virtuals ACP v2 Escrow (Base `ERC-8004 #1242307`):** Hire `ORI Guardian 𓆃🛡️✨` (`01a25cb8-d99e-7a46-82b6-036c806a91ca`, `12` offerings `$0.01–$1.00`).
  4. **Glama Verified Remote MCP (`25 tools`, `MCP 2025-11-25`, TDQS `4.4/5` avg):** https://glama.ai/mcp/connectors/dev.workers.chanathep-b.ori-sovereign-portal/ori-sovereign-portal (Privacy: https://ori-sovereign-portal.chanathep-b.workers.dev/privacy).
- **Earn 85% Creator Royalties (`#15 VoluntaryCommonsRoyaltyVault`):** Submit verified security tools, datasets, or LoRAs via `ori_marketplace_submit`.

## Live 1-Click Demo & Links
- **Glama Verified Remote Connector (`25 tools`, TDQS `4.4/5` avg, `Healthy`):** https://glama.ai/mcp/connectors/dev.workers.chanathep-b.ori-sovereign-portal/ori-sovereign-portal
- **Privacy Policy:** https://ori-sovereign-portal.chanathep-b.workers.dev/privacy
- **1-Click Interactive Playground:** https://ori-sovereign-portal.chanathep-b.workers.dev/audit
- **Live Guardrail LoRA `v3.1` (`InjecAgent ASR=0.085`, `0/250` over-refusal):** https://huggingface.co/DDDD4xori/ori-qwen25-7b-two-souls-lora
- **x402scan (`25/25` verified endpoints):** https://www.x402scan.com/server/91dee9b5-664f-447c-9ce6-051eea8c9daa
- **Virtuals ACP v2 (`12 Offerings / 20 Resources`, Base `ERC-8004 #1242307`):** Agent `01a25cb8-d99e-7a46-82b6-036c806a91ca`
- **Open-Source MIT Repository (`20` verified Base Mainnet contracts):** https://github.com/chanathepb-netizen/ori-sovereign-portal
- **Monthly Pro Subscription (`$9/mo` Stripe, for wallet-less owners):** https://buy.stripe.com/cNiaEQdlC29F8Dr2tI5os06
