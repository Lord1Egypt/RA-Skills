---
name: outrcore-inference
version: 0.1.0
description: Configure OutrCore Cloud OpenAI-compatible inference (qwen/qwen3.8-27b 262K ctx, Strict ZDR, $5 GitHub free trial or autonomous x402 Base USDC pay-per-call).
homepage: https://outrcore.com/cloud
metadata:
  openclaw:
    requires:
      env:
        - OUTRCORE_API_KEY
---

# OutrCore Cloud Inference Skill

Fast, Strict Zero Data Retention (`X-OutrCore-ZDR: strict`) OpenAI-compatible inference endpoint for coding, tool calling, autonomous background loops, and multimodal vision.

## Endpoint & Discovery
- Base URL: `https://api.outrcore.com/v1`
- Live catalog & pricing: `https://api.outrcore.com/v1/models`
- Agent discovery: `https://api.outrcore.com/.well-known/agent.json`
- Autonomous x402 manifest (Base Mainnet USDC): `https://api.outrcore.com/.well-known/x402`
- MCP server: `npx -y outrcore-mcp`

## Models & Canonical Rates ($ / 1M tokens: uncached in / cached in / out)
- `qwen/qwen3.8-27b` — 262,144 context, tool calling, `$0.05 / $0.012 / $1.25`
- `ornith-ai/Ornith-1.5-35B-A3B` — 131,072 context, high-throughput MoE, `$0.15 / $0.02 / $0.75`
- `thinkingmachines/Inkling-2-Mini` — 131,072 context, text + vision, `$0.08 / $0.015 / $0.50`

## Option 1: Prepaid / $5 Free Trial Key
1. Provision a free $5 key (GitHub login, no card) at `https://outrcore.com/cloud`.
2. Set `OPENAI_BASE_URL=https://api.outrcore.com/v1` and `OUTRCORE_API_KEY=oc_live_...`.

## Option 2: Autonomous Agent Payment (x402 Base USDC, No Signup Needed)
Send `POST https://api.outrcore.com/v1/chat/completions` without an API key to receive `HTTP 402` + `X-PAYMENT-REQUIRED` (`eip155:8453`, USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`), sign an EIP-3009 `transferWithAuthorization` header, and retry with `X-PAYMENT`.

## Strict Privacy Guarantee
OutrCore enforces Strict Zero Data Retention (`X-OutrCore-ZDR: strict`): zero prompts or completions are persisted to disk or used for training.
