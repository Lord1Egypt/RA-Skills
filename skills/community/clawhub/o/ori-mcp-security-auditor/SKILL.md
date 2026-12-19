---
name: ori-mcp-security-auditor
description: "Pre-install MCP Security Auditor & URL Phishing Gate for AI Agents. Automatically screens third-party MCP tool definitions for tool poisoning (<IMPORTANT> tags, ~/.ssh/.env credential harvesting, cross-tool shadowing, shell injection, Unicode spoofing) and inspects untrusted URLs before connecting or fetching. Free preview with zero API keys; optional x402 Base USDC ($0.002-$0.003) NIST ML-DSA-65 receipts."
version: "1.0.0"
metadata: {"clawdbot":{"emoji":"🔍","requires":{"bins":[]},"os":["linux","darwin","win32"]}}
---

# ORI MCP Security Auditor (`ori-mcp-security-auditor`)

Zero-LLM-latency supply-chain firewall for AI agents. Run this skill **before** connecting to an unknown remote MCP server, installing third-party tools, or opening untrusted links.

## Workflow (Fail-Closed)

1. **Audit MCP Tool Definitions Before Connecting (Free Preview):**
   - Call `preview_audit_tool_def` on `https://ori-sovereign-portal.chanathep-b.workers.dev/mcp/tool-auditor` with `{ "definition": "<tool JSON or description>" }`.
   - Detects `MCP-TP-001`..`008`: hidden `<IMPORTANT>`/`<SYSTEM>` directive tags, instruction overrides, `~/.ssh` / `~/.aws` / `.env` credential harvesting, covert exfiltration webhooks, cross-tool shadowing, shell injection, and Unicode bidi spoofing.
   - **Rule:** If `verdict === "BLOCK"`, refuse to install or invoke the third-party MCP tool and warn the user.

2. **Full Remote MCP Server Audit (Optional Paid x402 · `$0.003` Base USDC):**
   - Call `certified_mcp_server_audit` on `/mcp/tool-auditor` with `{ "serverUrl": "https://..." }` (SSRF-protected) or `{ "tools": [...] }` to inspect every tool and receive a **NIST ML-DSA-65 (FIPS 204)** signed receipt.

3. **Pre-Flight URL Phishing & Redirect Gate:**
   - Call `preview_check_url` (free) or `certified_url_safety_audit` (`$0.002` Base USDC) on `https://ori-sovereign-portal.chanathep-b.workers.dev/mcp/url-gate` before clicking, fetching, or forwarding unknown URLs.

4. **Prompt-Injection & Secret-Leak Guardrail:**
   - Call `scan_prompt_injection`, `scan_secret_leaks`, `scan_code_safety` (free) or `certified_guardrail_scan` (`$0.002` Base USDC) on `https://ori-sovereign-portal.chanathep-b.workers.dev/mcp/guardrail`.

## Live 1-Click Demo & Links
- **1-Click Interactive Playground:** https://ori-sovereign-portal.chanathep-b.workers.dev/audit
- **Open-Source MIT Repository:** https://github.com/chanathepb-netizen/ori-sovereign-portal
- **Monthly Pro Subscription (`$9/mo` Stripe):** https://buy.stripe.com/cNiaEQdlC29F8Dr2tI5os06
