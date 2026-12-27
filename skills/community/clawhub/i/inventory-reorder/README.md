# inventory-reorder

Turn sales history and current stock counts into a reorder plan - per-SKU
velocity, safety stock, reorder point, order quantity, urgency, ABC class,
a supplier-grouped purchase list, and a dead-stock cash report.

Free, local, no API key. Standard library only, offline.

## Why this exists

A small product business loses money two ways: the shelf empties on the
products that sell, and cash sits buried in the products that do not.
IHL Group's 2026 Inventory Distortion Study puts the worldwide cost of
out-of-stocks and overstocks at about $1.7 trillion a year, about 6.2% of
global retail sales, with out-of-stocks at 65.6% of that cost. This skill
does the arithmetic a shop owner cannot do by gut: from the two exports
the shop already has, it says what to order, how much, how urgently, and
where the cash is buried.

## Quick start

```bash
python3 scripts/inventory_reorder.py --sales samples/cornermart-sales.csv \
  --stock samples/cornermart-stock.csv --out-dir /tmp/plan
```

Two outputs land in the output directory:

- `reorder-plan.md` - the human report
- `reorder-plan.csv` - the supplier-grouped purchase list

## Inputs

`sales.csv`: `sku, date, units` with `date` as YYYY-MM-DD. One row per SKU
per day; several rows for the same SKU and day are summed.

`stock.csv`: `sku, on_hand, unit_cost, supplier, lead_time_days, moq,
case_pack`. `moq` and `case_pack` are optional and default to 1.

## How the numbers work

- Velocity = total units sold / days in the sales window.
- Safety stock = Z x daily standard deviation x square root of lead time
  (default 95% service, Z 1.65). With under 7 days of history it is
  (max daily - mean daily) x lead time, labelled ROUGH.
- Reorder point = velocity x lead time + safety stock.
- Order quantity = velocity x (review cycle + lead time) - on hand +
  safety stock, rounded up to the case-pack multiple, at least the MOQ,
  never negative.
- URGENT when days of supply <= lead time. ORDER NOW when on hand <=
  reorder point. Otherwise OK.
- ABC by revenue: A = top 80% cumulative, B = next 15%, C = the rest.
- DEAD: no sale in 90+ days with stock on hand, or never sold.
- OVERSTOCK: class C with over 90 days of supply.
- NEW: first sale inside the last 7 days, and only when the sales window
  is at least 7 days. Judgment only; the plan orders nothing for these.

Full guide: `docs/reorder-guide.md`.

## What the samples show

CornerMart (14 days, 9 SKUs): 1 URGENT, 2 ORDER NOW, 4 OK, 1 DEAD, 1
NEW. Order total 340.00. Dead cash 135.00 in old headphones. Overstock
cash 300.00 in phone stands with 150 days of supply.

BikeParts (5 days, 5 SKUs): 2 URGENT, 2 OK, 1 DEAD, with rough safety
stocks because the history is under 7 days. Order total 270.00.

## The lane, stated honestly

The lane is NOT empty. GitHub has 12 prompt-only SKILL.md files for
inventory reorder (checked 2026-11-12 by repo search and code search);
the closest is OneWave-AI's `inventory-reorder-planner`, which does the
same job with LLM judgment, and Agensi lists an $11 framework skill,
Inventory Supply Chain Risk Analyst. This skill is different in one way:
deterministic, tested Python code instead of LLM judgment - the same
numbers in, the same plan out, every time - free and local. No script-based,
tested reorder skill exists on either side. Full evidence:
`docs/evidence.md`.

## Limits

- Velocity comes from sales alone, so a stockout inside the window makes
  velocity read low. The report says so; the skill never invents a
  correction.
- One lead time per SKU, no lead-time variability input, no seasonality
  model in v0.1.0.
- No ERP or API integration, no live stock sync. The skill prepares the
  plan; a human places the order.

## Files

- `scripts/inventory_reorder.py` - the CLI (stdlib only)
- `tests/test_inventory_reorder.py` - the test suite
- `config/reorder-defaults.json` - policy defaults and the Z table
- `config/fixtures.json` - hand-computed expectations for both samples
- `samples/` - CornerMart and BikeParts inputs and outputs
- `docs/reorder-guide.md` - how to run it, inputs, formulas, edge cases
- `docs/evidence.md` - demand sources and the full lane check

## License

MIT. Copyright (c) 2026 Naz Neural Labs.
