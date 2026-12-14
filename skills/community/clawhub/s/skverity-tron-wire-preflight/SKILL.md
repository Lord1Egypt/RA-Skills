---
name: skverity-tron-wire-preflight
description: "Read-only 9-chain stablecoin wire-preflight across TRON (TRC-20 USDT), Solana (SPL USDC/USDT & Token-2022 PYUSD), Ethereum, Base, BNB, Arbitrum, Polygon, OP Mainnet & Avalanche (SKVerity v3.9.0). Checks live contract/ATA freeze, USDt0 isBlocked, deprecated USDC.e traps, Pending MultiSig, 26,342+ OFAC/CSL & D1 continuity."
---

# SKVerity 9-Chain Stablecoin Wire-Preflight (`v3.9.0`)

Use this reference to inspect stablecoin recipient addresses across **TRON, Solana, Ethereum L1, Base, BNB Smart Chain, Arbitrum One, Polygon PoS, OP Mainnet, Avalanche C-Chain, Stellar, or XRPL** prior to user-approved settlement.

## Supported Interfaces
- **Full Chain-by-Chain Playbook:** `https://api.skdatalabs.com/llms-full.txt`
- **Streamable HTTP Remote MCP:** `https://api.skdatalabs.com/mcp` -> tool `preflight_tron_evm_stablecoin_wire`
- **Version-Pinned Stdio MCP Config:** `"command": "npx", "args": ["skdatalabs-b2b-mcp@1.9.0"]`
- **REST Endpoint (`$0.14` x402 / 1 API credit; `?sample=1` free read-only preview):**
  `GET https://api.skdatalabs.com/v1/kyb/wire-preflight?wallet=0xFDdE13D4E1503aB8b559681509F9Ab3Cf5F1cF6A&chain=arbitrum&token=USDT0&chains=all_evm&sample=1`
- **Batch CSV Review on Apify Store (`v1.3` — 9 Chains):** `https://apify.com/skdatalabs/tron-usdt-freeze-wire-preflight-kyb`

## Key `v3.9.0` Multi-Chain Verification Guarantees
1. **Solana SPL & Token-2022:** Inspects Associated Token Account `state === "frozen"` for `USDC` (`EPjFW...`), `USDT` (`Es9vM...`), and Token-2022 `PYUSD` (`2b1kV...` w/ `PermanentDelegate`), supporting both Owner Wallets and direct ATA addresses.
2. **Omnichain `USD₮0` (`isBlocked` `0xfbac3951`) & Deprecated Asset Guard:** Accurately verifies `USD₮0` on Arbitrum, Polygon & OP Mainnet (where legacy `isBlackListed` reverts) and warns on deprecated `USDC.e` or legacy Optimism `USDT`.
3. **TRON `CRITICAL_BLACKHOLE_TRAP` & Strict `checksCoverage`:** Catches frozen TRC-20 recipients that still accept incoming funds, and downgrades unreachable RPCs to `REVIEW` (never false `PASS`).

## Security & Permission Scope
- **Verified HTTPS Endpoint:** Communicates over HTTPS with `https://api.skdatalabs.com` (OpenAPI 3.1 schema at `https://api.skdatalabs.com/openapi.json` and Chain Playbook at `https://api.skdatalabs.com/llms-full.txt`).
- **Local Environment Isolation:** Does not execute local shell scripts, install unpinned packages, modify local files, or read local credentials, cookies, or private keys.
- **Human Authorization Boundary:** Unauthenticated queries support `?sample=1` (`$0.00` read-only schema preview); authenticated or paid `x402` requests run only when explicitly configured and authorized by the user.
