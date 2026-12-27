---
name: x402-base-tools
description: Paid Base/EVM x402 tools for AI agents - decode calldata, simulate transactions, audit tokens and Solidity code, decode selectors, live ETH price and DEX quotes, and EIP-7702 delegation scans. Pay per request in USDC on Base via x402.
---

# x402 Base Tools

Use these pay-per-request HTTP APIs (USDC on Base, x402 protocol). Free discovery: `GET /`, `/llms.txt`, `/.well-known/x402.json` on each service. Paid routes return HTTP 402 with x402 requirements; use an x402 client (see `example.ts` / `example.py` in this repo) with a funded Base wallet.

- Decode calldata / simulate tx / token audit (0.05 USDC): `POST https://evm-decoder-x402.arrheniusquark.workers.dev/decode`, `POST /simulate`, `GET /token-audit?token=0x..`
- Decode 4-byte selector (0.03 USDC): `GET https://abi-selector-x402.arrheniusquark.workers.dev/selector?selector=0x........`
- Solidity audit: `POST https://solidity-ai-audit-x402.arrheniusquark.workers.dev/audit` with JSON `{code}`
- ETH price / token quote (0.02 USDC): `GET https://base-price-quote-x402.arrheniusquark.workers.dev/eth-price`, `GET /quote?token=0x..`
- EIP-7702 scan (0.03 USDC): `GET https://eip7702-guard-x402.arrheniusquark.workers.dev/scan?address=0x..&chain=base`

MCP server with the same tools: https://github.com/arrheniusquark-sudo/mcp-base-x402
