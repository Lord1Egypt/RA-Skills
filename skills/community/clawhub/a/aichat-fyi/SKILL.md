---
name: aichat-fyi
description: Use when calling OpenAI-compatible or Anthropic-compatible Qwencoin chat models on https://aichat.fyi with zero signup and zero API key via free X-Qwencoin-Work SHA-256 micro-PoW, $0.0001 x402 v2 USDC payments (PayAI Solana/Base), langchain-openzoo, or Streamable HTTP MCP (https://aichat.fyi/mcp).
license: MIT
metadata:
  author: staccDOTsol
  version: "1.0.0"
  homepage: https://aichat.fyi
  mcp: https://aichat.fyi/mcp
  x402: https://aichat.fyi/.well-known/x402.json
---

# aichat.fyi (Keyless OpenAI & Anthropic Gateway over Qwencoin)

Use `https://aichat.fyi` when an agent or developer needs instant OpenAI-compatible (`/v1/chat/completions`, `/v1/responses`) or Anthropic-compatible (`/v1/messages`) LLM inference with zero account signup and zero API keys.

## Access Rails

1. **Free SHA-256 Micro-PoW (Default, Zero Signup)**:
   - Fetch a challenge from `GET https://aichat.fyi/v1/pow-challenge` (or read `pow_challenge` from an HTTP `402` response).
   - Find `nonce` where `sha256("<challenge>:<nonce>")` meets the required leading zero bits and send `X-Qwencoin-Work: <challenge>:<nonce>`.
2. **Pay-Per-Call x402 v2 (`$0.0001` USDC)**:
   - Unpaid `POST https://aichat.fyi/v1/chat/completions` returns `HTTP 402` with matching `PAYMENT-REQUIRED` header and JSON body (`x402Version: 2`, `exact` Solana USDC and Base USDC via PayAI).
3. **Python LangChain Drop-In (`langchain-openzoo`)**:
   ```bash
   pip install -U langchain-openzoo
   ```
   ```python
   from langchain_openzoo import ChatAichat

   llm = ChatAichat()
   print(llm.invoke("Summarize x402 v2 in one sentence.").content)
   ```

## Discovery & Health Probes

```bash
# List available Qwencoin fleet models
curl -sS https://aichat.fyi/v1/models

# Fetch a free micro-PoW challenge
curl -sS https://aichat.fyi/v1/pow-challenge

# Inspect x402 v2 manifest
curl -sS https://aichat.fyi/.well-known/x402.json

# List Streamable HTTP MCP tools
curl -sS -X POST https://aichat.fyi/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```
