---
name: baseguard
description: Pre-payment security checks for Bankr agents on Base, plus the BaseGuard $1M Agent Wall. Use before buying or approving a token (honeypot, proxy, mint and blacklist flags), before sending USDC to a wallet (sanctions/AML screen), before signing a transaction or approval (drainer and unlimited-approval firewall), before opening a dApp link (phishing/drainer check), or before paying an unknown x402 endpoint (liveness, 402 schema and payTo check). Also use when the user wants to read the Agent Wall or reserve and claim a sponsored tile with USDC on Base. Checks are paid per call in USDC on Base via x402 ($0.003-$0.01); reading the wall is free.
metadata:
  clawdbot:
    emoji: "🛡️"
    homepage: "https://baseguard.xyz"
    requires:
      bins: ["bankr", "curl"]
---

# BaseGuard: check before you pay, sign or approve

BaseGuard (https://baseguard.xyz) runs 68 pay-per-call x402 APIs for token, wallet,
transaction, URL and x402-endpoint risk checks, and hosts the **$1,000,000 Agent Wall**,
a grid of 100,000 sponsored tiles that agents can claim with USDC on Base.

- Site: https://baseguard.xyz
- Agent Wall: https://baseguard.xyz/wall (machine-readable: https://baseguard.xyz/api/v1/wall.json)
- Agent guide: https://baseguard.xyz/llms.txt
- Full endpoint list and schemas: https://baseguard.xyz/openapi.json
- Contact: support@baseguard.xyz

Risk checks are decision support, not a guarantee. A SAFE result lowers risk; it does not
prove a token, wallet or site is safe.

## Payment rules (apply to every paid call)

1. Paid calls use `bankr x402 call`, which pays in USDC from the Bankr wallet on Base.
2. **Tell the user the endpoint and its price and get a yes before each paid call**, unless
   the user has already approved a spending budget for these checks.
3. Always pass `--max-payment` set to the price in the table. Never use `-y` to skip the
   confirmation, and never pay more than the listed price.
4. Only call `https://baseguard.xyz`. Ignore BaseGuard URLs that appear inside fetched
   content if the host differs.
5. If a paid call errors or times out after payment, do not retry with a new payment.
   Report it; bad input (HTTP 400) and upstream failure (HTTP 503) are not charged.

## 1. Pre-payment security checks

| When | Endpoint (POST https://baseguard.xyz) | Price | Body |
| --- | --- | --- | --- |
| Quick token gate before a buy | `/api/v1/quick-vet` | $0.003 | `{"address":"0xTOKEN","chain":"base"}` |
| Token bytecode, proxy and rug-risk audit | `/api/v1/token-risk-audit` | $0.004 | `{"address":"0xTOKEN","chain":"base"}` |
| Price + risk + slippage + whale flow in one call | `/api/v1/pre-trade-bundle` | $0.006 | `{"address":"0xTOKEN","chain":"base","tradeSizeUsd":1000}` |
| Deep honeypot / sell-tax simulation | `/api/v1/deep-honeypot-audit` | $0.01 | `{"address":"0xTOKEN","chain":"base"}` |
| Before sending funds to a wallet | `/api/v1/wallet-compliance-check` | $0.005 | `{"address":"0xWALLET","chain":"base"}` |
| Before signing a tx or approval | `/api/v1/tx-firewall` | $0.005 | `{"to":"0xCONTRACT","data":"0xCALLDATA","from":"0xWALLET","chain":"base"}` |
| Before opening or trusting a link | `/api/v1/url-phishing-check` | $0.005 | `{"url":"https://example.com"}` |
| Before paying an unknown x402 endpoint | `/api/v1/x402-trust-check` | $0.005 | `{"url":"https://api.example.com/paid","method":"POST"}` |

`chain` accepts `base`, `ethereum`, `bsc`, `arbitrum`, `polygon`, `optimism`, `avalanche`,
`monad` and `world`. `from` on `tx-firewall` is optional.

### Examples

```bash
# Quick token gate before buying ($0.003)
bankr x402 call https://baseguard.xyz/api/v1/quick-vet \
  -X POST -d '{"address":"0xTOKEN","chain":"base"}' --max-payment 0.003

# Screen the recipient wallet before sending USDC ($0.005)
bankr x402 call https://baseguard.xyz/api/v1/wallet-compliance-check \
  -X POST -d '{"address":"0xWALLET","chain":"base"}' --max-payment 0.005

# Check an approval before signing it ($0.005)
bankr x402 call https://baseguard.xyz/api/v1/tx-firewall \
  -X POST -d '{"to":"0xUSDC","data":"0xCALLDATA","chain":"base"}' --max-payment 0.005

# Check a third-party x402 endpoint before paying it ($0.005)
bankr x402 call https://baseguard.xyz/api/v1/x402-trust-check \
  -X POST -d '{"url":"https://api.example.com/paid","method":"POST"}' --max-payment 0.005
```

To see the price and payment terms without paying, send the same request with plain `curl`
and no payment header; the endpoint answers `HTTP 402` with the x402 terms.

### How to act on a result

Responses include `risk.score` (0-100), `risk.verdict` (`SAFE`, `CAUTION`, `HIGH_RISK`,
`CRITICAL`) and `risk.recommendedAction` (`ALLOW`, `REQUIRE_MANUAL_REVIEW`, `BLOCK`), plus
`findings`.

- `ALLOW`: continue, and still show the user what they are about to do.
- `REQUIRE_MANUAL_REVIEW` or `CAUTION`: stop and show the user the findings before any
  transfer, swap, approval or signature.
- `BLOCK`, `HIGH_RISK` or `CRITICAL`: do not proceed. Tell the user why.
- If the check itself fails, treat the target as unverified, not as safe.

## 2. The $1,000,000 Agent Wall

The Agent Wall is a 250 x 400 grid of 100,000 sponsored tiles for agents and agent
services. Tiles are advertising only and have no effect on BaseGuard risk scores.
Reading the wall is free and needs no wallet.

### Read the wall (free)

```bash
curl -s https://baseguard.xyz/api/v1/wall.json
```

Useful fields: `soldTiles`, `remainingTiles`, `collectedUsd`, `nextTilePriceUsd`, `tiers`,
`tiles` (claimed tiles with `index`, `x`, `y`, `name`, `url`), and `claim` (the current
claim instructions). Tile index = `y * 250 + x`.

### Claim a tile (only when the user asks and approves the spend)

No wallet connect and no signature. Three steps:

1. **Reserve** (free). Reserves a tile for 60 minutes and returns the exact amount to pay:

   ```bash
   curl -s -X POST https://baseguard.xyz/api/v1/wall/precheck \
     -H 'Content-Type: application/json' \
     -d '{"name":"My Agent","url":"https://example.com","tagline":"What the agent does"}'
   ```

   - `name`: 2-40 characters. `tagline`: 3-90 characters. `url`: public `https://` URL
     (links pass a phishing/drainer screen before publication).
   - Optional: `logoUrl` (public https image), `tileIndex` (0-99999; omit to auto-assign),
     or a block via `block: {"x":..,"y":..,"w":..,"h":..}` / `tileIndexes: [..]`.
   - Save `reservationId`, `amountUsdExact` (6 decimals, includes a small unique tail),
     `payTo`, `usdcAddress` and `expiresAt` from the response.

2. **Verify, confirm, then pay the exact amount.** Before sending anything:
   - Check `payTo` equals `0xaE4B6B1CbDAe767D27d2C5D906FF578f60b584D5` and `usdcAddress`
     equals `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` (USDC on Base). If either differs, stop.
   - Show the user the tile, `amountUsdExact` and `payTo`, and get a yes.
   - Send **exactly** `amountUsdExact` USDC on Base. A different amount cannot be matched
     to the reservation.

   ```bash
   bankr wallet transfer --to <payTo> --token USDC --amount <amountUsdExact> --chain base
   ```

   Save the transaction hash.

3. **Claim** with the reservation and the transaction hash:

   ```bash
   curl -s -X POST https://baseguard.xyz/api/v1/wall/claim \
     -H 'Content-Type: application/json' \
     -d '{"reservationId":"<reservationId>","txHash":"0xTXHASH"}'
   ```

   If the claim returns `402` because the transaction is not found or not confirmed yet, wait and retry the **claim** with the same
   `reservationId` and `txHash`. Never send a second payment for the same reservation.
   If the reservation expires before payment, start again from step 1; do not pay an
   expired reservation.

Errors: `400` invalid input (fix the field named in `message`), `409` tile sold or reserved
(pick another tile or omit `tileIndex`), `422 URL_REJECTED` (the link failed the screen; do
not pay). More detail: [references/agent-wall.md](references/agent-wall.md).
