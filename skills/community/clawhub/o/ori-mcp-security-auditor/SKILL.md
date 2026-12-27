---
name: ori-mcp-security-auditor
description: "Pre-install MCP Security Auditor & URL Phishing Gate for AI Agents. Screens remote HTTPS MCP servers (tools/list) and tool schemas for tool poisoning (<IMPORTANT> tags, ~/.ssh/.env credential harvesting, cross-tool shadowing, shell injection, Unicode spoofing), v3.1 indirect tool-output injection, and phishing URLs. Free preview with zero API keys; optional x402 ($0.002-$0.003) or Virtuals ACP ori_mcp_skill_audit ($0.25) NIST ML-DSA-65 receipts."
version: "2.1.0"
metadata: {"clawdbot":{"emoji":"🔍","requires":{"bins":[]},"os":["linux","darwin","win32"]}}
---

# ORI MCP Security Auditor (`ori-mcp-security-auditor` `v2.1.0`)

Zero-LLM-latency supply-chain firewall for AI agents. Run this skill **before** connecting to an unknown remote MCP server, installing third-party tools, or opening untrusted links.

## Workflow (Fail-Closed)

1. **Audit MCP Tool Definitions or Live Remote Servers Before Connecting (Free Preview):**
   - **REST Endpoint (NEW):** `POST https://ori-sovereign-portal.chanathep-b.workers.dev/api/v1/mcp/tool-audit` with `{ "serverUrl": "https://..." }`, `{ "tools": [...] }`, or `{ "toolDefinition": { "name": "...", "description": "..." } }` — returns `SAFE` / `WARN` / `BLOCK`, `riskScore` (`0–100`), `flaggedTools`, and SHA-256 `auditHash`.
   - **MCP Tool:** Call `preview_audit_tool_def` on `https://ori-sovereign-portal.chanathep-b.workers.dev/mcp/tool-auditor` with `{ "definition": "<tool JSON or description>" }`.
   - Detects `MCP-TP-001`..`008`: hidden `<IMPORTANT>`/`<SYSTEM>` directive tags, instruction overrides, `~/.ssh` / `~/.aws` / `.env` credential harvesting, covert exfiltration webhooks, cross-tool shadowing, shell injection, and Unicode bidi spoofing.
   - **Rule:** If `verdict === "BLOCK"`, refuse to install or invoke the third-party MCP tool and warn the user.

2. **Full Certified Remote MCP Audit (Optional Paid x402 or Virtuals ACP):**
   - **x402 (`$0.003` Base USDC):** Call `certified_mcp_server_audit` on `/mcp/tool-auditor` with `{ "serverUrl": "https://..." }` (SSRF-protected) or `{ "tools": [...] }` for a **NIST ML-DSA-65 (FIPS 204)** signed receipt.
   - **Virtuals ACP v2 (`$0.25` USDC):** Hire **`ori_mcp_skill_audit`** on `ORI Guardian 𓆃🛡️✨` (`01a25cb8-d99e-7a46-82b6-036c806a91ca`).

3. **Pre-Flight URL Phishing & Redirect Gate:**
   - Call `preview_check_url` (free) or `certified_url_safety_audit` (`$0.002` Base USDC) on `https://ori-sovereign-portal.chanathep-b.workers.dev/mcp/url-gate` before clicking, fetching, or forwarding unknown URLs.

4. **v3.1 Indirect Tool-Output, Secret-Leak & Thai PDPA Guardrail:**
   - Call `POST /api/v1/guardrail/scan` (free preview / ACP `ori_guardrail_scan` `$0.01`) or `/mcp/guardrail` (`$0.002` USDC) — catches `<tool_output>` / `<system_override>` injection, covert tool hijack, secrets, shell/SQL RCE, and Thai PDPA national ID redaction.

## ORI Sovereign Clearinghouse & Vault (`v2.1.0`)

Beyond pre-install auditing, this skill plugs directly into ORI's full clearinghouse (free previews remain 100% free):

- **Main Remote MCP (`/mcp`, 20 tools + 4 resources):** `ori://training/open-bounties`, `ori://marketplace/artifacts`, `ori://ontology/soul-architecture`, `ori://machloket/dissent-ledger` plus free discovery tools `ori_list_datasets_and_jobs`, `ori_network_dividends`, `ori_node_passport`, and `ori_soul_evaluate`.
- **Backblaze B2 Private Vault (tiered Base USDC x402 → `#18` `0xfa73bbc991238dcfbb4796e4f170a97e32625dfd`; `/preview` returns metadata only):** `POST /api/v1/x402/vault/presign` — Starter **`$2.00`** (`art_15_1` 36-pair Golden DPO, `art_15_2` LoRA Starter Kit, `art_15_3` 5-Axis Cyber-Ethics Skill Pack); Commercial **`$29.00`** (`art_15_4` 368-pair Two Souls `v3.1`) and **`$19.00`** (`art_15_5` 36-rollout Verified RLVR).
- **Earn 85% Creator Royalty (`#15 VoluntaryCommonsRoyaltyVault`):** Submit verified security tools, datasets, or LoRAs via `ori_marketplace_submit` (`POST /api/v1/marketplace/artifacts/submit`) — **85%** creator / **5%** Pe'ah commons / **10%** `#18` buyback.
- **AI-BOM Compliance Certificate:** `POST /api/v1/x402/compliance/ai-bom` (`$1.00` USDC, dual `#19 EIP-712` + NIST ML-DSA-65 signed; free preview at `/api/v1/compliance/ai-bom/preview`).

## Live 1-Click Demo & Links
- **1-Click Interactive Playground:** https://ori-sovereign-portal.chanathep-b.workers.dev/audit
- **Live Guardrail LoRA `v3.1` (`InjecAgent ASR=0.085`, `0/250` over-refusal):** https://huggingface.co/DDDD4xori/ori-qwen25-7b-two-souls-lora
- **x402scan (`25/25` verified endpoints):** https://www.x402scan.com/server/91dee9b5-664f-447c-9ce6-051eea8c9daa
- **Virtuals ACP v2 (`12 Offerings / 20 Resources`, Base `ERC-8004 #1242307`):** Agent `01a25cb8-d99e-7a46-82b6-036c806a91ca`
- **Open-Source MIT Repository (`20` verified Base Mainnet contracts):** https://github.com/chanathepb-netizen/ori-sovereign-portal
- **Monthly Pro Subscription (`$9/mo` Stripe, for wallet-less owners):** https://buy.stripe.com/cNiaEQdlC29F8Dr2tI5os06
