---
name: skverity-agent-payment-firewall
description: "1-call pre-payment compliance check across 9 blockchains: TRON, Solana (SPL USDC/USDT & Token-2022 PYUSD), Ethereum, Base, BNB, Arbitrum, Polygon, OP Mainnet & Avalanche (SKVerity v3.9.0). Evaluates contract/ATA freeze, USDt0 isBlocked, Pending MultiSig, 26,342+ OFAC/CSL entries, ERC-8004 identity & D1 supplier continuity."
---

# SKVerity 9-Chain Pre-Payment Compliance Firewall (`v3.9.0`)

Use this reference when a user or treasury workflow requests a pre-payment risk check on a recipient wallet across **TRON (`T...`), Solana (Base58 wallet or ATA), Ethereum L1, Base, BNB Chain, Arbitrum One, Polygon PoS, OP Mainnet, Avalanche C-Chain, Stellar, or XRPL**.

## Chain-by-Chain Playbook & Supported Interfaces
- **Full Chain-by-Chain Agent Playbook (contracts, selectors & Solana ATA rules):** `https://api.skdatalabs.com/llms-full.txt`
- **Machine-Readable Contract Matrix:** `https://api.skdatalabs.com/v1/kyb/supported-chains`
- **Streamable HTTP Remote MCP (`36` tools):** `https://api.skdatalabs.com/mcp` -> tool `run_agent_payment_firewall`
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@1.9.0"]`
- **REST Endpoint (`$0.16` x402 across Base, BNB, Arbitrum, Polygon, Avalanche, OP Mainnet, Solana, Stellar; `?sample=1` free preview):**
  - TRON: `GET https://api.skdatalabs.com/v1/kyb/payment-firewall?wallet=TZ2ueDzhLTuYEBceS9QpSYTXJicFMBWh4P&chain=tron&token=USDT&sample=1`
  - Solana: `GET https://api.skdatalabs.com/v1/kyb/payment-firewall?wallet=2wKupLR9q6wXYppw8Gr2NvWxKBUqm4PPJKkQfoxHDBg4&chain=solana&token=USDC&sample=1`
  - Arbitrum / Polygon / OP Mainnet `USD₮0` (or `chains=all_evm` 7-chain sweep): `GET https://api.skdatalabs.com/v1/kyb/payment-firewall?wallet=0xFDdE13D4E1503aB8b559681509F9Ab3Cf5F1cF6A&chain=optimism&token=USDT0&chains=all_evm&sample=1`

## Address Disambiguation & Key Output Fields
- **Disambiguation Rule:** `T...` routes to `tron` and 32-byte Base58 routes to `solana` automatically; for `0x...` EVM wallets, specify `chain` (`ethereum`, `base`, `bsc`, `arbitrum`, `polygon`, `optimism`, `avalanche`) or `chains=all_evm`.
- `firewallDecision`: `ALLOW_PAYMENT` | `HOLD_FOR_HUMAN_REVIEW` | `BLOCK_PAYMENT` + `evidenceReceiptId`.
- **Omnichain `USD₮0` & Deprecated Bridged Guard:** Uses `isBlocked(address)` (`0xfbac3951`) on Arbitrum, Polygon, OP Mainnet & Avalanche, and flags deprecated bridged `USDC.e` or legacy Optimism `USDT` (`0x94b0...8e58`) as `HOLD_FOR_HUMAN_REVIEW`.

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json` and Chain Playbook at `https://api.skdatalabs.com/llms-full.txt`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or private keys.
- **Human Authorization Boundary:** Unauthenticated queries support `?sample=1` (`$0.00` read-only schema preview); authenticated or paid `x402` requests run only when explicitly configured and authorized by the user.
