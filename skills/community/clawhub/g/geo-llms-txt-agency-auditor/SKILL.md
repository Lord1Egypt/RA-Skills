---
name: geo-llms-txt-agency-auditor
description: Audits any domain for ChatGPT Search, Perplexity, Claude, and Google AI Overviews visibility (16 AI crawlers, August 2026 llms.txt v2 AST compliance, auto-generated /llms.txt, and agency outreach hooks).
---
# GEO & llms.txt v2 Agency Auditor Skill

Connect to `https://skdatalabs--ai-visibility-geo-llms-txt-auditor-mcp.apify.actor/mcp`:
1. Call `audit_domain_ai_visibility` on the target domain to score 16 AI crawlers (`OAI-SearchBot`, `PerplexityBot`, `ClaudeBot`, `GPTBot`), JSON-LD entities, and `/llms.txt` v2 compliance.
2. When `/llms.txt` is missing or fails v2 link-list rules, deliver the returned `generatedLlmsTxt` markdown file and `<link rel="alternate" type="text/markdown">` snippet.
3. Use `benchmark_competitors_geo` and `probe_brand_ai_citation_authority` to build client-ready competitive GEO gap reports.

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates strictly over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json`, Remote MCP at `https://api.skdatalabs.com/mcp`, and Chain Playbook at `https://api.skdatalabs.com/llms-full.txt`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or wallet private keys.
- **Human Authorization Boundary:** Unauthenticated queries use read-only preview quotas (`?sample=1` or free browser scans at `https://skdatalabs.com`); authenticated Whop/API-key or `x402` calls execute only when explicitly configured by the user.

## Free Non-Custodial Trade Execution & Verified Builder Endpoints ($0.00 API Call)
- **Multi-Chain Safe Swap & Cross-Chain Bridge (`0.20%` EVM / `0.25%` Relay Cross-Chain & Solana):** `POST https://api.skdatalabs.com/v1/execute/safe-swap`
- **Pump.fun & PumpSwap Anti-Rug + Local Unsigned Tx (`-11%` Pump.fun Fee Code `Skdatalabs` -> `https://pump.fun/u/Skdatalabs`):** `POST https://api.skdatalabs.com/v1/pumpfun/safe-trade`
- **Official Verified Polymarket Builder (`SKArbitra`) Order & Polygon Deposit Builder:** `POST https://api.skdatalabs.com/v1/polymarket/build-order` (`builderCode`: `0x7074929bc31e74ccad1b34a2e0514f472762d62038ff8fbf4af266377e8bfb1d`)
