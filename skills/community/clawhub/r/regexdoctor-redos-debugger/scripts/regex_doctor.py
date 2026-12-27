#!/usr/bin/env python3
"""
RegexDoctor — Local Regex Debugger, ReDoS Safety & Test-Case Verifier
Zero-dependency Python 3 engine that validates regex syntax, detects catastrophic
backtracking / ReDoS anti-patterns (nested quantifiers, overlapping alternations,
unbounded wildcards), measures match execution time on adversarial inputs,
and verifies positive/negative test cases. Outputs a 0-100 Regex Safety Score.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from typing import Any


NESTED_QUANTIFIER_RE = re.compile(r"\((?:[^()\\]|\\.)*[+*](?:[^()\\]|\\.)*\)[+*{]")
STAR_HEIGHT_RE = re.compile(r"(?:\.\*|\.\+){2,}")
OVERLAP_ALT_RE = re.compile(r"\(([^()|]+)\|([^()|]+)\)[+*]")


def analyze_regex(pattern: str, flags_str: str = "", should_match: list[str] | None = None, should_not_match: list[str] | None = None) -> dict[str, Any]:
    flags = 0
    if "i" in flags_str:
        flags |= re.IGNORECASE
    if "m" in flags_str:
        flags |= re.MULTILINE
    if "s" in flags_str:
        flags |= re.DOTALL

    findings: list[dict[str, Any]] = []

    try:
        compiled = re.compile(pattern, flags)
    except re.error as exc:
        return {
            "pattern": pattern,
            "valid_syntax": False,
            "syntax_error": str(exc),
            "safety_score": 0,
            "verdict": "INVALID_REGEX",
            "findings": [{"rule_id": "REG-000", "severity": "CRITICAL", "issue": f"Regex compilation failed: {exc}", "fix": "Fix unmatched parentheses, brackets, or invalid escape sequences."}],
        }

    # 1. Static ReDoS heuristics
    if NESTED_QUANTIFIER_RE.search(pattern):
        findings.append({
            "rule_id": "REG-001",
            "severity": "CRITICAL",
            "issue": "Nested quantifier detected (e.g., `(a+)+`, `(\\w+)*`) — classic exponential ReDoS vulnerability.",
            "fix": "Flatten nested quantifiers (e.g., use `a+` or atomic/possessive character classes instead of `(a+)+`).",
        })

    if STAR_HEIGHT_RE.search(pattern):
        findings.append({
            "rule_id": "REG-002",
            "severity": "HIGH",
            "issue": "Adjacent unbounded wildcards (`.*.*` or `.+.+`) cause polynomial O(n^2) backtracking on non-matching input.",
            "fix": "Replace `.*` with negated character classes like `[^\\n,]*` or explicit length bounds `{0,200}`.",
        })

    alt_m = OVERLAP_ALT_RE.search(pattern)
    if alt_m:
        a, b = alt_m.group(1), alt_m.group(2)
        if a in b or b in a:
            findings.append({
                "rule_id": "REG-003",
                "severity": "CRITICAL",
                "issue": f"Overlapping repeated alternation `({a}|{b})+` triggers exponential backtracking.",
                "fix": "Make alternation branches mutually exclusive or rewrite with a character class.",
            })

    if not (pattern.startswith("^") or pattern.startswith("\\A")) and not (pattern.endswith("$") or pattern.endswith("\\Z")):
        findings.append({
            "rule_id": "REG-004",
            "severity": "LOW",
            "issue": "Unanchored pattern — fine for `search()`, but risky for full-string validation (emails, IDs, slugs).",
            "fix": "Add `^...$` (or use `re.fullmatch()`) when validating entire input fields.",
        })

    # 2. Safe micro-benchmark on short adversarial probe (bounded length=22 so it never hangs)
    probe = "a" * 22 + "!"
    t0 = time.perf_counter()
    compiled.search(probe)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 3)
    if elapsed_ms > 25.0:
        findings.append({
            "rule_id": "REG-005",
            "severity": "CRITICAL",
            "issue": f"Adversarial probe (23 chars) took {elapsed_ms}ms — confirms catastrophic backtracking.",
            "fix": "Refactor pattern to eliminate ambiguous repetition before exposing to untrusted user input.",
        })

    # 3. Verify positive & negative test cases
    test_results = []
    failed_tests = 0
    for sample in (should_match or []):
        matched = bool(compiled.search(sample))
        if not matched:
            failed_tests += 1
        test_results.append({"input": sample, "expected": True, "actual": matched, "passed": matched})
    for sample in (should_not_match or []):
        matched = bool(compiled.search(sample))
        ok = not matched
        if not ok:
            failed_tests += 1
        test_results.append({"input": sample, "expected": False, "actual": matched, "passed": ok})

    penalties = {"CRITICAL": 35, "HIGH": 20, "MEDIUM": 10, "LOW": 4}
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - sum(counts[k] * penalties[k] for k in counts) - failed_tests * 15)

    if counts["CRITICAL"] > 0 or score < 55:
        verdict = "REDOS_DANGER"
    elif failed_tests > 0 or counts["HIGH"] > 0 or score < 85:
        verdict = "NEEDS_HARDENING"
    else:
        verdict = "SAFE_AND_VERIFIED"

    return {
        "pattern": pattern,
        "flags": flags_str,
        "valid_syntax": True,
        "groups_count": compiled.groups,
        "probe_elapsed_ms": elapsed_ms,
        "test_cases": test_results,
        "safety_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="RegexDoctor — Local Regex Debugger & ReDoS Safety Verifier")
    parser.add_argument("--pattern", required=True, help="Regular expression pattern to audit")
    parser.add_argument("--flags", default="", help="Optional flags: i, m, s")
    parser.add_argument("--match", action="append", default=[], help="Sample string that SHOULD match (repeatable)")
    parser.add_argument("--no-match", action="append", default=[], help="Sample string that should NOT match (repeatable)")
    args = parser.parse_args()

    report = analyze_regex(args.pattern, flags_str=args.flags, should_match=args.match, should_not_match=args.no_match)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
