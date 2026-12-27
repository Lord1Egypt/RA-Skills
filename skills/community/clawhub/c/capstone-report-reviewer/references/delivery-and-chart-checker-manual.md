# Delivery Hygiene & Test Chart Checker Manual (`repo_check.py` / `stats_chart.py`)

## 1. Repository Reproducibility & Hygiene (`scripts/repo_check.py`)

Static, read-only audit for capstone code deliverables. **Never executes repository code, never installs packages, no network.**

- Scope: skips `.git`, `node_modules`, `venv/.venv`, `__pycache__`, `dist`, `build` etc.; reads text-like source/config files up to 256KB each (max 300 files).
- **FAIL `REPO_SECRET_LEAK` (rc=1)**: hardcoded AWS keys (`AKIA...`), GitHub tokens (`ghp_...`), `sk-...` keys, or non-placeholder password/key assignments (`your_password`/`changeme` placeholders are exempt). Exposed secrets are an automatic penalty in many university rubrics — move them to environment variables and keep `.env` out of git.
- **WARN (rc=0 unless `--strict`)**: `REPO_LOCAL_ABS_PATH` (hardcoded user home paths), `REPO_NO_README` / `REPO_README_SECTIONS` (missing install or run instructions), `REPO_NO_DEP_MANIFEST`, `REPO_NO_GITIGNORE` (plus INFO `REPO_GITIGNORE_HINT` for `.env`).
- Exit codes: `0` no FAIL; `1` FAIL (or WARN under `--strict`); `2` missing/invalid directory.

Commands & real output:

```bash
python scripts/repo_check.py --demo --lang en
python scripts/repo_check.py ./my_project --lang en
```

Real output of `--demo --lang en`:

```text
# Repository Reproducibility & Delivery Hygiene Report

- Repository: repo_demo_xqt7i_h2
- [INFO][REPO_OK] README install/run sections, dependency manifest, path and secret static checks passed
Summary: FAIL 0 / WARN 0 / INFO 1 (scanned 3 files, skipped 0 dirs)
```

## 2. Measured Data Statistics & SVG Chart (`scripts/stats_chart.py`)

Computes statistics on **your real measurement CSV only** — never invents or interpolates numbers.

- Metrics: sample size `n`, mean, sample standard deviation SD (`n-1`), min, max; with `--target` draws a dashed target line and computes `(mean - target) / |target| * 100%` deviation.
- Charts: grouped mean±SD error-bar bar chart (`bar`, default when a group column exists) or per-sample line chart (`line`). Pure-stdlib SVG with escaped XML labels and Arial/Microsoft YaHei fallback, ready to insert into Word.
- Flags: `--group <col>`, `--value <col>`, `--target <num>`, `--title/--xlabel/--ylabel`, `--svg-out <file.svg>` (without `--svg-out` nothing is written to disk; report shows validated SVG byte size). Unparseable cells are skipped and reported via WARN `STATS_SKIPPED_ROWS`.

Commands & real output:

```bash
python scripts/stats_chart.py --demo --lang en
python scripts/stats_chart.py examples/demo_measurements.csv --group scheme --value error_pct --svg-out ./chart.svg
```

Real output of `--demo --lang en`:

```text
# Measured Data Statistics & SVG Chart Report

- Data file: demo.csv
- SVG mode: bar, value=accuracy

## Descriptive statistics (Markdown table for your report)
| Group | n | Mean | Sample SD | Min | Max |
|---|---|---|---|---|---|
| baseline | 3 | 91.167 | 0.351 | 90.800 | 91.500 |
| proposed | 3 | 96.400 | 0.300 | 96.100 | 96.700 |

- SVG chart generated and XML-validated (3629 bytes; pass --svg-out chart.svg to save it)
Summary: FAIL 0 / WARN 0 / INFO 1
```
