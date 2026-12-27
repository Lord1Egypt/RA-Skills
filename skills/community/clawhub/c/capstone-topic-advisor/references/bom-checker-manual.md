# Offline BOM Checker Manual (`bom_check.py`)

Pure Python standard library; offline only (no live price scraping, never edits your source file). Run commands from the skill root directory.

## 1. Input columns

CSV (UTF-8/GBK) or Markdown pipe tables (`.md`/`.txt`).

- **Name (required)**: `name` / `item` / `module` / Chinese equivalents. Markdown bold markers (`**`) are stripped.
- **Unit price (required)**: `low` + `high` columns, or a single `price` column. Supports currency symbols (`$12.5`) and in-cell ranges like `12~15`. Negative numbers (`-5` or Unicode minus `−5`) are rejected, never treated as positive.
- **Qty**: `qty` / `quantity` (default 1; must be positive and finite; `0`, negative and `nan` fail as `PRICE_INVALID`).
- **Required**: `yes`/`no` (`optional`/`no` marks optional; default required).
- **Category**: optional `category` column for base-category coverage.
- **Current**: optional column header containing `current` (or Chinese `电流`), unit mA per piece.

## 2. On-hand inventory offset (`--reuse`)

Real run (exit code `0`):

```bash
python scripts/bom_check.py examples/demo_bom_en.md --lang en --reuse examples/demo_inventory_en.md --budget 12
```

```text
# BOM Budget Range Offline Check Report

## examples/demo_bom_en.md (5 items)
- Core required range: $11.0-19.0 | Full range: $14.0-24.0
- Net purchase range after reuse: required $3.0-6.0 | net full $6.0-11.0
- [INFO][REUSE_DEDUCT] Inventory offset: 2 line(s) (ESP32-S3 dev board x 1, SHT30 temperature/humidity sensor x 1); net required $3.0-6.0, net full $6.0-11.0
- [INFO][BUDGET_OK] Within budget $12.0 (core $3.0-6.0, full $6.0-11.0) (net of on-hand inventory)

Summary: FAIL 0 / WARN 0 / INFO 2
```

Matching rules:
1. The inventory file only needs a name column (qty defaults to 1; price columns optional).
2. Matching order: normalized exact name first, then a shared model token (e.g. `esp32s3`, `stm32f103`) second. Inventory quantities are consumed greedily, never double-counted.
3. Budget checks (`OVER_BUDGET` / `BUDGET_TIGHT` / `BUDGET_OK`) use **net purchase totals** after offset; gross ranges stay visible on the summary line.

## 3. Supply current headroom (`--supply-ma`)

Real run (exit code `0`):

```bash
python scripts/bom_check.py examples/demo_bom_power_en.csv --lang en --supply-ma 500
```

```text
# BOM Budget Range Offline Check Report

## examples/demo_bom_power_en.csv (4 items)
- Core required range: $23.0-23.0 | Full range: $23.0-23.0
- [INFO][BUDGET_OK] Within budget $150.0 (core $23.0-23.0, full $23.0-23.0)
- [INFO][POWER_OK] Filled-item current 152mA is within 80% of rated 500mA (estimated from filled current rows only; verify peak/inrush current against datasheet or measurement)

Summary: FAIL 0 / WARN 0 / INFO 2
```

Logic: sums `current x qty` across load rows (gross quantities; inventory reuse does not reduce power draw). Only runs when `--supply-ma` is passed (`>= 0`, finite).

## 4. Issue codes

| Code | Level | Meaning |
|---|---|---|
| `PRICE_INVALID` | FAIL | Unparseable/negative price or non-positive/non-finite qty; row excluded from totals |
| `PRICE_SWAPPED` | WARN | `low` > `high` in separate columns; swapped automatically, check column order |
| `OVER_BUDGET` | FAIL | Required low total exceeds budget (net total when `--reuse` is active) |
| `BUDGET_TIGHT` | WARN | Core low fits budget, but full high exceeds it (defer optional peripherals) |
| `BUDGET_OK` | INFO | Full range fits budget |
| `CORE_CAT_MISSING` | WARN | Typical base category (MCU/sensor/power) not matched (ignore if onboard) |
| `REUSE_DEDUCT` | INFO | Inventory offset summary (net required and net full ranges) |
| `POWER_OVER` | FAIL | Filled current sum exceeds rated supply current |
| `POWER_TIGHT` | WARN | Filled current sum is >80% of rated supply (less than 20% headroom) |
| `POWER_OK` | INFO | Filled current sum within 80% of rating (inrush still applies) |
| `POWER_PARTIAL` | WARN | Some rows have no current value and are excluded — never read partial sums as whole-system headroom |

Hardware note: motors, relays and RF bursts draw inrush peaks well above average current. Always confirm peak current and supply capability from datasheets and bench measurements.

## Receipt Check (--received, Gate 3 use)

After placing an order, verify items actually arrived with `--received ./received.csv` (headers: name/module/item/name and qty/quantity):

```bash
python scripts/bom_check.py ./purchase_bom.csv --received ./received.csv --lang en
```

- Matching reuses the `--reuse` rules (normalized name first, shared model tokens second). Budget math stays based on the purchase BOM.
- Missing `Required` items raise `RECEIPT_CORE_SHORT` (FAIL, exit 1); optional-only gaps raise `RECEIPT_OPTIONAL_SHORT` (WARN); full arrival gives `RECEIPT_OK` (INFO) with a reminder that quantity match does not guarantee correct voltage/part variant.
- An unparseable `--received` file gives `RECEIPT_PARSE_EMPTY` (WARN) instead of silently assuming all or nothing arrived.
