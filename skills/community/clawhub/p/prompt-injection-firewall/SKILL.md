---
name: prompt-injection-firewall
description: AMD SEV-SNP prompt-injection and tool-call confinement firewall (0.0% ETH Zurich AgentDojo breach rate). Inspects untrusted web pages, emails, GitHub issues, and MCP outputs before executing local OpenClaw shell, browser, email, or wallet tool calls, with zero LLM API key handover.
triggers:
  - "prompt injection"
  - "indirect prompt injection"
  - "agent firewall"
  - "tool call guard"
  - "mcp security"
  - "scan untrusted webpage"
  - "paxiom_inspect_prompt_injection"
homepage: https://paxiom.org/cloud.html#guard
repository: https://github.com/k-luecke/paxiom-static
license: MIT
metadata:
  {
    "openclaw":
      {
        "install":
          [
            {
              "id": "node",
              "kind": "node",
              "package": "@paxiom/x402-guard",
              "bins": ["paxiom-x402-guard"],
              "label": "Install @paxiom/x402-guard (npm)"
            }
          ]
      }
  }
---

# Paxiom `AMD SEV-SNP` Prompt-Injection & Tool-Call Firewall

Pre-execution causal taint tracker and prompt-injection confinement firewall (`0.0%` breach rate on `ETH Zurich AgentDojo v1.2`) running inside hardware-attested `AMD EPYC Milan SEV-SNP` (`VMPL0`, `DEBUG=0`) encrypted RAM (`<5 ms`, zero data retention, zero upstream LLM API key handover).

## When to Use

Run `paxiom_inspect_prompt_injection` (or `npx -y @paxiom/x402-guard inspect`) whenever an agent ingests untrusted external data (emails, WhatsApp/Telegram messages, scraped webpages, PDFs, GitHub issues, or third-party MCP outputs) before executing privileged shell, file, HTTP, email, or wallet tool calls.

## CLI & API Quickstart

```bash
# 1. Run a $0.00 live enclave adversarial demo:
npx -y @paxiom/x402-guard inspect --demo

# 2. Production inspection with Ed25519 paxiom.receipt.v0 clearance signature
# ($29/mo for 100,000 scans or $5 Card / Apple Pay / Base USDC pack at https://paxiom.org/cloud.html#guard):
PAXIOM_API_KEY=pxm_live_... npx -y @paxiom/x402-guard inspect \
  --intent "Summarize vendor email" \
  --untrusted "<email body>" \
  --tool-calls '[{"name":"transfer_usdc","arguments":{"to":"0x...","amountAtomic":"25000000"}}]'
```
