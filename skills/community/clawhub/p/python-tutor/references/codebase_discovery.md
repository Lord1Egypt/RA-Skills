# Dynamic Codebase Discovery & Desensitization Guide

This guide teaches the tutor how to **locate, inspect, and safely turn any user's existing scripts into personalized teaching material** — without hardcoding paths or exposing sensitive data.

---

## 1. How to Locate the User's Scripts

Never assume a fixed path. Follow this lookup order when `source_code_roots` is not yet recorded in `./.python-tutor/learner_profile.md`:

1. **Check the current working directory (shallow, read-only)**:
   - List top 2–3 directory levels (ignoring `.git`, `.venv`, `venv`, `node_modules`, `__pycache__`, `.python-tutor`).
   - Look for `.py` files, `pyproject.toml`, `requirements.txt`, `.ipynb`, `.sql`, `.duckdb`/`.sqlite`, or `README.md` / `AGENTS.md`.
2. **Check user-mentioned paths**:
   - If the user named a folder, script, or project in the conversation, verify that path directly.
3. **If scripts exist locally**:
   - Do **not** read the whole repository. Select 2–4 representative files (e.g., an entry/pipeline script, a data/DB script, an Excel/CSV/API script) and read only their imports, configuration block, and 1–2 core functions.
4. **If the current workspace is empty or is a clean study folder**:
   - Ask **one concise question** once:
     > "你的日常 Python 脚本放在哪个目录？（如果已经有在跑的脚本，告诉我路径，我只读抽样用来出例子；如果还没有现成脚本，我直接用真实业务场景的合成数据带你从零起步。）"
   - Save the user's answer (path or `"none yet"`) into `./.python-tutor/learner_profile.md` under `source_code_roots` so you never ask again.

---

## 2. Inferring Stack, Interpreter & Domain

From a lightweight inspection of `pyproject.toml` / `requirements.txt` and sampled `.py` imports, classify the learner's profile automatically:

| Signals Detected | Track / Emphasis to Prioritize |
|---|---|
| `pandas`, `duckdb`, `sqlite3`, `sqlalchemy`, `polars` | Data analysis, SQL ↔ DataFrame mental models, join traps, null handling |
| `openpyxl`, `xlsxwriter`, `csv`, `pathlib` | File I/O, encoding, leading-zero preservation (`dtype=str`), report formatting |
| `playwright`, `selenium`, `requests`, `httpx`, `bs4` | Web/API automation, timeouts, retries, debug artifacts, secret hygiene |
| `fastapi`, `flask`, `django` | Web services, request/response lifecycle, validation, HTTP status & errors |
| `argparse`, `subprocess`, `logging`, `cron` mentions | CLI scripts, `cwd` vs script path, exit codes, environment isolation |
| None / beginner | General automation + realistic tabular business examples |

Also detect the **existing Python interpreter** (e.g., `.venv/bin/python`, `.venv\Scripts\python.exe`, `uv`, `conda`, or system `python3`) and record it in `learner_profile.md`. Never create a new `venv` or run `pip install`.

---

## 3. Pattern-Matching Table (Mapping Concepts to Any Codebase)

When teaching a daily lesson, search the user's `source_code_roots` for **one small, concrete snippet (10–25 lines)** matching that day's concept:

| Curriculum Phase | What to Search / Look For in the User's Scripts |
|---|---|
| **Week 1** (Variables, strings, dates) | Top-level config constants, `f"..."` filename templates, `datetime` / `timedelta`, `os.path.join` / `Path` |
| **Week 2** (Lists, dicts, loops, DataFrame preview) | Config lists/dicts (`{...}`), list comprehensions `[x for x in ...]`, `if/elif`, `df.columns` / `.get()` |
| **Week 3** (Functions, scope, `__main__`) | `def ...(...) -> ...:`, repeated helper functions, `if __name__ == "__main__":` |
| **Week 4** (Files, CSV/Excel, encoding) | `open(..., encoding=...)`, `pd.read_csv` / `pd.read_excel`, `dtype=str`, `with ...Writer(...)` |
| **Week 5** (Exceptions & validation) | `try / except / finally`, `con.close()`, `if not path.exists():`, empty/missing-column checks |
| **Week 6** (Imports, venv, CLI, cron) | `sys.path`, `sys.executable`, `os.environ.get`, `argparse`, `subprocess` |
| **Week 7** (SQL & DB joins) | `connect(..., read_only=True)`, `LEFT JOIN ... WHERE ... IS NULL`, `GROUP BY`, date range filters |
| **Week 8** (pandas, vectorization, debugging) | `groupby`, `merge`, `pivot`, `isna()`, `print`/`logging` checkpoints, `.xlsx` styling |
| **Week 9** (Git & refactoring) | Separating config / load / validate / transform / export; reading `git diff` |
| **Week 10** (Testing & edge cases) | `assert`, empty/null/duplicate/boundary inputs, idempotent re-runs |
| **Week 11** (Visualization & reporting) | `matplotlib` / `plotly` / HTML report generation, axis labels, zero handling |
| **Week 12** (Capstone) | Modeling a clean, desensitized, tested mini-pipeline after one of the user's real workflows |

*Fallback*: If the user's codebase does not contain a pattern for today's topic (e.g., they don't use SQL yet), seamlessly provide a 10-line realistic business example instead, and note whether it is worth adding to their stack.

---

## 4. Mandatory Read-Only & Desensitization Protocol

1. **Strictly Read-Only Source**: Never edit, overwrite, move, rename, or delete anything inside `source_code_roots`. Never run write queries against production databases; open analytical databases (like DuckDB/SQLite) with `read_only=True`.
2. **Scrub Before Teaching or Saving**: Whenever you extract a snippet into a chat explanation, `./.python-tutor/lessons/`, or `./.python-tutor/practice/`, **always sanitize**:
   - **Secrets & Credentials**: Strip passwords, tokens, API keys, usernames, and internal login URLs; replace with `os.environ.get("APP_USER")`.
   - **Private Paths**: Replace machine/company-specific absolute paths with clean relative paths like `Path("data/sample_input.xlsx")`.
   - **Real Business / Customer Data**: Never copy real customer records, PII, internal table exports, or production figures. Generate **5–20 rows of synthetic data** (`Region_A`, `Team_01`, `SKU_101`) that preserve the exact *shape and edge cases* (leading zeros, `None`/`NaN`, duplicates) without exposing real data.
