---
name: regexdoctor-redos-debugger
description: Debug regular expressions locally, detect catastrophic ReDoS backtracking patterns, benchmark adversarial inputs, and verify positive/negative test cases.
version: 1.0.1
allowed-tools:
  - Read
  - Bash(python3 *)
---

# RegexDoctor — Local Regex Debugger, ReDoS Safety & Test-Case Verifier

Never ship a broken or CPU-freezing regular expression to production. RegexDoctor runs a deterministic, zero-dependency Python 3 analyzer (`scripts/regex_doctor.py`) locally to validate syntax, catch ReDoS vulnerabilities (`(a+)+`, overlapping alternations, adjacent wildcards), time an adversarial probe, and verify positive/negative test cases.

## When to Use This Skill
- Writing or reviewing validation regexes for emails, URLs, slugs, passwords, or log parsers.
- Investigating slow API endpoints or security scanner alerts for ReDoS (Regular Expression Denial of Service).
- Verifying that a regex matches all valid edge cases and rejects malicious or malformed inputs.

## Workflow
1. Run the deterministic regex auditor with sample positive and negative test cases:
   ```bash
   python scripts/regex_doctor.py --pattern "<regex>" --match "valid-sample" --no-match "bad-sample"
   ```
2. Inspect the **0–100 Regex Safety Score**, verdict (`SAFE_AND_VERIFIED`, `NEEDS_HARDENING`, or `REDOS_DANGER`), `probe_elapsed_ms`, and `test_cases`.
3. If `REDOS_DANGER` or test failures appear, rewrite the regex using linear-time negated character classes (`[^...]+`), explicit bounds (`{1,64}`), and anchors (`^...$`), then re-run `regex_doctor.py` until it scores `SAFE_AND_VERIFIED`.

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read, Bash(python3 *)`
- **Execution & Privacy Disclosure:** 100% offline read-only regular-expression ReDoS complexity analyzer.




