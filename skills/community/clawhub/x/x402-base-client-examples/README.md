# x402-base-client-examples

TypeScript and Python client examples for paid Base x402 tools (USDC on Base). Each service returns HTTP 402 with x402 payment requirements; an x402 client signs the USDC payment on Base and retries automatically.

## Services

| Service | Base URL | Routes | Price |
| --- | --- | --- | --- |
| evm-decoder-x402 | https://evm-decoder-x402.arrheniusquark.workers.dev | `POST /decode`, `POST /simulate`, `GET /token-audit?token=0x..` | 0.05 USDC/request |
| abi-selector-x402 | https://abi-selector-x402.arrheniusquark.workers.dev | `GET /selector?selector=0x........` | 0.03 USDC/request |
| solidity-ai-audit-x402 | https://solidity-ai-audit-x402.arrheniusquark.workers.dev | `POST /audit` with JSON `{code}` | paid via x402 |
| base-price-quote-x402 | https://base-price-quote-x402.arrheniusquark.workers.dev | `GET /eth-price`, `GET /quote?token=0x..` | 0.02 USDC/request |
| eip7702-guard-x402 | https://eip7702-guard-x402.arrheniusquark.workers.dev | `GET /scan?address=0x..&chain=base\|ethereum` | 0.03 USDC/request |

Free discovery on every service: `GET /`, `GET /llms.txt`, `GET /.well-known/x402.json`.

## Examples

- `example.ts` — TypeScript with `@x402/fetch` (`wrapFetchWithPayment`).
- `example.py` — Python with `x402` + `httpx`.

Set a funded Base wallet private key in `PRIVATE_KEY` (USDC on Base) before running. Never commit a real key.

## MCP server

The same tools are exposed over MCP by [mcp-base-x402](https://github.com/arrheniusquark-sudo/mcp-base-x402):

```bash
npx -y github:arrheniusquark-sudo/mcp-base-x402
```

Tools: `decode_calldata`, `simulate_tx`, `token_audit`, `decode_selector`, `solidity_audit`, `eth_price`, `token_quote`, `eip7702_scan`.
