---
name: allswap-swap-validator
description: Non-custodial cross-chain swap Partner API v2 & multichain address/memo validation skill for AI agents via AllSwap.
---

# AllSwap Cross-Chain Swap & Address Validator

Use this skill when an AI agent needs to validate cryptocurrency deposit addresses, check mandatory destination tags/memos, or integrate non-custodial cross-chain swaps via the AllSwap Partner API v2.

## Documentation & Tools
- **Official API & Integration Docs**: https://allswap.io/docs
- **OpenAPI 3.1 Specification**: https://allswap.io/docs/partner-v2.openapi.json
- **Live Multichain Address Validator**: https://allswap.io/tools/address-validator
- **Open-Source Validator Package (MIT)**: https://github.com/1138014573/multichain-memo-address-validator

## Core Capabilities
1. **Address & Memo Pre-Flight Validation**: Validate formats and checksums (`EIP-55`, `Bech32/Bech32m`, `Base58Check`, `CRC16`) across BTC, ETH, SOL, XRP, XLM, TON, EOS, ATOM, TRX, and 40+ networks before submitting swap quotes or orders.
2. **Partner API v2 Workflow**:
   - `GET /v2/assets` — Discover supported assets and networks
   - `POST /v2/quote-previews` — Preview swap rates and fees
   - `POST /v2/quotes` — Request an executable swap quote
   - `POST /v2/orders` — Create a non-custodial swap order from a `READY` quote
   - `GET /v2/orders/{orderId}` — Poll live settlement status
