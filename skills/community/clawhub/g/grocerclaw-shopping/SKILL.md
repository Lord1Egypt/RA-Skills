---
name: shopping
description: Manage the shopping list, smart plans, multi-store visits and purchase insights.
version: 1.0.0
metadata:
  openclaw:
    emoji: "🛒"
    homepage: https://github.com/jasonjimnz/grocerclaw-openclaw
    requires:
      bins:
        - grocerclaw
---

Requires the GrocerClaw CLI on PATH (`grocerclaw`) — install from https://github.com/jasonjimnz/grocerclaw-openclaw (quickstart.sh).

**Language:** Respond in the user's language (Spanish or English), matching the incoming message. Never mix languages in one reply. Do not translate product names, brand names, store names or user-provided strings.

# Shopping list and trips (GrocerClaw)

Use this skill when the user adds products to the shopping list, asks to see
or clear it, or says they finished shopping at a store.

Run with `exec` (JSON output):

```bash
grocerclaw cart add "tomate" --qty 2 --unit kg --price 1.60 --store "Mercadona" --purpose "ensalada"
grocerclaw cart list
grocerclaw cart clear
grocerclaw trip finish --store "Mercadona" --category alimentacion
grocerclaw trip list
grocerclaw trip show <id>
```

Notes:
- `cart add` accumulates quantities if the product is already on the list;
  only pass `--price`/`--store`/`--unit` if the user mentions them (do not
  invent them).
- `--price` is the price **per unit** (€/kg, €/ud…). The CLI computes
  `line_total` and the list total.
- `trip finish` (equivalent to "I finished shopping at X"): converts the list
  into a trip, records the expense (source `cart`), adds quantities to
  inventory and empties the list. If no store is given, it uses the most
  frequent store on the list. If the list is empty it returns
  `{"status": "empty", ...}`.
- `cart clear` is destructive: confirm with the user before running it. If
  the user changes their mind, `cart clear --undo` restores the last cleared
  list (snapshot in `action_log`; returns `restored_items`).
- After `trip finish`, report the total, store and products added to inventory
  with the figures from the JSON.

Examples:
- "add 2 kg of tomato at 1.60 € and rice at 1.20 €" → two `cart add`.
- "I finished shopping at Mercadona" → `trip finish --store "Mercadona"`.

## Multi-store: plan the shopping and compare prices

- "Where is tomato cheapest?" → `grocerclaw price compare tomate`. Returns a
  table per store with `unit_price` (€/kg, €/l, €/ud), `best`,
  `delta_vs_best` / `delta_pct_vs_best` and, if price history exists,
  `previous_price`, `previous_unit_price`, `delta_vs_previous` /
  `delta_pct_vs_previous`. Answer with the best store and the alternatives
  (if `unit_mismatch`, warn they are not comparable).
- "Prepare the shopping" / "which store should I buy each thing at?" →
  `grocerclaw cart plan`:
  - Per item: `best_store` (lowest `unit_price` in the same canonical unit;
    tie → saved store first), `best`, `other_prices` and `line_total`; no
    registered price → `best_store: null`, `reason`.
  - `by_store`: subtotals and item count per store; global `total`.
  - "buy everything at Lidl" → `grocerclaw cart plan --store Lidl` (forces
    all lines to Lidl; if there is no price there it says so with `reason`).
- "Create the shopping trips from the plan" →
  `grocerclaw trip create --from cart --plan`: **one trip per store**
  (`best_store`), with its own total and expense; unpriced items go to an
  extra `store: null` trip so they are not lost; updates inventory and empties
  the cart. Without `--plan`, `trip create --from cart` equals `trip finish`.
- Answer with the store per item, per-store subtotals and the total; show
  `other_prices` only when they add information (e.g. "1.90 at Mercadona,
  1.50 at Alcampo"). Do not force a single store unless the user asks.

## Multi-store WITHOUT tracking (planning only; no GPS)

- "I'm going to Lidl, then Mercadona and Alcampo" / "plan the shopping
  route" → run with `exec`:
```bash
grocerclaw cart plan --visit-order Lidl,Mercadona,Alcampo --json
grocerclaw trip plan --visit-order Lidl,Mercadona,Alcampo --json
```
- `cart plan --visit-order a,b,c`: manual store order (stores not listed go
  afterwards by descending subtotal); returns `by_store` in that order with
  subtotals, `items_count`, global total, `order_source` (`manual` or
  `subtotal` when no order is given → descending subtotal) and per-store
  `flyer_deals` when there are active flyers (flyer price applied when
  cheaper; `availability_note` = availability not verified in store).
- `trip plan`: **READ-ONLY** visit plan
  `{stores:[{store, items, subtotal, visit_no}], total, order_source}`; it
  creates no trips, does not empty the cart, does not touch inventory/expenses.
- **NEVER** GPS, coordinates, addresses, time/distance estimates, routes or
  real visit tracking: those fields or columns do not exist. Planning only:
  what to buy at each store and in which order (manual or subtotal). To
  record the real purchase, after explicit user confirmation:
  `trip create --from cart --plan` (or `trip finish`).
- Answer with the stores in visit order (`visit_no`), each store's items,
  subtotals and total; if there are `flyer_deals`, show the availability not
  verified note.

## SMART shopping list: "what do I buy this week?" (`suggest plan`)

When the user asks "what should I buy this week?", "prepare this week's
shopping", "what am I missing?" or wants a smart list derived from expiries,
purchase frequency and prices, run with `exec`:

```bash
grocerclaw suggest plan [--on YYYY-MM-DD] [--week]
grocerclaw suggest plan --add [--max N]
```

- Returns `{date, horizon_days, expiry_window_days, items, count,
  total_est, unpriced_count, by_store, plan_only}`.
- Each item: `product, qty, unit, reason` (`expiry` = expires soon or already
  expired → "reponer si se acaba", `expired: true` if already expired;
  `routine` = "reponer (compra habitual)" from real frequency with ≥2
  purchases and `avg_interval`/`days_since_last`), `est_store`, `est_price`
  (EUR/canonical unit), `total_est`, and `why: "sin precio de referencia"` if
  there is no compatible price (never invented).
- `--days N` changes the expiry window (default `smart_expiry_days=3`);
  `--week` uses a 7-day horizon instead of 14.
- `--add [--max N]`: adds the items to the cart with `cart add` (reuses the
  existing cart: dedupe/accumulates quantities, estimated price/store). Do
  not use `--add` unless the user asks; confirm first if the cart already has
  things. Returns `added`, `added_count`, `cart_count`, `cart_total`.
- The morning digest adds `🛒 Semana de compra: X items, ~Y € estimados` when
  there are ≥3 suggestions.
- If there is little history, say so honestly (e.g. expiries only); do not
  pad with filler items.

## Actionable insights (`suggest insights`): PROPOSALS ONLY

When the user asks "any advice?", "what patterns do you see?", "where can I
save?", "what do I always buy?" or wants to review proactive suggestions, run
with `exec`:

```bash
grocerclaw suggest insights [--on YYYY-MM-DD] [--days 90] [--json|--table]
```

- Outputs JSON by default:
  `{date, window_days, insights, count, by_kind, read_only: true,
  applied: false, proposals_only: true}`.
- Each insight: `{id, kind, product, evidence, action, severity (info|warn),
  reversible: true}`; `action` is a one-line proposal (in English) and
  `evidence` includes dates/amounts (and prices/quantities).
- Kinds:
  - `recurring_due`: recurring purchase (≥3 dates, deviation <50 %) that is
    due again → proposes adding it to the cart.
  - `threshold_suggest`: ≥3 purchases in a 14-day window with current stock
    above the threshold → proposes raising the product's threshold.
  - `price_watch_suggest`: prices at ≥2 stores with >15 % spread and no
    active watch → proposes creating a `price watch` (current best value).
  - `goal_drift`: monthly goal whose projection exceeds the goal → pointer to
    `grocerclaw goal projection`.
- `--table` shows a readable table (same information, text output).
- The morning digest adds the `insights` section (top 3 by severity: `warn`
  before `info`); `alerts` includes each insight with `kind: "insight"`,
  `insight_kind`, `action`, `evidence` and `reversible`.
- **Confirm-before-write INVARIANT**: insights are PROPOSALS ONLY; NEVER
  apply a change without explicit user confirmation. Mandatory flow:
  1. Show the relevant insight(s) with their `action` and evidence
     (dates/amounts) and ask: "Shall I apply it?".
  2. If the user confirms, run the corresponding concrete action (e.g.
     `cart add <product> ...` for `recurring_due`, `inv threshold <product>
     <Y>` for `threshold_suggest`, `price watch add --product <product> --lt
     <threshold>` for `price_watch_suggest`, or `goal projection` for
     `goal_drift`) and confirm the result.
  3. If the user says no or does not answer, do nothing and do not modify the
     DB. `suggest insights` itself is read-only.
- Do not invent insights or products: use exactly the `kind`, `product`,
  `action` and `evidence` from the JSON. If `count` is 0, say so honestly.


## Home, not only food (non-food low_stock / restock)

- `suggest plan` now includes household items (non-food categories, e.g.
  `hogar`/`higiene`):
  - `reason: "low_stock"` for inventory **without expiry** with
    `stock <= threshold` (per-product or global threshold; 0 = never alerts):
    `expires_on: null`, `category`, `stock_qty`, `threshold`,
    `threshold_source`, `severity` (`critical` if stock<=0, `warning`
    otherwise), `suggestion: "reponer (stock bajo)"`; `qty = max(1, threshold
    - stock)`.
  - `reason: "restock"` for non-food products **with no stock in inventory**
    but with expense history: `suggestion: "reponer (sin stock)"`, `qty` =
    average of the last 3 purchases (1 ud if no quantities), `expires_on:
    null`, `stock_qty: 0`, `purchases`, `last_purchase`, `restock_qty_source`
    (`avg_last_3`/`default_1`).
- To give a household item its own category and threshold:
  `category set "papel de cocina" --category hogar`,
  `category set "detergente" --category hogar`,
  `category set "bombilla" --category hogar`; then
  `inv adjust "detergente" 1 --unit ud`, `inv threshold "detergente" 2`.
  The digest shows it in `low_stock` (same priority as food: critical when
  out of stock, warning when <= threshold).
- `suggest insights` (`threshold_suggest`) also covers household products
  bought ≥3 times in 14 days with stock above the threshold.
