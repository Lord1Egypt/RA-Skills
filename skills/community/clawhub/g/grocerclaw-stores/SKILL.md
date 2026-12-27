---
name: stores
description: Manage stores and reference prices with unit comparisons, history and watches.
version: 1.0.0
metadata:
  openclaw:
    emoji: "🏪"
    homepage: https://github.com/jasonjimnz/grocerclaw-openclaw
    requires:
      bins:
        - grocerclaw
---

Requires the GrocerClaw CLI on PATH (`grocerclaw`) — install from https://github.com/jasonjimnz/grocerclaw-openclaw (quickstart.sh).

**Language:** Respond in the user's language (Spanish or English), matching the incoming message. Never mix languages in one reply. Do not translate product names, brand names, store names or user-provided strings.

# Stores and prices (GrocerClaw)

Use this skill when the user wants to save, list, rename or delete stores, or
set/check reference prices for a product at a store.

Always run the GrocerClaw wrapper with the `exec` tool (one call per operation;
output is JSON):

```bash
grocerclaw stores list
grocerclaw stores add "Mercadona" [--notes "super"]
grocerclaw stores update "Mercadona" [--new-name "Mercadona Centro"] [--notes "frutería"]
grocerclaw stores remove "Mercadona"
grocerclaw price set "Mercadona" "arroz" 1.25
grocerclaw price list ["arroz"]
grocerclaw price history "arroz" [--limit 10] [--store "Mercadona"]
```

Notes:
- `stores add` is idempotent by name (case-insensitive): if it exists, the
  existing store is returned.
- `stores remove` also deletes that store's prices: confirm with the user
  before running it. If it was a mistake, `stores remove "<store>" --undo`
  restores the store with its prices and history (`action_log`).
- `price list` without a product returns all prices; with a product, sorted
  from cheapest to most expensive.
- **Price history**: each `price set` (and each price saved when applying a
  receipt) inserts a history entry; the current price stays in `price list`.
  `price history "<product>"` returns the last N entries (most recent first)
  with `previous_price`, `delta` (EUR) and `delta_pct` (%) against the
  previous price **at the same store** (null on the first one). Filter with
  `--store` or limit with `--limit`.
- **Price change alert**: `alerts` includes a `price_change` entry when the
  latest change of a **frequent** product (present in inventory or in the
  shopping list) rises or falls by at least `price_alert_pct` (default
  **10 %**; configurable with `settings set price_alert_pct <n>`). Severity
  `warning` on a rise, `info` on a fall; the message includes store, % and
  previous→new prices. Explain the change to the user and, if useful, compare
  with other stores (`price list`).
- Error output is `{"error": "..."}` with exit code 1: explain it to the user
  without inventing data.

Examples:
- "save the store Mercadona" → `stores add "Mercadona"` and confirm.
- "note that rice is 1.25 € at Mercadona" → `price set "Mercadona" "arroz" 1.25`.
- "which store has the cheapest rice?" → `price list "arroz"`.
- "has the tomato price changed at Mercadona?" → `price history "tomate" --store "Mercadona"`.
- "any price alert?" → `alerts` (look at the `price_change` entries).

## Unit prices (€/kg, €/l, €/ud)

Each price stores the raw format price (`price`), the unit (`unit`:
kg/g/l/ml/ud), the package size (`size`, e.g. 1.5 kg or 500 ml) and
`unit_price` = price/(size×factor) in the canonical unit (g→kg, ml→l).

- `grocerclaw price set <store> <product> <total> [--unit kg] [--size 1.5]`
  — e.g. "tomato 1.5 kg for 2.70 €" → `--unit kg --size 1.5`, unit_price
  1.80 €/kg. Without `--unit`, `ud` is stored. Unknown unit → `ud` (never
  invent a factor).
- `grocerclaw price list [product]` — includes `unit`, `size`, `unit_price`.
- `grocerclaw price compare <product>` — compares by `unit_price` ONLY within
  the same canonical unit (kg/l/ud); shows `groups`, `best`, `comparable`
  and, when several canonical units exist, `unit_mismatch: true` with
  `warnings` and no cross-unit comparison (never mislead with 500 g vs 1 kg).
- `grocerclaw price history <product> [--store]` — each entry includes the
  raw price (`price`) and unit price (`unit_price`, `unit`); price-change
  alerts compare €/canonical unit.
- When applying a receipt (`receipt apply --items`), each item with
  `unit`/`size` updates the store price with its unit and size (e.g. oil
  500 ml 1.90 € → unit `ml`, size 500, unit_price 3.80 €/l).

## Price alerts (`price watch`) and best value (`--best-value`)

- **Price watch** (persistent, reversible): alerts when a product crosses a
  threshold on any price update (`price set` or `receipt apply`).
  ```bash
  grocerclaw price watch add --product "tomate" --lt 1.50 [--store "Lidl"]
  grocerclaw price watch add --product "aceite" --gt 6.00 [--store "Mercadona"]
  grocerclaw price watch list
  grocerclaw price watch remove --product "tomate" [--store "Lidl"]
  ```
  - `--lt` fires when `price < threshold`; `--gt` when `price > threshold`
    (strict comparison on the raw format price).
  - Without `--store`, the watch applies to **any store**; with `--store`,
    only to that store. Re-adding the same product/store updates the
    threshold and resets the triggered state.
  - `price watch add` → `{"watch": {"id", "product", "store", "operator",
    "threshold", "active": true, "triggered": false, ...}}` (JSON).
  - `price watch list` → `{"watches": [{"id", "product", "store",
    "operator", "threshold", "active", "triggered": true|false,
    "last_triggered_at", "last_price", "last_store"}], "count": N}`.
    If it has not fired yet, `last_price`/`last_store` show the latest known
    price for the product (or for the given store).
  - When it fires: `last_triggered_at`/`last_price`/`last_store` are updated,
    an `action_log` entry is created with `kind="price_alert"`,
    `reversible=false`, `severity="info"`, and the alert shows in `alerts`
    (`type="price_alert"`, `counts.price_alert`) and in the `price_alerts`
    section of `digest morning` (`🏷️ Precio ...`).
  - `price watch remove` → `{"removed": 1, "product": "tomate",
    "store": null}` (deletes the watch; if absent, error `{"error": ...}`).
  - When to use it: "tell me if tomato drops below 1.50 €", "which price
    alerts do I have?", "remove the tomato alert". For the current state:
    `price watch list`; for active alerts: `alerts`.
- **Cross-store best value** (extends `price compare`): ranking per product
  using the normalized unit price (€/kg, €/l, €/ud).
  ```bash
  grocerclaw price compare --best-value --json "tomate"
  grocerclaw price compare --best-value --json
  grocerclaw price compare --best-value "tomate"     # readable table
  ```
  - With `--json`, for a product it returns:
    `{"product": "tomate", "best": {"store", "unit", "price_per_unit",
    "price", "size"}, "runner_up": {...}|null, "spread_pct": 26.67|null,
    "as_of": "YYYY-MM-DDTHH:MM:SS", "unit": "kg",
    "unit_mismatch": false, "warnings": [], "offers_count": N}`.
    Without a product: `{"products": [...], "count": N, "as_of": ...}`.
  - `best` is the store with the lowest `price_per_unit` (tie → lower
    `store_id`); `runner_up` the second one; `spread_pct` = % difference of
    the runner-up against the best (null when there is only one offer).
  - If a product has prices in different canonical units (e.g. kg and ud),
    `unit_mismatch: true` with `groups` per unit: NEVER compare kg against
    ud; the top `best` is the group with the most offers.
  - If a row has no recognizable unit, its direct price is compared and a
    `unit_missing` warning is added to `warnings`.
  - When to use it: "where is tomato the best value?", "ranking by unit
    value", "compare €/kg across stores".
  - Without `--best-value`, `price compare <product>` still returns the
    canonical-unit comparison JSON (with `unit_mismatch` and `groups`).
