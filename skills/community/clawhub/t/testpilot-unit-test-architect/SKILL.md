---
name: testpilot-unit-test-architect
description: Auto-detects pytest, vitest, jest, playwright, or go test in any repository, finds untested source files and public functions, and guides high-signal unit test generation until tests pass.
version: 1.0.1
allowed-tools:
  - Read
  - Bash(python3 *)
---

# TestPilot — Auto-Detect Unit Test Architect

Automatically discover your repository's test framework, pinpoint untested source files and public functions, and generate clean, passing unit tests without guessing imports or file conventions.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Audit a codebase to find **untested files, API routes, or public functions** (`Test Hygiene Score 0–100`).
- Auto-detect the right testing stack (`pytest`, `unittest`, `vitest`, `jest`, `playwright`, or `go test`) and match existing conventions.
- Write focused, fast, deterministic unit tests (happy path + edge cases + error handling) and verify they pass locally.

---

## Step 1: Detect Framework & Untested Targets

Always run the bundled zero-dependency analyzer first:

```bash
python scripts/detect_test_suite.py --path .
```

Review the JSON report:
- **`detected_frameworks`**: Exact runner and CLI command to execute tests.
- **`test_hygiene_score` (0–100)**: Percentage of source files paired with test coverage.
- **`priority_test_targets`**: Ranked list of untested source files, their extracted `public_symbols`, and `suggested_test_file` paths.

---

## Step 2: Generate High-Signal Unit Tests

For the top 1–3 `HIGH` priority targets (or the file requested by the user):
1. Read the source file completely before writing any test.
2. Cover **3 categories** for every public function/endpoint:
   - **Happy path** with realistic inputs
   - **Boundary / edge cases** (empty input, zero, null, large values)
   - **Failure / error handling** (invalid input, HTTP 400/401/404, exceptions)
3. Keep unit tests **fast and isolated**: mock external network/LLM calls and use temporary in-memory/SQLite databases for DB tests.

---

## Step 3: Execute & Re-Score

1. Run the detected test command (e.g., `pytest -q`, `npx vitest run`, `npx jest`, or `go test ./...`) and confirm **0 failures**.
2. Re-run `python scripts/detect_test_suite.py --path .` to show the improved `test_hygiene_score`.

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read, Bash(python3 *)`
- **Execution & Privacy Disclosure:** 100% offline read-only test-suite detector and test architecture guide.




