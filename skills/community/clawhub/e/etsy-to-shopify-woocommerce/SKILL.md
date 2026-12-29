---
name: etsy-to-shopify-woocommerce
description: Convert Etsy listings or a Shopify product export into import-ready Shopify and WooCommerce product CSVs with variants, images, tags and SKUs, and a report of what to check before going live.
summary: "Etsy to Shopify converter: turn your Etsy listings download (or a Shopify export) into import-ready Shopify and WooCommerce product CSVs with variants, images, tags and SKUs."
version: "1.0.1"
license: MIT
tags: ["ecommerce", "small-business", "file-conversion", "data", "shopify", "productivity"]
keywords: ["etsy to shopify", "etsy to woocommerce", "move etsy shop to shopify", "etsy listings csv", "shopify product csv", "woocommerce product csv import", "shopify to woocommerce", "etsy export", "shopify import products", "product csv converter"]
use_cases:
  - "Move my Etsy listings to Shopify"
  - "Import my Etsy shop into WooCommerce"
  - "Turn EtsyListingsDownload.csv into a Shopify product CSV"
  - "Move products from Shopify to WooCommerce"
  - "Check my product CSV before importing it"
---

# Etsy to Shopify and WooCommerce product CSV converter

Moving a shop off Etsy means rebuilding the listings CSV by hand: Etsy puts images in ten columns and every
variation's values in one cell, while Shopify wants one row per variant and image, and WooCommerce wants a parent row
plus a row per variation. This skill does that, offline with the standard library.

- **Reads**: Etsy's listings download (`EtsyListingsDownload.csv`: TITLE, DESCRIPTION, PRICE, CURRENCY_CODE,
  QUANTITY, TAGS, MATERIALS, IMAGE1-10, VARIATION 1-2, SKU) and Shopify product exports (current or older headers),
  so it also moves a Shopify store to WooCommerce.
- **Writes**: `shopify-products.csv` (Shopify's current product template: URL handle, options, one row per variant
  and per extra image, image positions and alt text), `woocommerce-products.csv` (WooCommerce's built-in importer:
  simple and variable products, variation rows linked by parent SKU, attributes, images, tags) and `report.md`.
  A variable product's parent SKU is the listing's own SKU, or its URL handle when it has none (Shopify products
  never do), so it never repeats a variation's SKU. Simple products without a SKU keep it blank.
- **Does for you**: plain-text descriptions become HTML paragraphs; HTML-encoded text in Etsy's file (`&#39;`,
  `&quot;`) is decoded; every combination of Etsy variations becomes a variant with its own SKU (listing SKU plus the
  option values, with `-2`, `-3` added if two would match); handles are plain ASCII (`creme-brulee-candle`) and
  unique; materials go into the description (or tags with `--materials-as-tags`); products import as **drafts** unless `--status active`.
- **Checks**: missing titles, prices or images, titles over Shopify's 255 characters, more than 3 options, SKUs used
  more than once anywhere in the file, and listings priced in a different currency from the new store.
- **Digital downloads**: listings whose title, tags or description say "digital download", "instant download",
  "printable", "PDF" or "SVG" (or Shopify products with Requires shipping FALSE) are set up with no shipping and no
  stock tracking (WooCommerce: virtual and downloadable). Etsy's file has no digital flag, so this is a guess: fix it
  with `--digital "Title or SKU"` / `--physical "Title or SKU"`. The files themselves must be attached in the new store.

## Steps

1. **Get the file.** Etsy: Shop Manager, Settings, Options, **Download Data**, "Currently for Sale Listings",
   **Download CSV**. Shopify: Products, **Export**, all products, CSV for Excel or spreadsheets.
   (`references/migrating.md` has details and the import steps.)
2. **Convert.**
   `python scripts/store_convert.py EtsyListingsDownload.csv --out store --vendor "Shop name" --currency USD`
   - One store only: `--to shopify` or `--to woocommerce`. Product type or category: `--type "Ceramics"`.
   - Digital listings guessed wrong: `--digital "Recipe cards"` or `--physical "Sticker sheet"` (repeatable).
   - Variant stock: Etsy's download has none per variant, so each variant gets the listing's quantity; use
     `--stock zero` to start them at 0 instead.
3. **Go through `report.md` with them**, especially "Problems", "Digital downloads" and "Check these variants": Etsy gives no price, stock or SKU per
   variant, so variants that cost more (a large size) must be fixed after import.
4. **Import.** Shopify: Products, Import, choose `shopify-products.csv`. WooCommerce: Products, Import, choose
   `woocommerce-products.csv`, keep the suggested column mapping. Check a few products, then publish.

## Rules

- Never invent prices, stock, weights or SKUs that aren't in the file; the report lists what's missing.
- Don't convert currencies. If the new store uses another currency, say so and leave the repricing to them.
- Import as drafts first unless they ask otherwise, so nothing sells at a wrong price or stock level.
- Images are linked to their current addresses; import before closing the old shop or deleting its listings.

## Files

- `scripts/store_convert.py`: the command; Shopify and WooCommerce writers, checks and report.
- `scripts/store_read.py`: reads Etsy and Shopify product CSVs into one product model.
- `references/migrating.md`: downloading from Etsy and Shopify, importing, and what a CSV can't carry.
- `examples/small_shop/`: an invented Etsy download and the Shopify file made from it.

## Works well with

Other skills by the same author, on Agensi:
- **PayPal, Stripe and Shopify Payouts to Xero and QuickBooks**: bookkeeping for the new store's payouts.
- **Bank Statement Converter: CSV, Excel, OFX, QIF, CAMT, MT940**: the bank side of the same books.
