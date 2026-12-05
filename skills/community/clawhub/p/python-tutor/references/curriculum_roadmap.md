# 12-Week Daily Micro-Curriculum (Adaptable to Your Codebase)

A practical 12-week learning framework built around **daily 15–25 minute micro-lessons** and **real scripts discovered from the user's own workspace**.

Design principles:
1. **Daily micro-units over coarse weekly blocks**: Each week has **4 focused days (Day 1–Day 4)** + **Day 5 (weekly check-in & optional Feynman write-up)**.
2. **Real stack early, not isolated textbook syntax**: Rather than postponing DataFrames, files, and SQL until the end, preview real structures early using read-only snippets from the user's scripts.
3. **Mental models over memorization**: Every topic targets 3 layers (**Explain it simply / Read it in real code / Modify & verify with synthetic data**) plus execution-model checkpoints for notorious traps.

---

## Core Mastery Chain
**Understand the requirement → Locate inputs → Inspect data structures → Trace transformation steps → Check outputs → Read tracebacks → Make small edits → Leave verification evidence**

---

## Phase 1: Python Foundations & Code-Reading Fluency (Weeks 1–3)

### Week 1: Execution Model, Variables (References), Basic Types & Dates
- **W1-D1｜How a script actually runs (`python script.py`, terminal, `cwd`)**: Interpreter lifecycle and why working directory (`cwd`) breaks relative paths. *(Anchor: entry script / CLI invocation in user's codebase)*
- **W1-D2｜Variables are labels, not boxes (reference model)**: Name-to-object binding, `a = b`, and naming configuration constants cleanly. *(Anchor: top-level config block in a real script)*
- **W1-D3｜Strings, f-strings & path construction**: Immutability, formatting dynamic filenames, why you never concatenate file paths with raw `"/"`. *(Anchor: output path templates)*
- **W1-D4｜Numbers, booleans & dates (`date` / `timedelta`)**: `1` vs `"1"` vs `True`, flag switches, calculating date windows (`today - timedelta(days=n)`). *(Anchor: date-range config)*
- **W1-D5｜Weekly Check-In**: Draw an `Input → Process → Output` diagram of one desensitized script; optional 5-sentence summary note.

### Week 2: Containers (`list` / `dict`), Indexing, Loops & Conditions
- **W2-D1｜Lists, indexing & slicing**: Mutable ordered sequences, negative indices, `IndexError`, and shared-reference mutation traps. *(Anchor: model/channel/item lists)*
- **W2-D2｜Dictionaries & nested configs**: O(1) key lookup, `.get(key, default)` to prevent `KeyError`. *(Anchor: mapping or formatting config dicts)*
- **W2-D3｜`for` loops, list comprehensions & `if/elif/else`**: Filtering/mapping patterns like `[c for c in expected if c not in actual]`. *(Anchor: schema or filter checks)*
- **W2-D4｜Early Bridge: Why a `DataFrame` is NOT a 2D array**: `df["col"]` (`Series`), column-name indexing vs. positional indexing, equal-length column alignment (`None` padding). *(Anchor: tabular script if present, else synthetic table)*
- **W2-D5｜Weekly Check-In**: Hand-calculate expected totals on 8 synthetic dict records, then verify with code.

### Week 3: Functions, Parameters, Scope & Script Entry Points
- **W3-D1｜Why functions exist: `Input → Process → return`**: `return` vs `print`, why type hints (`-> pd.DataFrame`) document intent without runtime enforcement.
- **W3-D2｜Arguments & the mutable default trap**: Positional vs keyword args, why `def f(items=[])` is dangerous.
- **W3-D3｜Scope (LEGB) & avoiding global-state bugs**: Why variables inside `main()` stay isolated and why mutating globals causes surprises.
- **W3-D4｜How `if __name__ == "__main__":` works**: Direct execution vs being imported as a module.
- **W3-D5｜Weekly Check-In**: Extract 1 business rule from a script into a pure function and test it on 3 synthetic inputs.

---

## Phase 2: Files, Exceptions, Modules & Runtime Environments (Weeks 4–6)

### Week 4: File Paths, Encoding & Tabular I/O (CSV / JSON / Excel)
- **W4-D1｜`pathlib.Path` & portable paths**: `Path.home()`, `/` operator, resolving paths relative to `__file__` vs `cwd`.
- **W4-D2｜`open()`, file descriptors, buffering & encoding**: Why `with open(..., encoding="utf-8")` matters and how UTF-8 vs legacy encodings garble text.
- **W4-D3｜Reading CSV/Excel safely (`dtype=str` & `strip()`)**: Preventing IDs/phone numbers/codes from losing leading zeros; stripping hidden whitespace in column headers.
- **W4-D4｜Writing structured outputs (`CSV` / `JSON` / `Excel`)**: `index=False`, multi-sheet writing with context managers (`with pd.ExcelWriter(...)`).
- **W4-D5｜Weekly Check-In**: Clean a synthetic CSV with messy headers and leading-zero IDs into a clean output file.

### Week 5: Errors, Exceptions & Defensive Validation
- **W5-D1｜Reading a Python Traceback bottom-up**: Distinguishing `SyntaxError` vs runtime exceptions (`KeyError`, `ValueError`, `FileNotFoundError`, `TypeError`).
- **W5-D2｜`try / except / finally` execution flow**: Why cleanup like `con.close()` belongs in `finally` (or a context manager), and why bare `except: pass` hides real bugs.
- **W5-D3｜Fail-fast input validation**: Checking file existence, `df.empty`, and missing required columns before silent miscalculation.
- **W5-D4｜Resilience for external I/O (APIs / web scraping)**: Timeouts, saving debug artifacts on failure, avoiding leaked secrets in logs.
- **W5-D5｜Weekly Check-In**: Add 3 input guards to a practice script and intentionally trigger each error to verify clear messages.

### Week 6: Modules, Environments, Configuration & Pipelines
- **W6-D1｜`import` is NOT copy-paste**: Module search path (`sys.path`), `sys.modules` caching, why you never name a file `pandas.py` or `json.py`.
- **W6-D2｜Virtual environments & dependencies**: What `.venv` isolates, `sys.executable`, `pyproject.toml` vs `requirements.txt`.
- **W6-D3｜Environment variables & secret hygiene**: `os.environ.get(...)` vs hardcoding credentials inside `.py` files.
- **W6-D4｜Why it works locally but fails in `cron` / schedulers**: `cwd`, `PATH`, missing env vars, subprocess exit codes (`returncode != 0`).
- **W6-D5｜Weekly Check-In**: Document exact run steps for a practice script and run it via explicit interpreter path.

---

## Phase 3: SQL/Databases, `pandas`, Excel Automation & Debugging (Weeks 7–9)

*(If the learner's codebase does not use SQL/DuckDB/Excel, swap Week 7–8 emphasis to their actual primary libraries such as Web APIs / Playwright / async I/O while keeping data modeling principles intact.)*

### Week 7: Relational Thinking, SQL & Analytical Databases
- **W7-D1｜Tables, primary keys & `read_only=True`**: Row vs columnar storage intuition and safe read-only querying.
- **W7-D2｜`SELECT / WHERE / GROUP BY / NULL`**: SQL three-valued logic (`= NULL` vs `IS NULL`), half-open date intervals `[start, end)`.
- **W7-D3｜`LEFT JOIN` unmatched detection vs 1-to-many row explosion**: Finding missing dimension keys (`WHERE right.key IS NULL`) and checking join uniqueness before aggregating.
- **W7-D4｜Time-window pitfalls**: Year-boundary bugs (`ISOYEAR` + `WEEK` vs plain `YEAR`), grace-period / cutoff filtering.
- **W7-D5｜Weekly Check-In**: Run 2 queries on a tiny in-memory/local synthetic SQLite or DuckDB database and verify row counts by hand.

### Week 8: `pandas` Execution Model, SQL↔pandas Division & Debugging
- **W8-D1｜`pandas` vs SQL engine boundaries**: What happens at 100K rows vs 50M rows; filtering/aggregating in SQL before reshaping in `pandas`.
- **W8-D2｜`groupby`, `merge`, `pivot` & null traps**: `pandas groupby(..., dropna=True)` vs SQL keeping `NULL` groups; avoiding chained indexing warnings.
- **W8-D3｜Loops vs vectorization vs `apply`**: When vectorization wins by 50x and when explicit loops are clearer.
- **W8-D4｜Layered debugging & spreadsheet formatting**: Logging `shape` / `dtypes` / `isna().sum()` checkpoints; automating clean Excel column widths/styles.
- **W8-D5｜Weekly Check-In**: Add step checkpoints and 2 data-integrity checks (row-count conservation / unmatched count) to a practice script.

### Week 9: Git Version Control & Maintainable Structure
- **W9-D1｜Git mental model**: Snapshots, working tree, staging area, and commits—replacing `_v2_final_copy.py`.
- **W9-D2｜`git status`, `git diff`, `git commit`**: Reading diffs to verify what actually changed.
- **W9-D3｜Safe rollback & small commits**: Undoing a broken edit cleanly before it snowballs.
- **W9-D4｜Four quality layers & refactoring**: Splitting a monolith script into `config / load / validate / transform / export`.
- **W9-D5｜Weekly Check-In**: Initialize Git in a practice folder and make 3 clean, scoped commits.

---

## Phase 4: Testing, Visualization & Desensitized Capstone (Weeks 10–12)

### Week 10: Testing Mindset & Edge Cases
- **W10-D1｜Why "no error" ≠ "right answer"**: Silent logic bugs (duplicate keys, unmapped categories, wrong date boundaries).
- **W10-D2｜`assert` & the 5 essential test cases**: Happy path, `None/NaN`, boundary values (0 / year rollover), malformed types, duplicate records.
- **W10-D3｜Lightweight unit testing (`pytest` or test runner)**: Isolating business rules into pure functions for 1-second verification.
- **W10-D4｜Idempotency**: Ensuring running a script twice produces the exact same output without duplicating rows.
- **W10-D5｜Weekly Check-In**: Write and pass 5 edge-case tests for one transformation function.

### Week 11: Data Visualization & Clear Communication
- **W11-D1｜Pick the chart from the question**: Trends, comparisons, and avoiding misleading dual-axis charts.
- **W11-D2｜Chart clarity**: Titles that state the takeaway, units, annotations, and clean zero handling.
- **W11-D3｜Generating clean static PNG or interactive HTML charts**: Minimal reproducible plotting code.
- **W11-D4｜Visual-to-table reconciliation**: Verifying chart labels match the underlying summary table (catching misaligned sort orders).
- **W11-D5｜Weekly Check-In**: Produce 1 synthetic chart + a 3-sentence factual takeaway.

### Week 12: End-to-End Desensitized Capstone & Next Steps
- **W12-D1｜Scope & synthetic schema**: Pick one workflow modeled after your real scripts and design a realistic synthetic dataset.
- **W12-D2｜Implement pipeline**: Synthetic input → load & validate → transform → export report/chart.
- **W12-D3｜Tests & README**: Add 5 automated edge-case checks and clear run instructions.
- **W12-D4｜Blind-spot review**: Audit remaining weak spots in `learner_profile.md` and plan the next learning cycle.
- **W12-D5｜Retrospective**: Summarize what you can now explain, read, edit, and debug independently.
