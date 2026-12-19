---
name: amazon-price-compare
description: "Compare the Buy Box price, list price, rating, and New or Used seller offers for a product in the Amazon shopping app, with optional country geo-routing."
capabilities: [read]
keywords: [amazon, price, comparison, buy-box, offers, ecommerce, geo-routing]
platform: [android, ios]
---

# Amazon price compare

Search the Amazon mobile app for a product and extract the Buy Box price, list price, star rating, review count, and top New and Used seller offers in structured JSON. Optionally switch the phone's exit country through Lusor Internet before opening Amazon to check regional pricing.

## Capabilities and pause gates

- **Capabilities:** `read` (shopping flow is read-only)
- **Optional phone network change:** When `LUSOR_EXIT_COUNTRY` is set, the runner calls `setInternetLocation` on the target phone before opening Amazon to set the phone's exit country for regional pricing. Leave `LUSOR_EXIT_COUNTRY` unset to keep the phone's current network unchanged.
- **Pause gate:** Read-only shopping flow. Never adds items to the cart, taps Buy Now, or starts checkout unless explicitly asked.

## Inputs

| Environment variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `LUSOR_API_KEY` | Yes | | Lusor API key from the workspace sidebar |
| `LUSOR_DEVICE_ID` | No | First connected phone | Target phone id |
| `PRODUCT_QUERY` | No | `Sony WH-1000XM5` | Product search query |
| `LUSOR_EXIT_COUNTRY` | No | Current phone network | Optional 2-letter ISO country code (for example `us`, `gb`, `de`) applied via `setInternetLocation` |
| `MAX_CREDITS` | No | `250` | Credit cap passed to `lusor.agent()` |

## Run it

```bash
npm install
LUSOR_API_KEY="lusor_..." PRODUCT_QUERY="Sony WH-1000XM5" npm start
```

Check pricing from another country:

```bash
LUSOR_API_KEY="lusor_..." LUSOR_EXIT_COUNTRY="gb" PRODUCT_QUERY="Sony WH-1000XM5" npm start
```

Typecheck the runner:

```bash
npm run typecheck
```

## Output

The runner validates and prints JSON matching [`output.schema.json`](output.schema.json). See [`sample-output.json`](sample-output.json) for a verified real-phone run on Sony WH-1000XM5 (`$248.00` Buy Box, `$399.99` list price, `4.2` stars, `20518` ratings, and 4 New and Used offers starting at `$199.95`).

## Do not buy or order unless explicitly asked

- Never tap Add to Cart, Buy Now, or Checkout during a price comparison run unless explicitly asked.
- If Amazon prompts to sign in or join Prime, dismiss the sheet and continue reading product and offer prices.
