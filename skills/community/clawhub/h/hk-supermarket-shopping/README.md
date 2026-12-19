# HK Supermarket Shopping Skill (v1.3.0)

Compares Hong Kong supermarket prices using the Consumer Council's daily Online Price Watch. It searches Traditional Chinese and English, groups rows by product code, and compares retailer prices for the same product.

## Usage

```bash
python3 supermarket.py 雞蛋
python3 supermarket.py Coke Zero
python3 supermarket.py --locale zh-HK --limit 5 橄欖油
python3 supermarket.py --store WELLCOME,PARKNSHOP --budget 100 牛奶
```

Natural-language examples:

- 「雞蛋邊度最平？」
- 「橄欖油邊間超市平啲？」
- “Compare Coke Zero prices”
- “Which store has the cheapest 1L fresh milk?”

## Output

The CLI prints one structured JSON object with `status`, `displayText`, `dataDate`, `fetchedAt`, `stale`, `partialData`, and `results`. The same JSON fields are returned for tool-style calls.

The default result does not calculate the quantity for a fixed $100 budget. Supply `budget` or `--budget` to calculate it.

## Data and cache

- Source: Consumer Council Online Price Watch, updated daily.
- Languages: English and Traditional Chinese.
- Refresh: once per Hong Kong calendar day.
- Cache: last-good bilingual CSV files with atomic replacement.
- Stale data: marked with `stale: true`.
- Partial data and refresh failures: exposed through `partialData` and `warnings`.
- Retry suppression: 60 minutes after a failed refresh.
- Override cache: set `HK_SUPERMARKET_CACHE_DIR`.

This is not real-time stock or shelf-price information.

## Covered retailers

PARKNSHOP, WELLCOME, JASONS, AEON, WATSONS, MANNINGS, LUNGFUNG, DCHFOOD, and SASA.

## Offline tests

```bash
python3 -m unittest -v test_supermarket.py
```

## GitHub

Source: https://github.com/StevenHo1394/openclaw/tree/main/skills/hk-supermarket-shopping

## Version history

### v1.3.0

- Added Traditional Chinese dataset search and locale display.
- Added product-code grouping and retailer price comparison.
- Added ranked search and ambiguity handling.
- Added offers, conservative unit-price parsing, and optional budget calculations.
- Added structured statuses, stale-data reporting, and safer caching.

Last live-verified: 2026-12-16.
