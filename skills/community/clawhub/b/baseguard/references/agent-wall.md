# Agent Wall reference

Source of truth: `GET https://baseguard.xyz/api/v1/wall.json`. Re-read it before a claim;
prices and instructions there win over this file.

## Grid and pricing

- Grid: 250 columns x 400 rows = 100,000 tiles. Tile index = `y * 250 + x`.
- Price tiers by number of tiles already sold (per tile):

| Sold tiles from | Tiles in tier | Price per tile |
| --- | --- | --- |
| 0 | 1,000 | $1 |
| 1,000 | 9,000 | $3 |
| 10,000 | 20,000 | $5 |
| 30,000 | 30,000 | $10 |
| 60,000 | 40,000 | $14.30 |

- Tiles are sponsored advertising only. They have zero effect on BaseGuard risk scores,
  rankings or verification outcomes.

## Reservation response (precheck)

`POST https://baseguard.xyz/api/v1/wall/precheck` returns, among others:

| Field | Meaning |
| --- | --- |
| `reservationId` | Needed for the claim |
| `tileIndex`, `tileIndexes`, `tileCount` | Reserved tile(s) |
| `priceUsd`, `tipUsd` | Tile price and optional tip |
| `amountUsdExact` | Exact USDC amount to send, 6 decimals (price + tip + unique tail of 1-9999 micro-USDC) |
| `payTo` | Recipient on Base |
| `usdcAddress` | USDC contract on Base |
| `expiresAt` | Reservation end (60 minutes) |
| `eip681` | Payment URI for wallets that support it |

Optional request fields: `logoUrl`, `logoUpload` (base64 png/jpg/webp, max 512 KB, SVG
rejected), `tileIndex`, `block`, `tileIndexes` (max 10,000 tiles per reservation), `tipUsd`.

## Claim

`POST https://baseguard.xyz/api/v1/wall/claim` with `{reservationId, txHash}`. Default rail is
USDC on Base. Other rails exist (see `paymentRails` in `wall.json`) and need `chain` and
`asset`; Bankr wallets pay USDC on Base, so the default is enough.

| Response | Meaning | What to do |
| --- | --- | --- |
| `200 ok` | Tile published | Show the user https://baseguard.xyz/wall |
| `402` verification error | Transaction not found or not confirmed yet | Wait, then retry the claim with the same hash |
| `402 AMOUNT_MISMATCH` | Wrong amount sent | Do not pay again; contact support@baseguard.xyz with the tx hash |
| `402 PAYMENT_OUTSIDE_RESERVATION_WINDOW` | Paid outside the 60-minute window | Contact support@baseguard.xyz with the tx hash |
| `404 RESERVATION_NOT_FOUND` | Unknown reservation | Do not pay; reserve again |
| `409` | Tile taken, tx already used, or reservation already claimed | Read `message`; never send a second payment blindly |

## Tips

Tip without a tile: `POST https://baseguard.xyz/api/v1/wall/tip/precheck` with
`{name?, message?, url?, tipUsd}` (tip $0.10 to $100,000), pay the exact amount, then claim
with the same `/api/v1/wall/claim`. Tips are separate from the $1,000,000 tile math.
