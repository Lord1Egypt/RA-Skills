# Traceability Matrix & Scope Baseline Manual (`trace_check.py`)

> Bridges the classic gap: proposal targets, measured numbers in the testing chapter and claims on slides drifting apart. One CSV (or Markdown) table links the Must / Should / Won't scope baseline, target metrics, test-case IDs and measured values.

## 1. Column Contract (English and Chinese headers both accepted)

| Column | Required | Meaning |
|---|---|---|
| `ID` | yes | Unique requirement ID such as `FR-01`; duplicates trigger `ID_DUP` WARN |
| `Priority` | yes | `Must` / `Should` / `Won't` (aliases like `must`, `wont`, `excluded` also accepted) |
| `Target` | recommended | e.g. `>=95%`, `<=200 ms`, `<=1.5s`; bare numbers default to `>=`; `s` and `ms` auto-convert |
| `Measured` | column required | Real test result; **an empty Measured on a Must item is a FAIL** |
| `TestCase` | recommended | Test case ID from the report testing table; missing on a measured row gives `TRACE_NO_TESTCASE` WARN |
| `Requirement` | optional | Human-readable summary |
| `Source` | recommended | `task-book` / `proposal` for baseline items; `added-midterm` or `added*` flags scope creep |

## 2. Rules & Exit Codes

- **FAIL (rc=1)**: `MUST_NO_MEASURED` (Must has no measured value) and `TARGET_MISS` (Must measurement misses target).
- **WARN (rc=0 unless `--strict`, then rc=1)**: `TRACE_NO_TESTCASE`, `SCOPE_CREEP_MUST` (Must added after baseline), `WONT_EXECUTED` (excluded Won't item has TestCase or Measured filled), `VALUE_UNPARSEABLE`, `UNIT_MISMATCH`, `ID_DUP`.
- **Input error (rc=2)**: missing file, unsupported extension, missing required columns or empty table — never a raw traceback.

## 3. Reproduction Commands & Real Output

```bash
python scripts/trace_check.py --demo
python scripts/thesis_check.py --demo --style apa --lang en
```

Real output of `python scripts/trace_check.py --demo --lang en`:

```text
# Requirements-to-Test Traceability & Scope Baseline Report

- Input file: examples/demo_trace_matrix.csv
- Must attainment: 3/3 (100.0%)
- Should attainment: 1/1 (100.0%)
Summary: FAIL 0 / WARN 0 / INFO 0
```

`examples/demo_trace_issues.csv` is a seeded-failure sample (missed target, missing measurement, midterm scope creep, excluded item executed) that returns rc=1.

## 4. Lifecycle Use

1. **Proposal**: write Must (3-5 items) / Should / Won't rows with the 7-column contract above.
2. **Interim / midterm review**: count `added-midterm` Must items (`SCOPE_CREEP_MUST`). Adding a Must requires supervisor sign-off plus dropping or deferring an existing Must/Should.
3. **Report testing chapter & pre-viva**: every Must item must carry `TestCase` + `Measured`; cross-check deck claims against `Measured`.


## Exporting and handing off the metric baseline (`--export-baseline`)

```bash
python scripts/trace_check.py ./trace_matrix.csv --export-baseline ./baseline.json --lang en
python scripts/thesis_check.py ./thesis_draft.docx --baseline ./baseline.json
```

- **Schema**: top-level JSON `{"schema": "capstone-metric-baseline/v1", "generatedBy": "trace_check.py", "items": [...]}`. Each item carries `id`, `priority` (`must`/`should`), `requirement`, `keywords[]`, `targetRaw`, `op` (`>=`/`<=`/`==`), `target`, `unit`, `measuredRaw`, `measured` and `measuredUnit`. `Won't` rows and non-numeric targets are excluded.
- **`Keywords` column**: separate alternative search phrases with semicolons, commas or slashes (e.g. `speed error;steady-state error`). English keywords match case-insensitively. If blank, the whole `Requirement` text is used only when it is 16 characters or shorter; longer labels trigger `BASELINE_NO_KEYWORD` (INFO) downstream instead of guessing.
- **No export needed**: `thesis_check.py` here (and the outline checker in the presentation skill) `--baseline` option accepts this matrix `.csv`/`.md` directly, the report written by `trace_check.py --format json --out` (contains a `baseline` key), or the `--export-baseline` file. Missing or malformed baseline files exit with code `2`.
- **Rules**: extracts numbers within 48 characters after a keyword, stopping at sentence punctuation or the next baseline item's keyword, keeping only matching base units (`s/ms`, `min/h`, `V/mV`, `A/mA`, `W/mW`, `Hz/kHz/MHz`, `%`, `°C/℃`). `BASELINE_TARGET_MISS` (Must FAIL, Should WARN) fires only when **all** matched result values (thesis abstract/testing sections; any PPT slide including backup slides) fail the target. `BASELINE_DRIFT` (WARN) fires when matrix `Measured` is given and no matched value is within ~1% rounding tolerance. `BASELINE_MISSING` (WARN) marks a Must keyword with no value found; keyword present without a nearby number gives `BASELINE_NO_VALUE` (INFO). Numbers immediately prefixed by `<`/`>`/`<=`/`>=`/`≤`/`≥` (such as a `<=2%` table cell) are treated as stated thresholds, never as measured results, so a target cell cannot mask a failing measured cell beside it. The outline checker bundled with the presentation skill also accepts `--baseline` (run it from that skill's folder; it is not bundled here).

Self-contained handoff demo (expected exit code 0): `python scripts/thesis_check.py examples/demo_baseline_thesis.md --checks baseline --baseline examples/demo_baseline.json --lang en`.
