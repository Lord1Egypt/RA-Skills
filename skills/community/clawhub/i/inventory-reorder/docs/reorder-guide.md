# Reorder guide

## Running it

```bash
python3 scripts/inventory_reorder.py --sales sales.csv --stock stock.csv \
  --out-dir ./plan
```

The two outputs are `reorder-plan.md` (the human report) and
`reorder-plan.csv` (the purchase list, grouped by supplier).

Useful flags, all optional:

- `--config config/reorder-defaults.json` - load policy from a file
- `--service 98` - service level: 90, 95, 98 or 99 (default 95)
- `--review-cycle 14` - days between orders (default 7)
- `--dead-days 60` - days with no sale before a SKU is DEAD (default 90)
- `--overstock-days 60` - days of supply above which a class C SKU is
  overstock (default 90)

## Preparing the inputs

### sales.csv

Export daily sales per SKU from the POS, Shopify, marketplace, or
spreadsheet. Columns: `sku, date, units`.

- `date` is YYYY-MM-DD. A bad date stops the run and names the row.
- Several rows for the same SKU and day are summed, so a split export
  still works.
- Days with no sale need no row; they count as zero.
- The window is the earliest to the latest date in the file. Export at
  least 7 days for a real safety stock; under 7 days the safety stock is
  a rough estimate and the report labels it.

### stock.csv

The current stock count. Columns: `sku, on_hand, unit_cost, supplier,
lead_time_days, moq, case_pack`.

- `moq` (minimum order quantity) and `case_pack` (units per supplier
  pack) are optional and default to 1.
- `supplier` can be blank; it becomes `Unassigned`.
- `lead_time_days` is the supplier's delivery time in days, at least 1.
- `on_hand` and `unit_cost` cannot be negative.

## Reading the report

The verdict line gives the counts first: URGENT, ORDER NOW, OK, DEAD,
NEW, overstock, the order total, and the cash tied up in dead stock and
overstock.

The purchase list is grouped by supplier so one purchase order goes to
each supplier. Only URGENT and ORDER NOW SKUs appear, with a quantity
already rounded to case packs and at least the MOQ.

The per-SKU table shows every input to the math: velocity, sigma (daily
standard deviation), lead time, safety stock, reorder point, on hand,
days of supply, quantity, status. If a number looks wrong, the owner can
check it against the export in seconds.

Dead stock lists the cash tied up and the exit per item: bundle with a
winner, discount, donate, or return to supplier. Overstock lists class C
SKUs with over 90 days of supply. New SKUs are listed separately with no
computed order.

## The formulas

- Velocity d = total units sold / days in the window.
- Safety stock = Z x sigma_daily x sqrt(lead time). Z: 90% 1.28,
  95% 1.65, 98% 2.05, 99% 2.33.
- With under 7 days of history: safety stock = (max daily - mean daily)
  x lead time, labelled ROUGH.
- Reorder point = d x lead time + safety stock.
- Order quantity = d x (review cycle + lead time) - on hand + safety
  stock, rounded up to the case pack, at least the MOQ, never negative.
  Computed only for SKUs at or below their reorder point.
- Days of supply = on hand / velocity.
- ABC by revenue (units sold x unit cost), cumulative: A to 80%, B to
  95%, C the rest.

## Why there is no EOQ

Economic order quantity needs an ordering cost per order and a holding
cost per unit per year. Small shops do not have those numbers, so any EOQ
would be built on invented inputs. The review-cycle rule (cover the days
until the next order plus the lead time) is the honest default, and the
report shows the inputs so the owner can sanity-check them.

## Edge cases

- A SKU in sales but missing from stock is reported as a warning and
  skipped. A plan without an on-hand count would be a guess.
- A SKU in stock but never in sales is DEAD with "never sold", not
  dropped silently.
- A SKU whose velocity is zero cannot have days of supply; it goes
  through the DEAD or OVERSTOCK path, never a crash.
- A negative number, a zero lead time, a zero MOQ or case pack, or a
  duplicate SKU row in stock.csv stops the run with a clear error naming
  the file and line.
- The input files are never written to. The outputs go to `--out-dir`.

## Cadence

Re-run weekly or per supplier order cycle. Each run compares the last
cycle's recommendation with what actually sold; if the plan kept missing,
the window is too short or the lead time in the stock file is wrong.
Fix the inputs, not the math.
