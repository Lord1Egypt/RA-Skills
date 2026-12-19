---
id: hk-supermarket-shopping
name: HK Supermarket Shopping
description: Daily price comparison for Hong Kong supermarkets using the Consumer Council's Online Price Watch. Compares product codes across retailers and reports offers, pack sizes, and unit prices.
version: 1.3.0
author: Steven Ho
license: MIT
tags:
  - shopping
  - hong-kong
  - price-comparison
  - consumer
  - multilingual
source: https://github.com/StevenHo1394/openclaw/tree/main/skills/hk-supermarket-shopping

tools:
  - name: price_lookup
    description: Query and compare Hong Kong supermarket prices by product. Supports English, Traditional Chinese, locale selection, retailer filters, result limits, and optional budgets.
    parameters:
      type: object
      properties:
        query:
          type: string
          description: Product name, brand, or category. Max 200 characters.
          maxLength: 200
        locale:
          type: string
          enum: ["zh-HK", "en"]
        limit:
          type: integer
          minimum: 1
          maximum: 20
          default: 5
        retailers:
          type: array
          items:
            type: string
        budget:
          type: number
          minimum: 0
      required: [query]
    returns:
      type: object
      description: Structured JSON containing status, displayText, data date, stale and partial-data flags, and ranked products.

requirements:
  - command: python3
    description: Python 3.8+ runtime, standard library only

capabilities:
  offline_after_initial: true
  auto_refresh: daily
  multilingual: true
  secure: true

example_queries:
  - "Chicken eggs"
  - "Compare Coke Zero prices"
  - "雞蛋邊度最平？"
  - "橄欖油邊間超市平啲？"
  - "Which store has the cheapest 1L fresh milk?"

dependencies: []
conflicts: []
priority: 100
enabled: true
---

# HK Supermarket Shopping (v1.3.0)

Use the Consumer Council's daily Open Price Watch datasets for Hong Kong. Prices are not real-time. The skill compares rows by product code and retailer, searches English and Traditional Chinese fields, and does not substitute a different product silently.

## Agent instructions

- Call `price_lookup` for product-price questions.
- Quote `dataDate` with any quoted price.
- If `stale` is true, say the fallback may be out of date.
- If `partialData` is true, say that bilingual coverage is incomplete.
- If `status` is `AMBIGUOUS_QUERY`, ask for a brand, size, or category or present its candidates.
- If `status` is `NOT_FOUND`, do not invent a result.
- Never invent a price, offer, pack size, unit price, or retailer.
- The `$` values are Hong Kong dollars.

## Output statuses

- `OK`
- `AMBIGUOUS_QUERY`
- `NOT_FOUND`
- `INVALID_INPUT`
- `UPSTREAM_UNAVAILABLE`
- `DATA_INVALID`

`AMBIGUOUS_QUERY`, `NOT_FOUND`, and `OK` exit with status 0. Invalid input, upstream failures, and invalid data exit non-zero.

When usable data comes from one language or a stale fallback, the result includes `partialData`, `stale`, and a machine-readable `warnings` array. Never claim missing translations or failed refreshes as successful complete data.

Ranking is deterministic: exact name, brand plus product tokens, all product tokens, brand, Category 3, Category 2, Category 1, partial tokens, then known-false-positive penalties. Tie-breakers are score, cheapest shelf price, product code, and retailer code.

## Parameters

```bash
python3 supermarket.py 雞蛋
python3 supermarket.py Coke Zero
python3 supermarket.py --locale zh-HK --limit 5 橄欖油
python3 supermarket.py --store WELLCOME,PARKNSHOP --budget 100 牛奶
```

- `locale`: `zh-HK` or `en`; otherwise detected from the query.
- `limit`: 1–20, default 5.
- `retailers` / `--store`: supported retailer codes.
- `budget` / `--budget`: optional HKD amount. It is not used by default.

## Cache behaviour

The skill refreshes when the cached snapshot predates the current date in Asia/Hong_Kong or is older than 24 hours. It reuses and validates a last-good cache otherwise. After a failed refresh, it suppresses retries for 60 minutes and uses the existing cache as stale. Set `HK_SUPERMARKET_CACHE_DIR` to override the cache directory.

## Covered retailers

PARKNSHOP, WELLCOME, JASONS, AEON, WATSONS, MANNINGS, LUNGFUNG, DCHFOOD, and SASA. Jasons, Watsons, Mannings, and Sa Sa in particular illustrate that the source includes personal-care and cosmetics retailers.

## Data source

The Consumer Council's daily Online Price Watch:

- English: `https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch_en.csv`
- Traditional Chinese: `https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch_zh-Hant.csv`
