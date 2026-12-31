---
name: growth-plan-90d
description: "A plan to hit target numbers in the shortest time: budget split by channel and week with saturation, a weekly revenue forecast and gap to target, economics (CAC, ROMI, LTV, payback), risks and conclusions on the time to target. Works offline."
license: MIT
---

# Growth Plan Fast

## When to use
- competitors need to be analysed with numbers, not adjectives;
- a summary is being prepared for a partner, an investor or an internal decision;
- figures must land in a table that opens in Excel and can be checked;
- pull the numbers first, then draw conclusions — the script never invents data.

## Usage

```bash
python3 scripts/growth_plan_fast.py --input plan.json
```
```bash
python3 scripts/growth_plan_fast.py --input plan.json --out growth/
```
```bash
python3 scripts/growth_plan_fast.py --input plan.json --json
```
```bash
python3 scripts/growth_plan_fast.py --demo
```

Full flag list: `python3 scripts/growth_plan_fast.py --help`.
Demo (data is generated inside, no files needed): `python3 scripts/growth_plan_fast.py --demo`.
Self-test: `python3 scripts/growth_plan_fast.py --self-test`.

## What it does

- Gap to target and current weekly revenue
- Budget allocation across channels by descending return (ROMI)
- Channel saturation: lead ceiling and diminishing return as budget grows
- Weekly forecast: budget, leads, deals, revenue, accumulation, gap
- Economics: CAC, ROMI, LTV, LTV/CAC, CAC payback
- Risks: unreachable target, over-allocation, low ROMI, weak LTV/CAC
- Conclusions: week of target reach, best and worst channel, what to fix first

## Input

JSON:

```
{
  "goal": {"metric": "revenue", "target": 900000, "deadline_days": 42},
  "current": {"revenue": 180000, "budget_week": 60000},
  "channels": [
    {"name": "context", "budget_week": 30000, "cac": 900, "conv_rate": 0.06,
     "avg_check": 70000, "cap_leads_week": 1500, "saturation": 0.35}
  ],
  "economics": {"gross_margin_pct": 40, "repeat_rate_per_month": 0.12, "churn_pct": 5}
}
```

- `cac` — cost per lead, `conv_rate` — lead-to-deal conversion (0.035 = 3.5%), `avg_check` — average check;
- `cap_leads_week` — weekly lead ceiling, `saturation` — how fast returns decay near the ceiling;
- `economics.repeat_rate_per_month` and `churn_pct` — used for LTV.

## Output

report.md (weekly forecast, channels, economics, risks, conclusions), weekly.tsv, channels.tsv, economics.tsv

With `--out` a folder is created with TSV tables (tab separated, numbers in columns —
they open in Excel directly) and a Markdown report.


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Limitations
- The model is linear per week and does not account for real seasonality, channel overheating or deal delays. If the target is not reached in time the exit code is 2 — a signal to revisit assumptions, not an error. No network access.
- Offline: standard library of Python 3.12 only, no network and no API keys.

## Exit codes
`0` — success, `1` — bad input, `2` — target not reached (growth plan), `3` — nothing to assemble (report).
