---
name: systematic-debugging-root-cause-bug-to-pr-engine
description: Zero-dependency 4-phase systematic debugging and Bug-to-PR skill. Parses Python, Node.js, Go, and Java stack traces with automatic secret redaction, classifies failure taxonomy, scaffolds minimal regression tests, and generates GitHub PR Root-Cause Analysis (RCA) Markdown reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
tags:
  - debugging
  - root-cause-analysis
  - bug-to-pr
  - testing
  - engineering
  - stack-trace
author: Mohammad Nazir / Vexora AI
---

# Systematic Debugging & Root-Cause Bug-to-PR Engine

## 1. Overview & Role Split
The **Systematic Debugging & Root-Cause Bug-to-PR Engine** eliminates random trial-and-error patching by enforcing a deterministic 4-phase engineering protocol at **$0.00 cost** (Python 3.10+ standard library only).

- **AI Agent Role:** Reproduces the bug, inspects the offending source frame, formulates hypotheses, writes the minimal fix, and verifies all tests pass.
- **Bundled Python CLI (`app.py`):** Offline utility that redacts secrets from stack traces, extracts root frames across Python/Node.js/Go/Java, classifies failure taxonomy, scaffolds minimal regression tests (`unittest` / `node:test`), and generates structured PR Root-Cause Analysis (RCA) Markdown reports.

---

## 2. Iron Laws of Systematic Debugging
1. **Reproduce Before Patching:** Never modify source code until you have a reproducible failing case or verified root stack frame.
2. **Max 3 Hypothesis Pivots:** If 3 consecutive hypotheses fail verification, stop patching and escalate to an architectural review.
3. **Automatic Secret Redaction:** Every stack trace and log snippet is scrubbed for API keys, Bearer tokens, credentials, and private keys before analysis or PR reporting.
4. **Regression Test Mandatory:** Every bug fix ships with a minimal regression test that fails before the fix and passes after.

---

## 3. The 4-Phase Debugging Protocol
1. **Phase 1 — Reproduce:** Capture the exact failing command and raw stack trace; run `python app.py analyze-trace --text "<trace>" --json`.
2. **Phase 2 — Isolate:** Inspect the extracted `root_frame` (`file`, `line`, `function`), classify the failure category, and test the #1 ranked hypothesis.
3. **Phase 3 — Fix & Regression Test:** Generate a minimal failing test with `python app.py scaffold-test`, apply the smallest targeted fix, and confirm the test flips from FAIL to PASS.
4. **Phase 4 — Verify & Bug-to-PR RCA:** Run the full test suite and generate a review-ready PR Root-Cause Analysis report with `python app.py generate-pr-rca`.

---

## 4. Failure Taxonomy Matrix

| Failure Category | Common Error Types | Default Severity | Primary Investigation Focus |
| :--- | :--- | :--- | :--- |
| **Null/Type** | `TypeError`, `AttributeError`, `ReferenceError`, `NullPointerException` | Medium | Missing null guards, schema mismatch, unexpected `None`/`undefined`. |
| **Import/Dependency** | `ImportError`, `ModuleNotFoundError`, `NameError` | Medium | Circular imports, missing package/path, wrong virtualenv. |
| **Concurrency/Lock** | `DeadlockError`, `OperationalError: database is locked`, `ThreadError` | High | Unclosed DB handles, shared mutable state, lock ordering. |
| **Network/Timeout** | `ConnectionError`, `TimeoutError`, `HTTPError`, `ECONNREFUSED` | High | Upstream outage, DNS/firewall block, missing retry/backoff. |
| **Permission/IO** | `PermissionError`, `FileNotFoundError`, `OSError`, `EACCES` | High | Sandbox boundaries, missing directories, file locks. |
| **Syntax/Config** | `SyntaxError`, `KeyError`, `ValueError`, `JSONDecodeError` | Low–Medium | Malformed input/config, missing env vars, unescaped quotes. |

---

## 5. Exact CLI Execution Commands (`app.py`)
1. **Analyze a stack trace (file or inline text) with automatic secret redaction:**
   `python app.py analyze-trace ./error.log --json`
   `python app.py analyze-trace --text "Traceback..." --json`
2. **Scaffold a minimal regression test (`python` or `javascript`):**
   `python app.py scaffold-test --bug-id "BUG-142" --summary "Handle null payload in parser" --language python --function parse_payload --output test_bug_142.py`
3. **Generate a GitHub PR Root-Cause Analysis (RCA) Markdown report:**
   `python app.py generate-pr-rca --bug-id "BUG-142" --root-cause "parse_payload assumed dict input when None was passed" --fix-summary "Added explicit None guard returning empty dict" --verification "python -m unittest test_bug_142.py" --output PR_RCA.md`
4. **Run the built-in 5-case isolated self-test suite:**
   `python app.py self-test`

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read`, `Write`, `Bash(python3 *)`
- **Network Access:** None (`100%` offline Python 3.10+ standard library).
- **Secret Protection:** Automatically redacts API keys (`sk-`, `gsk_`, `ghp_`, `AKIA`, `AIza`), Bearer tokens, Basic Auth URLs, PEM private keys, and `password=`/`token=` assignments before returning analysis or writing PR reports.
- **Isolated Self-Tests:** All self-test artifacts run strictly inside `tempfile.TemporaryDirectory()`.
