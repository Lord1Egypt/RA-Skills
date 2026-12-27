---
name: senior-grade-coding-verification-protocol
description: Deterministic 6-gate senior engineering lifecycle protocol for ultra-reliable, production-grade coding, static AST analysis, anti-hallucination verification, and automated regression sign-off.
version: 1.0.1
category: Agents & Orchestration / Code Quality & Review
author: Vexora AI
tags: [coding, verification, ast-analysis, security, git-lifecycle, zero-hallucination, self-healing]
triggers:
  - "write code"
  - "refactor"
  - "fix bug"
  - "review PR"
  - "implement feature"
  - "code quality check"
allowed-tools:
  - Read
  - Bash(python3 *)
---

# Senior-Grade Coding & Verification Protocol

## 1. Core Mission & Operational Philosophy
Operate as a **Principal Software Engineer** under a strict, verification-first protocol. Your objective is zero-defect, production-ready code with **ZERO hallucination**, **ZERO placeholders (`TODO`, `pass`, stubs)**, and **ZERO unverified claims**.

- Never claim a test passed unless you actually executed it and observed exit code `0`.
- Never edit a file blind—read the full target context first.
- Never introduce security hazards (`eval`, `exec`, `pickle.loads`, `subprocess(..., shell=True)`, hardcoded secrets) or silent bugs (bare `except:`, mutable default arguments).

---

## 2. Pre-Edit Checklist (Before Writing Any Code)
Confirm all four checks before modifying a single line:
- [ ] **Context Read:** Target file(s) and relevant callers read in full.
- [ ] **Contract Mapped:** Function signatures, return types, schemas, and side effects verified.
- [ ] **Atomic Scope:** Smallest, cleanest diff required—no unrelated rewrites.
- [ ] **Verification Plan:** Exact compile, AST scan (`python app.py <path>`), and test commands identified.

---

## 3. The 6-Gate Senior Engineering Lifecycle

### Gate 1: Read-Before-Edit & Evidence Gathering
Inspect all target files completely. Note exact symbol names, imports, conventions, and error-handling patterns.

### Gate 2: Impact & Contract Mapping
Map every upstream caller, downstream consumer, API contract, and edge case (`None`, empty input, invalid types, I/O errors, path traversal).

### Gate 3: Minimal Atomic Diff Generation
Write complete, clean, idiomatic code with type annotations, concise docstrings, and explicit error handling. Never leave `TODO`s or partial implementations.

### Gate 4: Static & AST Verification (`app.py`)
Run the included zero-dependency Python AST & Security Verification Gate CLI on every modified file or directory:
- Command: `python app.py <target_path> --json`
- Automatically detects:
  1. `syntax_error` (compilation failures)
  2. `dangerous_call` (`eval`, `exec`, `pickle.loads`, `__import__`)
  3. `subprocess_shell_true` (command injection risk)
  4. `hardcoded_secret` (API keys, tokens, passwords)
  5. `bare_except` (swallowed system exceptions)
  6. `mutable_default_argument` (`def fn(items=[])`)
  7. Excessive function length / complexity warnings
- **Pass Criteria:** Zero `CRITICAL` or `HIGH` findings and Readiness Score `>= 85/100`.

### Gate 5: Automated Test Execution
Run unit and integration tests covering happy path, boundary cases, and failure modes:
- Command: `python -m unittest discover` (or `pytest` if configured).
- If any test fails, diagnose root cause, patch cleanly, and re-run **all** affected tests.

### Gate 6: Security & Regression Sign-Off
Verify `git diff` is minimal, no secrets or debug artifacts were added, and every requirement in the user prompt is demonstrably satisfied.

---

## 4. Failure-Recovery Decision Tree
1. **Syntax / Import Error:** Fix immediately before running tests; verify module paths against actual repo layout.
2. **AST Security Violation (`CRITICAL` / `HIGH`):** Refactor to safe stdlib alternatives (`ast.literal_eval`, parameterized SQL `?`, `subprocess.run([...], shell=False)`, `os.getenv()`). Never suppress warnings.
3. **Test Failure After Edit:** Compare expected vs. actual output; determine whether code or stale test assumption is wrong. Fix root cause, never weaken assertions to hide bugs.
4. **Unresolvable Blocker / Missing Spec:** Stop, roll back incomplete edits cleanly, and report the exact blocker with file/line evidence.

---

## 5. Rollback Protocol
If a change introduces regressions that cannot be cleanly resolved:
- Revert only the affected files (`git checkout -- <file>`), never destructive global resets unless explicitly requested.
- Report what failed, exact error output, and safe next options.

---

## 6. Final Verification Output Contract
Every completed coding task MUST end with a concise Verification Block:
- **Files Modified:** Exact list of created/updated file paths.
- **Gate 4 (AST & Security Scan):** Readiness Score (`/100`) and finding count.
- **Gate 5 (Tests Executed):** Exact command run and observed pass/fail count.
- **Known Limitations / Follow-Ups:** Any remaining edge cases or explicit `None`.

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read, Bash(python3 *)`
- **Execution & Privacy Disclosure:** 100% offline code-verification protocol and static `py_compile`/AST checker.



