---
name: reports
description: Household spending reports, insights, projections, trends and LLM cost.
version: 1.0.0
metadata:
  openclaw:
    emoji: "📊"
    homepage: https://github.com/jasonjimnz/grocerclaw-openclaw
    requires:
      bins:
        - grocerclaw
    envVars:
      - name: GROCERCLAW_LLM_URL
        required: false
      - name: GROCERCLAW_LLM_MODEL
        required: false
      - name: GROCERCLAW_LLM_API_KEY
        required: false
      - name: GROCERCLAW_LLM_PRICE_IN_PER_1M
        required: false
      - name: GROCERCLAW_LLM_PRICE_OUT_PER_1M
        required: false
      - name: GROCERCLAW_LLM_MAX_COST_MONTHLY
        required: false
---

Requires the GrocerClaw CLI on PATH (`grocerclaw`) — install from https://github.com/jasonjimnz/grocerclaw-openclaw (quickstart.sh).

**Language:** Respond in the user's language (Spanish or English), matching the incoming message. Never mix languages in one reply. Do not translate product names, brand names, store names or user-provided strings. For commands that generate prose (`report ask`, `digest morning --chart`), set `GROCERCLAW_LANG=es` or `GROCERCLAW_LANG=en` to match the user.

# Expense reports (GrocerClaw)

Use this skill when the user asks for a **monthly** (or weekly) spending
report, "how did the month go", a comparison with last month, or where the
money went and which products weighed most.

Run with `exec` (JSON output):

```bash
grocerclaw report month
grocerclaw report week
```

Options: `--on YYYY-MM-DD` (reference date) and `--top N` (default 10).

## What it returns

- `period`, `label`, `since`, `until` (e.g. `2026-12-01`..`2026-12-31`).
- `total` and `count` for the period (sum of `expenses`).
- `by_category`: `[{category, total, count, pct}]` sorted by amount.
- `by_store`: `[{store, total, count, pct}]` sorted by amount.
- `comparison`: `previous_since`, `previous_until`, `previous_label`,
  `previous_total`, `previous_count`, `delta` (EUR), `delta_pct` (%),
  `direction` (`up`/`down`/`same`). If the previous period was 0 and the
  current one has spend, `delta_pct` is `null` (no baseline); if both are 0,
  `delta` 0 and `delta_pct` 0.0.
- `goals`: goal status (`goal status`: spent, remaining, `left_to_spend`,
  `pace_daily`, state ok/warning/exceeded).
- `top_items`: `[{product, qty, unit, amount, occurrences, sources, store}]`
  by amount (combining `trip_items` from trips and `receipts.parsed_json`
  from applied receipts in the period; for itemized receipts it uses
  `expense_amount`). `--top N` limits the list (default 10).

Notes:
- The report **does not include subscriptions** (out of scope).
- Always cross-check figures with `expense summary --period month` if the
  user asks; they must match.
- Present the summary in the user's language: total, Δ vs previous month (if
  `delta_pct` is `null`, say "no spend the previous month"), breakdown by
  category/store, goals and 3–5 top items.

Examples:
- "How did the month go?" → `report month`.
- "Give me the December report and compare it with November" →
  `report month --on 2026-12-17`.
- "Which products cost me the most this month?" → `report month --top 5`.
- "Summary of this week" → `report week`.


## End-of-month projection (`goal projection`) and anomalies (`report anomalies`)

- **`grocerclaw goal projection [--month YYYY-MM] [--on YYYY-MM-DD] [--name N]`**
  (extends `goal forecast`; JSON): projects the month-end close for each
  **monthly** goal (global and per category) against its goal.
  - Output: `{month, as_of, date, count, goals: [...]}`; each goal:
    `{name, goal_name, category, month, current, projected (alias
    projected_total), goal, variance, variance_pct, pace_weekly, pace_daily,
    confidence (alta|media|baja), as_of, days_left, remaining_days,
    weeks_remaining, pace_basis, complete_weeks, last7_total, formula}`.
  - `current`: recorded month spend up to `as_of` (monthly semantics of
    `goal status`). `pace_weekly`: weekly speed; with >=2 complete weeks
    in the month (Monday–Sunday, purchase date) it is the recency-weighted
    mean; with 1 complete week and spend in the last 7 days it uses the
    7-day pace of `goal forecast`; without weeks with
    spend it falls back to the previous month (low confidence). No data:
    `pace_weekly=0`, `projected=current`, `confidence="baja"`.
  - `variance_pct = (projected - goal) / goal × 100`. If `variance_pct > 0`
    it appears in the digest (`goal_risk`) and in `alerts` (`type/kind
    "goal_drift"`, `severity="warn"`).
  - When to use it: "will I make it to month end?", "will I exceed the
    budget?", "project my goals".
- **`grocerclaw report anomalies [--weeks 4] [--on YYYY-MM-DD] [--json]`**:
  compares the **current week's** spend (Monday–Sunday, effective purchase
  date) with the average of the previous `--weeks` calendar weeks, per
  category.
  - Output: `{date, weeks, threshold_pct, min_current, this_week, baseline,
    categories: [{category, this_week, baseline_avg, delta_pct, direction,
    flagged}], anomalies: [{category, this_week, baseline_avg, delta_pct,
    direction}], count, by_direction}`.
  - `flagged`/`anomalies`: `this_week >= 5 €` and `|delta_pct| >= 30 %`
    (if `baseline_avg == 0` and `this_week >= 5 €`: new spend, `delta_pct:
    null`, `direction: "up"`). Flags also appear in the digest (`anomalies`,
    flags only) with the line `🔎 Anomalía ...`.
  - When to use it: "in which category did I spend unusually this week?",
    "is there any spending spike?".


## Natural-language questions (`report ask`, read-only SQL)

When the user asks a "how much / when / which / what" question about their
data (spend by category or month, most expensive store, product with the
most history, etc.), use `report ask` instead of inventing or calculating by
hand:

```bash
grocerclaw report ask "How much did I spend by category in December 2026?" --json
```

- Requires a configured LLM: `GROCERCLAW_LLM_URL` (e.g.
  `http://127.0.0.1:8000/v1`, or a subscription with
  `GROCERCLAW_LLM_API_KEY`) and `GROCERCLAW_LLM_MODEL`. If missing, it returns
  `{"ok": false, "reason": "no_llm", "action": "export GROCERCLAW_LLM_URL=…"}`.
- The LLM receives only the **schema** of allowed tables (names, columns and
  types via PRAGMA; never data) and returns `<sql>…</sql>` +
  `<answer>…</answer>`.
- **Hard guards** (if they fail: `ok=false`, `reason="sql_guard:<reason>"`,
  `executed=false`, the SQL is **never** executed and the DB stays intact):
  only a `SELECT`/`WITH … SELECT`; no interior `;` and no comments; no
  INSERT/UPDATE/DELETE/DROP/ALTER/ATTACH/PRAGMA/VACUUM/CREATE/REPLACE INTO;
  table whitelist (`expenses`, `inventory`, `stores`, `prices`,
  `price_history`, `goals`, `categories`, `receipts`, `actions`; no
  `sqlite_*`); `LIMIT` mandatory (`LIMIT 200` injected when missing and
  clamped to 200); SQL timeout 10 s; row cap 200; read-only connection +
  SQLite authorizer.
- JSON output:
  `{question, sql, rows: {n, sample, truncated}, n, sample, answer,
  generated_by, model, latency_ms, ok}` (+ `reason`, `action`, `env` on
  error). `rows.sample` is a sample (max 20 rows); `rows.n` is the total
  returned (≤200). `answer_source` is `llm` or `rows`: the LLM does not see
  the data, so if its sentence contradicts the rows (e.g. "no data" or a
  wrong figure) it is replaced by a factual answer built from the rows and
  the original is kept in `llm_answer`.
- **Mandatory agent flow**: ALWAYS show the user the **figure** with its
  **source** (the executed `sql` and `rows.n` rows); if `answer` and `rows`
  do not match or `ok=false`, say so and **never invent figures**. Do not
  hide the SQL or the row count. For month/week questions, state the
  date/semantics used (e.g. monthly spend recorded by category).
- Examples:
  - "How much did I spend by category in December?" →
    `report ask "How much did I spend by category in December 2026?" --json`.
  - "Which store has the most expensive tomato?" →
    `report ask "Which store has the most expensive tomato?" --json`.
  - "Which product has the most price history entries?" →
    `report ask "Which product has the most entries in price_history?" --json`.
- If `reason` starts with `sql_guard:`: explain that the proposed query was
  blocked for safety and rephrase/use the deterministic commands
  (`report month`, `report week`, `goal projection`, etc.).


## LLM inference cost (`report cost`)

- **`grocerclaw report cost [--month YYYY-MM] [--on YYYY-MM-DD] [--json]`**:
  LLM usage recorded in `action_log` (`tokens_in`, `tokens_out`, `cost_usd`)
  for the month (default current month). Returns:
  `{month, since, until, calls, receipt_calls, tokens_in, tokens_out,
  tokens_total, cost_usd, cost_per_receipt, cost_per_call, currency,
  prices: {price_in_per_1m, price_out_per_1m, configured, source, currency},
  cap: {configured, max_cost_monthly, currency, source, spent, remaining,
  exceeded, informative: true, blocks_service: false, behavior},
  by_kind, top_days, days_count, informative: true}`.
- Optional prices (USD per 1M tokens): env
  `GROCERCLAW_LLM_PRICE_IN_PER_1M` / `GROCERCLAW_LLM_PRICE_OUT_PER_1M` or
  settings `llm_price_in_per_1m` / `llm_price_out_per_1m` (env > settings).
  Without prices: `cost_usd=null`, tokens only. The per-call cost is saved
  in `action_log.cost_usd` when the call is made.
- Optional monthly cap: env `GROCERCLAW_LLM_MAX_COST_MONTHLY` or setting
  `llm_max_cost_monthly`. If the month's spend exceeds it, a warning appears
  in `doctor` (`verdict=ok_with_warnings`, explicit warning) and the
  `llm_cost` section in `digest morning`. **The cap is informative: it does
  NOT block or cut the LLM service** (the warning says so).
- When to use it: "how much am I spending on LLM?", "cost per receipt?",
  "did I exceed the monthly cap?". Show the figure with its tokens/source.


## Expiry iCal + weekly digest chart

- **"I want my expiries in the calendar"** → run with `exec`:
```bash
grocerclaw inv ical [--days 14] --json
grocerclaw inv ical [--days 14] --out /path/expiries.ics
```
  - Without `--out` it prints the valid `.ics` (`BEGIN:VCALENDAR`/`VEVENT`,
    deterministic `UID`, `DTSTART` expiry date, `SUMMARY`
    `Consumir/reponer: X (caduca DD/MM)` or `CADUCADO: X`, `DESCRIPTION`
    quantity/unit/severity, `CATEGORIES` VAL/REPOSICION) to send or download;
    `--json` returns `{events, days, out, generated_at}`.
  - **Confirm-before-write**: before using `--out` or saving/sending a file,
    show the proposed path and ask the user for **explicit confirmation**.
    Never invent expiries; if `events=0`, say so and show the warning (valid
    empty calendar). Do not commit `.ics` files with real data.
- **"Show me the chart of the week"** → run with `exec`:
```bash
grocerclaw digest morning --chart /path/weekly_chart.png --weeks 8 --json
```
  - Generates a 720×320 PNG (blue bars of weekly spend for the last 8 weeks
    + orange average line, labels `semana:` and `media: X €/sem`); the digest
    content (`text`/`sections`/`count`) does not change and it adds
    `ical: {events, path?}` and `chart: {path?, available}` to the JSON.
  - If PIL/Pillow is missing → `warnings` contains `chart_unavailable` and
    `chart.available=false`; the digest still works: say so and offer the
    digest text (no PNG). Show the PNG path if it was generated; confirm
    before writing to a user-chosen path.
  - "How many expiries do I have?" → `inv ical --json` (`events`); "weekly
    summary" → `report week` / `digest morning`.
