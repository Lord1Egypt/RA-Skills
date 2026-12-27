---
name: expenses
description: Track household expenses, budgets, alerts and the morning digest.
version: 1.0.0
metadata:
  openclaw:
    emoji: "💸"
    homepage: https://github.com/jasonjimnz/grocerclaw-openclaw
    requires:
      bins:
        - grocerclaw
---

Requires the GrocerClaw CLI on PATH (`grocerclaw`) — install from https://github.com/jasonjimnz/grocerclaw-openclaw (quickstart.sh).

**Language:** Respond in the user's language (Spanish or English), matching the incoming message. Never mix languages in one reply. Do not translate product names, brand names, store names or user-provided strings.

# Expenses, goals and alerts (GrocerClaw)

Use this skill when the user records an expense, asks about expenses or budget,
sets or checks a goal, or asks for alerts (low stock, expiry, budget).

Run with `exec` (JSON output):

```bash
grocerclaw expense add 12.50 --store "Mercadona" --category alimentacion
grocerclaw expense summary [--period week|month] [--category alimentacion]
grocerclaw expense list
grocerclaw goal set "Alimentación" 300 month --category alimentacion
grocerclaw goal status
grocerclaw goal remove "Alimentación"
grocerclaw alerts
```

Notes:
- `expense add` records a manual expense; if no category is given, `general`
  is used. Do not duplicate expenses that already come from a trip
  (`trip finish`) or a receipt (`receipt apply`). `expense list --all`
  includes voided expenses (`status="undone"`, e.g. after `receipt undo`).
- `expense summary --period week` (Mon–Sun week) or `month`; shows total, by
  category and by store. For `--period month` without `--category`, if there
  is a **global monthly budget** (`month` goal without category, e.g.
  `goal set "Hogar" 300 month`), it adds `left_to_spend` (budget − month
  spend), `days_left` (days left in the month, today included) and
  `daily_pace` (EUR/day = left_to_spend / days_left). In `goal status`,
  monthly goals (global or per category) include those same fields.
  Example: "how much can I still spend this month?" → `expense summary --period month`.
- `goal set` creates or updates a goal by name (`week` or `month` period,
  optional category). If it is deleted by mistake, `goal remove "<name>"
  --undo` restores the last removed goal. `goal status` returns `spent`,
  `remaining`, `pct` and `status` (`ok` <80%, `warning` 80–100%, `exceeded`
  >100%).
- `alerts` returns `counts`, `omitted`, `low_stock_total`,
  `low_stock_by_severity` and the list of alerts (`low_stock`, `expiring`,
  `budget`, `price_change`) with ready-to-use messages for the user; the
  `expiring` ones include a `suggestion` (what to consume/buy before it
  expires; full plan with `suggest caducidad`). Default low-stock threshold =
  1.0 (`settings set low_stock_threshold <n>`); expiry = 7 days
  (`settings set expiry_days <n>`). Budget thresholds are configurable:
  `budget_warn_pct=75` (warning, `severity: warning`) and `budget_crit_pct=90`
  (critical, `severity: critical`; exceeded >100 % is also critical).
- **Low stock with judgement**: severities `critical` (qty 0), `warning`
  (0 < qty ≤ threshold) and `info` (qty > threshold, "buy soon"; hidden by
  default: `low_stock_show_info=false`). Variants of the same normalized
  product are grouped in one row with `stores` (stores with a known price)
  and `best_price`, sorted critical → warning → info and by quantity.
  `alerts` limits `low_stock` to **10** rows by default (`low_stock_limit`, or
  `--limit N`; `--limit 0` = unlimited) and returns `omitted` (how many are
  left out: say "and N more"). The digest shows top-3 + counts per severity
  (`by_severity`).
- Answer with the exact numbers from the JSON, in the user's language, with
  formatted EUR amounts.

Examples:
- "goal: 300 €/month on groceries" → `goal set "Alimentación" 300 month --category alimentacion`.
- "how is my groceries goal doing?" → `goal status`.
- "anything to flag?" → `alerts`.


## Morning digest (proactive, informative only)

Use this section when the user asks for the **digest**, "morning summary",
"how is the day going?" or when the morning cron asks for it. Run with `exec`:

```bash
grocerclaw digest morning [--on YYYY-MM-DD] [--top 3]
```

Returns JSON with `date`, `sections`, `count`, `text` and the sections with
data:
- `budget`: global monthly budget (`month` goal without category):
  `spent`, `target_amount`, `left_to_spend`, `pace_daily`, `days_left`, `pct`.
- `expiring`: items expiring in <7 days (includes already expired), with
  `product`, `quantity`, `unit`, `expires_on`, `days_left`.
- `week`: spend of the current week and Δ vs previous week (receipt purchase
  date), `total`, `count`, `previous_total`, `delta`, `delta_pct`.
- `low_stock`: top-3 low-stock items + `total_count`.

Rules:
- Send the **`text` field as-is** (a single message; each line <300
  characters), translated into the user's language if they wrote in English.
  If `text` is empty, reply that there is nothing to flag.
- Sections without data are **omitted** (never put "—" or invent them).
- The digest is **informative only**: do not run actions (no purchases, no
  goal/alert changes) from it; if the user asks to act, use the matching tools
  and confirm.
- It does not include subscriptions/recurring charges (out of scope).


## Auto-categorization (rules + learning)

- `expense add` **without `--category`** categorizes automatically. The
  response JSON includes `category_source`:
  - `"rules"`: explicit product rule (`category set`) or keyword rule from the
    groceries table (lacteos, bebida, carnicos, pescado, huerto, fruta,
    horneados, despensa, congelados, snacks, higiene, hogar, farmacia,
    mascotas); default `"alimentacion"`.
  - `"learned"`: last-used memory (if that product already has a category in
    previous expenses; normalizes lowercase, accents and singular/plural).
  - `"default"`: no rule and no memory → `alimentacion`.
  - `"manual"`: you passed `--category` (always wins and feeds memory when
    `--description` is present).
- `--description "<product>"` is what feeds the product memory; use it on
  manual expenses (e.g. `expense add 3.50 --description "quinoa"`).
- In itemized receipts, if the LLM does not return a category for an item
  (null or empty in `--categories`), it is auto-filled with `categorize` and
  `parsed_json[i].category_source` says so (`rules`/`learned`/`default`); if
  the LLM does return one, it is respected (`provided`) and learned.
- Category commands (explicit user rules, editable):
  ```bash
  grocerclaw category list                    # product→category memory (uses) + explicit rules
  grocerclaw category set "tomate" "hortufa"  # explicit product → category rule
  grocerclaw category unset "tomate"          # remove the rule
  ```
- The base keyword table can be overridden in settings:
  `settings set category_rules '{"lacteos": ["leche", "yogur"], ...}'` (JSON
  category → list of words); explicit product rules live in
  `category_products`.
- **Category hierarchy (parent → subcategories)**: `alimentacion` includes
  alimentacion, lacteos, bebida(s), carnicos, pescado, huerto, fruta,
  horneados, despensa, congelados, snacks; `higiene` includes higiene,
  farmacia, drogueria; `hogar` includes hogar, mascotas; `otro` includes otro,
  ocio, general. Editable with `settings set category_tree '<json>'`; a
  subcategory without a defined parent is its own parent. `category list`
  shows `category_tree` and the `parent` of each learned product.
- **Goals, reports and alerts aggregate by PARENT category** while detail
  (expenses, `by_category`, `parsed_json`) keeps showing the subcategory: an
  `alimentacion` goal sums alimentacion + lacteos + bebida + carnicos + huerto
  + horneados + …; a global goal (`category: null`) sums everything; a goal
  with a subcategory (e.g. `lacteos`) operates at its parent level.
  `goal status` adds `parent` and `breakdown` (by subcategory); `report month`
  adds `by_parent` and `parent` in `by_category`; `expense summary` adds
  `by_parent`; budget alerts and the digest use the parent aggregation
  (`budget.parent`/`budget.breakdown`).
- Categories of already stored expenses are not rewritten: learning only
  happens on new expenses. Examples: "leche" → `lacteos` (`rules`); a weird
  product "producto raro xyz" manually categorized as `hogar` → next time
  `hogar` (`learned`).


## Forecast: "will I meet the goal this month?" (`goal forecast`)

When the user asks whether they will meet a goal, how the month will end, or
wants a projection, run with `exec`:

```bash
grocerclaw goal forecast [--on YYYY-MM-DD] [--name "<goal>"]
```

Returns `{date, count, goals:[...]}` with each goal's progress (monthly and
weekly goals include a `forecast` block; daily ones have `forecast: null`):
- `pace_avg_7d`: daily average over the **last 7 days** (today included) using
  **purchase date** (receipts: `receipts.date`) and **category tree** scope
  (parent→subcategories).
- `pace_last7`: list of 7 days `{date, amount}` (to explain which days
  weighed); `last7_total`.
- `projected_month_total` = `spent` + `pace_avg_7d` × `days_left` (days left
  in the month including today).
- `forecast_status`: `ok` (projection ≤85 % of goal), `at_risk` (85–100 %),
  `over` (>100 %), `insufficient` (no spend in the period nor in the last 7
  days: **do not invent figures**, `projected_month_total` is null).
- `source`: `pace_7d` (normal), `pace_f1` (fallback: no spend in the last 7
  days → the daily pace is used; `fallback_used: true`) or
  `insufficient`; `reason` explains it.
- `goal status` already includes `forecast` in every monthly goal (without
  changing the core budget fields: `spent`, `left_to_spend`, `pace_daily`,
  `days_left`). `report month` includes `forecast` and `forecast_goal` for
  the main monthly goal (global if it exists) and the digest adds the line
  `📈 Proyección: ~X € (ritmo 7 días|ritmo F1, sin gasto 7 días) → OK/ARRIESGADO/SUPERADO`.

Answer with the projection and status ("at this pace you will end at ~X € →
SUPERADO/ARRIESGADO/OK"); if `insufficient`, say there is not enough spend
yet to project.

## Per-product thresholds and CSV export

- `low_stock` alerts use the product's own threshold when defined
  (`inv threshold <product> <n>`; `0` = never alerts; `inv threshold
  <product> --clear` returns to the global one). The `threshold_source` field
  says `product` or `global`. If the user says "salt should not alert" →
  `inv threshold sal 0`; "alert me for milk below 2" →
  `inv threshold leche 2`.
- To export data to a spreadsheet: `grocerclaw export all --out <dir>`
  generates one flat CSV per table (expenses, inventory, prices, goals,
  receipts, trips, cart, settings, action_log, plus the rest) with a header,
  ISO-8601 dates, dot decimals, UTF-8 with BOM and `manifest.csv`
  (`tabla, filas, sha256, generado`). No nested JSON or blobs are included.

## Goal periods (weekly/monthly/daily)

- `goal set` accepts `day`/`daily`, `week`/`weekly`, `month`/`monthly`
  (stored canonically as `day`/`week`/`month`; no period → monthly).
- `goal status`/`goal forecast` sum ONLY inside the goal window:
  `day` = today; `week` = Monday to Sunday of the current week (up to today);
  `month` = current month (up to today).
  - `week`/`day` use the effective **purchase date** (`receipts.date` of the
    receipt; otherwise `created_at`): the week of Thursday 17/12/2026 only
    counts purchases from 14 to 17/12, not 13/12 or 29/11.
  - `month` keeps the recorded-expense semantics (`created_at`) for
    backward compatibility.
  - Category tree intact: `alimentacion` sums its subcategories
    (lacteos, bebida…); `breakdown` shows subcategories.
- Weekly forecast: `period: "week"`, `days_left` = days left in the week
  including today (Thursday→Sunday = 4), `projected_week_total` =
  `spent_semana + pace_avg_7d × days_left` (and `projected_period_total`
  same); `pace_avg_7d`/`pace_last7` are still the last 7 days with purchase
  date. Fallback without spend in 7 days: `source: "pace_week"` (rate of the
  elapsed week); no expenses → `insufficient` with
  `projected_week_total: null`. Daily goals have no projection (`forecast:
  null`).
- `report month` `goals` section: each goal shows its `period`,
  `period_start`/`period_end` and `spent` for its window (consistent with
  `goal status`; the weekly one does NOT show the monthly spend).


## Import bank statement CSV (`import csv`) — 100 % local

When the user sends a **bank statement or billing CSV** (or asks to import
expenses from a CSV), **always run a `--dry-run` first** and show the summary
to the user before writing:

```bash
grocerclaw import csv "<file.csv>" --dry-run
grocerclaw import csv "<file.csv>" [--store-map "<map.json>"]
grocerclaw import undo --batch <batch_id>
```

- **Automatic detection**: separator `,` or `;`, encoding UTF-8 (with/without
  BOM) or latin-1; common headers in Spanish (`Fecha`, `Importe`,
  `Concepto`/`Descripción`/`Detalle`/`Movimiento`) and variants. `--dry-run`
  returns `column_map` (detected mapping), `encoding`, `separator`, `rows`,
  per-row `preview` with proposed store/category, `duplicados`,
  `uncategorized`, `categories` and `totals`.
- **100 % local and deterministic categorization, NO LLM**:
  1. store detected in the description (`stores` table) → dominant category
     in active expenses at that store (`store_history`) and `--store-map JSON`
     (`{store_or_pattern: category}`, `store_map`, takes priority);
  2. pattern table in code (`BANK_RULES`): supermarkets → `alimentacion`,
     drugstores → `drogueria`, pharmacies → `farmacia`, restaurants →
     `restaurantes`, transport → `transporte`, utilities
     (power/gas/water/telco/insurance) → `servicios`;
  3. everything else → **`otros`** (visible for review; counted in
     `uncategorized`).
- **Duplicates**: if an active expense already exists with the same **date +
  amount + category** (or a duplicate within the same CSV), it is skipped and
  counted in `skipped_dup`. Importing the same CSV again must return
  `imported=0`.
- **Writing**: creates expenses `source="bank_csv"`, `status="active"`, CSV
  date (`YYYY-MM-DD 12:00:00`), `category`, `store` if detected, `description`
  and **`memo` = original description**; records `action_log` kind
  `bank_import` with the exact `expense_ids` and returns `batch_id`. Output:
  `{rows, imported, skipped_dup, uncategorized, categories: {cat:n}, totals:
  {cat:amount}, batch_id, dry_run, would_import, column_map, encoding,
  separator, store_map_used, preview}`.
- **Confirm-before-write (mandatory)**: NEVER run the real import without
  first showing the `--dry-run` summary (row count, column mapping, proposed
  categories with amounts, duplicates, `otros` for review) and getting
  explicit user confirmation. If the user corrects categories or stores, use
  `--store-map file.json` or edit afterwards with the existing commands.
- **Undo**: `import undo --batch <batch_id>` deletes the exact rows of the
  batch (`bank_import`), marks the batch `undone` and leaves a
  `bank_import_undo` audit entry; available if the user changes their mind or
  asks to revert.
- Answer with the real summary (`imported`, `skipped_dup`, `categories`,
  `totals`, `batch_id`) and remind them to review `otros`.


## Household categories (`--category`)

- `category set <product> --category <category>` is equivalent to
  `category set <product> <category>` (positional form kept). Examples:
  `category set "papel de cocina" --category hogar`,
  `category set "detergente" --category hogar`,
  `category set "bombilla" --category hogar`.
- Inventory and `suggest plan` treat food and household items the same:
  `inv adjust` / `inv threshold` work for any category; `low_stock` appears
  in the digest and `suggest plan` adds `low_stock` (no expiry, stock<=threshold)
  and `restock` (no stock but with expense history) for non-food items.
