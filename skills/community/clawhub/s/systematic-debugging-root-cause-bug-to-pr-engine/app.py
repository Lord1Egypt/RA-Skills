#!/usr/bin/env python3
"""
Systematic Debugging & Root-Cause Bug-to-PR Engine CLI
Author: Mohammad Nazir / Vexora AI
License: MIT / Zero-Cost Standard Library Python 3.10+ ($0.00)
"""

import argparse
import datetime
import json
import os
import re
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

VERSION = "1.0.0"

SECRET_PATTERNS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"-----BEGIN [A-Z ]+ PRIVATE KEY-----[\s\S]*?-----END [A-Z ]+ PRIVATE KEY-----"), "[REDACTED_PRIVATE_KEY]"),
    (re.compile(r"\b(?:sk-(?:proj-|live-|ant-|test-)?[A-Za-z0-9_\-]{12,}|gsk_[A-Za-z0-9]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_\-]{25,})\b"), "[REDACTED_KEY]"),
    (re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9_\-\.]{10,}"), r"\1[REDACTED_TOKEN]"),
    (re.compile(r"(?i)(https?://)[^:\s/@]+:[^@\s/]+@"), r"\1[REDACTED]:[REDACTED]@"),
    (re.compile(r"(?i)\b(api[_-]?key|secret[_-]?key|token|password|passwd|pwd)(\s*[:=]\s*['\"]?)([^'\"\s,;]{6,})"), r"\1\2[REDACTED]"),
]

FAILURE_TAXONOMY: Dict[str, List[str]] = {
    "Null/Type": ["TypeError", "AttributeError", "NullPointerException", "ReferenceError", "Cannot read properties of undefined", "NoneType"],
    "Import/Dependency": ["ImportError", "ModuleNotFoundError", "NameError", "Cannot find module", "ClassNotFoundException"],
    "Concurrency/Lock": ["DeadlockError", "database is locked", "LockError", "ThreadError", "NoSessionContext", "race condition"],
    "Network/Timeout": ["ConnectionError", "TimeoutError", "HTTPError", "URLError", "ECONNREFUSED", "ETIMEDOUT", "socket.timeout"],
    "Permission/IO": ["PermissionError", "FileNotFoundError", "OSError", "EACCES", "ENOENT", "Access is denied"],
    "Syntax/Config": ["SyntaxError", "IndentationError", "KeyError", "ValueError", "JSONDecodeError", "ConfigurationError"],
}

HYPOTHESIS_BANK: Dict[str, Tuple[str, List[str], List[str]]] = {
    "Null/Type": (
        "Medium",
        [
            "An upstream function returned None/undefined without a defensive null guard.",
            "Input payload schema drifted from the expected field type.",
            "Optional key or attribute accessed before initialization.",
        ],
        [
            "Add explicit type/None assertion at the root frame entry point.",
            "Write a minimal regression test passing None / malformed input.",
        ],
    ),
    "Import/Dependency": (
        "Medium",
        [
            "Circular import between two modules initialized at top-level.",
            "Required dependency missing from active virtual environment or node_modules.",
            "Incorrect relative import path or sys.path working directory.",
        ],
        [
            "Convert top-level cross-module imports into lazy function-level imports.",
            "Verify active interpreter PATH and installed package manifest.",
        ],
    ),
    "Concurrency/Lock": (
        "High",
        [
            "Database or file handle left unclosed (e.g., SQLite connection without contextlib.closing).",
            "UI or shared state mutated from a background worker thread without a lock.",
            "Contended lock acquired in inconsistent order across threads.",
        ],
        [
            "Wrap resource handles in contextlib.closing() / try-finally cleanup.",
            "Serialize shared state updates with threading.Lock() and flush on main thread.",
        ],
    ),
    "Network/Timeout": (
        "High",
        [
            "Upstream API endpoint unreachable, rate-limited, or blocked by egress policy.",
            "Missing request timeout or exponential backoff retry on transient 5xx errors.",
            "Expired or malformed authentication header.",
        ],
        [
            "Verify DNS/TLS reachability and inspect HTTP status code + retry-after headers.",
            "Add bounded timeout + exponential backoff retry with jitter.",
        ],
    ),
    "Permission/IO": (
        "High",
        [
            "Process lacks read/write permission or sandbox blocks access outside workspace.",
            "Parent directory does not exist prior to file write.",
            "File is locked by another process on Windows.",
        ],
        [
            "Ensure target directory exists via Path.mkdir(parents=True, exist_ok=True).",
            "Verify OS permissions and close open file descriptors before rename/delete.",
        ],
    ),
    "Syntax/Config": (
        "Low",
        [
            "Malformed JSON/YAML, unescaped quote, or missing required dictionary key.",
            "Missing environment variable or misconfigured default value.",
            "Invalid regex or CLI argument flag mismatch.",
        ],
        [
            "Run python -m py_compile on affected files and validate config schema.",
            "Replace direct dict[key] indexing with .get() and explicit validation.",
        ],
    ),
}


def redact_secrets(text: str) -> str:
    """Scrub API keys, Bearer tokens, credentials, and private keys from text."""
    if not text:
        return ""
    sanitized = text
    for pattern, repl in SECRET_PATTERNS:
        sanitized = pattern.sub(repl, sanitized)
    return sanitized


def parse_stack_trace(raw_trace: str) -> Dict[str, Any]:
    """Parse Python, Node.js, Go, or Java stack traces after automatic secret redaction."""
    clean_trace = redact_secrets(raw_trace)
    lines = [ln.rstrip() for ln in clean_trace.splitlines() if ln.strip()]

    frames: List[Dict[str, Any]] = []
    # Python frames: File "path.py", line 42, in func_name
    py_frame = re.compile(r'File\s+"([^"]+)",\s+line\s+(\d+),\s+in\s+(.+)')
    # Node/JS frames: at funcName (/path/file.js:42:10) or at /path/file.js:42:10
    js_frame = re.compile(r"at\s+(?:([^\s(]+)\s+\()?([^():\s]+):(\d+)(?::\d+)?\)?")
    # Java frames: at com.pkg.Class.method(File.java:42)
    java_frame = re.compile(r"at\s+([\w.$]+)\(([^():]+):(\d+)\)")
    # Go frames: /path/file.go:42 +0x...
    go_frame = re.compile(r"([^\s:]+\.go):(\d+)")

    for ln in lines:
        m_py = py_frame.search(ln)
        if m_py:
            frames.append({"file": m_py.group(1), "line": int(m_py.group(2)), "function": m_py.group(3).strip()})
            continue
        m_java = java_frame.search(ln)
        if m_java:
            frames.append({"file": m_java.group(2), "line": int(m_java.group(3)), "function": m_java.group(1).strip()})
            continue
        m_go = go_frame.search(ln)
        if m_go:
            frames.append({"file": m_go.group(1), "line": int(m_go.group(2)), "function": "<go-frame>"})
            continue
        m_js = js_frame.search(ln)
        if m_js:
            frames.append({
                "file": m_js.group(2),
                "line": int(m_js.group(3)),
                "function": (m_js.group(1) or "<anonymous>").strip(),
            })

    # Extract error type and message from final/first error line
    error_type = "UnknownError"
    error_message = lines[-1] if lines else "Empty stack trace"
    err_re = re.compile(r"^([A-Za-z_][\w.]*(?:Error|Exception|Fault|Panic))(?::\s*(.*))?$")
    for candidate in reversed(lines):
        m_err = err_re.match(candidate.strip())
        if m_err:
            error_type = m_err.group(1)
            error_message = (m_err.group(2) or candidate).strip()
            break
    else:
        for candidate in lines:
            m_err = err_re.match(candidate.strip())
            if m_err:
                error_type = m_err.group(1)
                error_message = (m_err.group(2) or candidate).strip()
                break

    combined = f"{error_type} {error_message} {clean_trace}".lower()
    failure_category = "Syntax/Config"
    for cat, keywords in FAILURE_TAXONOMY.items():
        if any(kw.lower() in combined for kw in keywords):
            failure_category = cat
            break

    severity, hypotheses, next_steps = HYPOTHESIS_BANK[failure_category]
    root_frame = frames[-1] if frames else {"file": "<unknown>", "line": 0, "function": "<unknown>"}

    return {
        "error_type": error_type,
        "error_message": error_message,
        "failure_category": failure_category,
        "severity": severity,
        "root_frame": root_frame,
        "frame_count": len(frames),
        "frames": frames,
        "secrets_redacted": clean_trace != raw_trace,
        "hypotheses": hypotheses,
        "next_verification_steps": next_steps,
        "sanitized_trace": clean_trace,
    }


def scaffold_regression_test(
    bug_id: str,
    summary: str,
    language: str = "python",
    function_name: str = "target_function",
) -> str:
    """Generate a clean, runnable minimal regression test scaffold."""
    safe_id = re.sub(r"[^a-zA-Z0-9_]+", "_", bug_id.strip().lower()).strip("_") or "bug_fix"
    clean_summary = redact_secrets(summary).replace('"', "'")
    clean_fn = re.sub(r"[^a-zA-Z0-9_]+", "_", function_name.strip()) or "target_function"

    if language.lower() == "javascript":
        return (
            f'// Regression Test for {bug_id}: {clean_summary}\n'
            f'import test from "node:test";\n'
            f'import assert from "node:assert/strict";\n\n'
            f'function {clean_fn}(input) {{\n'
            f'  if (input === null || input === undefined) return {{ ok: false, reason: "empty_input" }};\n'
            f'  return {{ ok: true, value: input }};\n'
            f'}}\n\n'
            f'test("{safe_id}: {clean_summary}", () => {{\n'
            f'  const res = {clean_fn}(null);\n'
            f'  assert.equal(res.ok, false);\n'
            f'  const valid = {clean_fn}("sample");\n'
            f'  assert.equal(valid.ok, true);\n'
            f'}});\n'
        )

    return (
        f'"""Regression Test for {bug_id}: {clean_summary}"""\n\n'
        f"import unittest\n\n\n"
        f"def {clean_fn}(payload):\n"
        f'    """Minimal guard harness — replace with import from target module."""\n'
        f"    if payload is None:\n"
        f'        return {{"ok": False, "reason": "empty_input"}}\n'
        f'    return {{"ok": True, "value": payload}}\n\n\n'
        f"class TestRegression_{safe_id}(unittest.TestCase):\n"
        f"    def test_{safe_id}_handles_edge_case(self) -> None:\n"
        f"        res = {clean_fn}(None)\n"
        f'        self.assertFalse(res["ok"])\n'
        f'        ok_res = {clean_fn}("valid")\n'
        f'        self.assertTrue(ok_res["ok"])\n\n\n'
        f'if __name__ == "__main__":\n'
        f"    unittest.main()\n"
    )


def generate_pr_rca(
    bug_id: str,
    root_cause: str,
    fix_summary: str,
    verification: str,
) -> str:
    """Generate an enterprise Bug-to-PR Root-Cause Analysis (RCA) Markdown report."""
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return (
        f"# Bug-to-PR Root-Cause Analysis — {redact_secrets(bug_id)}\n\n"
        f"- **Generated:** {now}\n"
        f"- **Protocol:** 4-Phase Systematic Debugging (Reproduce -> Isolate -> Fix + Test -> Verify)\n\n"
        f"## 1. Root Cause\n{redact_secrets(root_cause)}\n\n"
        f"## 2. Minimal Fix Summary\n{redact_secrets(fix_summary)}\n\n"
        f"## 3. Verification & Regression Plan\n"
        f"- **Verification Command:** `{redact_secrets(verification)}`\n"
        f"- **Status:** Pending reviewer / CI verification (attach command output below).\n\n"
        f"## 4. Pre-Merge Checklist (Complete Before Merging)\n"
        f"- [ ] Failure reproduced prior to patching\n"
        f"- [ ] Secrets & tokens scrubbed from all logs/tracebacks\n"
        f"- [ ] Minimal regression test verified passing in CI\n"
        f"- [ ] Full syntax & unit test suite green\n"
    )


def run_self_tests() -> bool:
    """Run 5 deterministic isolated tests inside tempfile.TemporaryDirectory()."""
    print("[-] Running Systematic Debugging Engine Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory(prefix="vexora_debug_test_") as tmpdir:
        # Test 1: Python traceback root-frame extraction
        py_tb = (
            'Traceback (most recent call last):\n'
            '  File "services/billing.py", line 88, in compute_tax\n'
            '    return amount * rate["vat"]\n'
            "KeyError: 'vat'\n"
        )
        r1 = parse_stack_trace(py_tb)
        t1 = (
            r1["error_type"] == "KeyError"
            and r1["root_frame"]["file"] == "services/billing.py"
            and r1["root_frame"]["line"] == 88
            and r1["failure_category"] == "Syntax/Config"
        )
        print(f"  [1] Python Traceback Parse   : {'PASS' if t1 else 'FAIL'} ({r1['error_type']} @ line {r1['root_frame']['line']})")

        # Test 2: Node.js traceback parsing
        js_tb = (
            "TypeError: Cannot read properties of undefined (reading 'id')\n"
            "    at handleCheckout (src/checkout.js:142:18)\n"
        )
        r2 = parse_stack_trace(js_tb)
        t2 = r2["error_type"] == "TypeError" and r2["failure_category"] == "Null/Type" and r2["root_frame"]["line"] == 142
        print(f"  [2] Node.js Traceback Parse  : {'PASS' if t2 else 'FAIL'} ({r2['failure_category']} @ line {r2['root_frame']['line']})")

        # Test 3: Automatic Secret Redaction
        sec_tb = "ConnectionError: Failed with api_key='REDACTED-SECRET' and Bearer eyJhbGciOiJIUzI1NiJ9.secret"
        r3 = parse_stack_trace(sec_tb)
        t3 = (
            r3["secrets_redacted"] is True
            and "REDACTED-SECRET" not in r3["sanitized_trace"]
            and "eyJhbGciOiJIUzI1NiJ9" not in r3["sanitized_trace"]
        )
        print(f"  [3] Secret Redaction Check   : {'PASS' if t3 else 'FAIL'} (Redacted: {r3['secrets_redacted']})")

        # Test 4: Python & JS Regression Test Scaffolding
        py_test_code = scaffold_regression_test("BUG-101", "Handle None payload", "python", "parse_item")
        js_test_code = scaffold_regression_test("BUG-102", "Handle null user", "javascript", "getUser")
        py_test_path = os.path.join(tmpdir, "test_bug_101.py")
        with open(py_test_path, "w", encoding="utf-8") as f:
            f.write(py_test_code)
        t4 = os.path.isfile(py_test_path) and "unittest.TestCase" in py_test_code and "node:test" in js_test_code
        print(f"  [4] Regression Scaffold Gen  : {'PASS' if t4 else 'FAIL'} (Python + JS valid)")

        # Test 5: PR RCA Markdown Report Generation
        rca_md = generate_pr_rca(
            "BUG-101",
            "Missing None guard in parse_item",
            "Added explicit None check returning empty dict",
            "python -m unittest test_bug_101.py",
        )
        rca_path = os.path.join(tmpdir, "PR_RCA.md")
        with open(rca_path, "w", encoding="utf-8") as f:
            f.write(rca_md)
        t5 = os.path.isfile(rca_path) and "BUG-101" in rca_md and "Root Cause" in rca_md
        print(f"  [5] PR RCA Markdown Report   : {'PASS' if t5 else 'FAIL'} ({len(rca_md)} chars)")

        return all([t1, t2, t3, t4, t5])


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Systematic Debugging & Root-Cause Bug-to-PR Engine (Vexora AI)",
        prog="app.py",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # analyze-trace
    p_an = subparsers.add_parser("analyze-trace", help="Analyze a stack trace file or inline text with secret redaction")
    p_an.add_argument("path", nargs="?", help="Optional path to stack trace file")
    p_an.add_argument("--text", type=str, help="Inline stack trace text")
    p_an.add_argument("--json", action="store_true", help="Output structured JSON")

    # scaffold-test
    p_sc = subparsers.add_parser("scaffold-test", help="Generate a minimal regression test scaffold")
    p_sc.add_argument("--bug-id", required=True, help="Bug/issue identifier (e.g. BUG-142)")
    p_sc.add_argument("--summary", required=True, help="Short bug summary")
    p_sc.add_argument("--language", choices=["python", "javascript"], default="python", help="Target language")
    p_sc.add_argument("--function", dest="function_name", default="target_function", help="Target function name")
    p_sc.add_argument("--output", type=str, help="Optional output file path")

    # generate-pr-rca
    p_rca = subparsers.add_parser("generate-pr-rca", help="Generate a GitHub PR Root-Cause Analysis Markdown report")
    p_rca.add_argument("--bug-id", required=True, help="Bug/issue identifier")
    p_rca.add_argument("--root-cause", required=True, help="Verified root cause description")
    p_rca.add_argument("--fix-summary", required=True, help="Minimal fix summary")
    p_rca.add_argument("--verification", required=True, help="Verification command run")
    p_rca.add_argument("--output", type=str, help="Optional output Markdown path")

    # self-test
    subparsers.add_parser("self-test", help="Run built-in 5-case isolated self-test suite")

    args = parser.parse_args()

    if args.command == "analyze-trace":
        raw = ""
        if args.text:
            raw = args.text
        elif args.path:
            if not os.path.isfile(args.path):
                print(f"Error: Trace file not found: {args.path}", file=sys.stderr)
                sys.exit(1)
            with open(args.path, "r", encoding="utf-8", errors="ignore") as f:
                raw = f.read()
        else:
            print("Error: Provide a trace file path or --text.", file=sys.stderr)
            sys.exit(1)

        res = parse_stack_trace(raw)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"[{res['severity'].upper()}] {res['error_type']} ({res['failure_category']})")
            print(f"Root Frame : {res['root_frame']['file']}:{res['root_frame']['line']} in {res['root_frame']['function']}")
            print(f"Message    : {res['error_message']}")
            print("Hypotheses :")
            for i, h in enumerate(res["hypotheses"], 1):
                print(f"  {i}. {h}")
        sys.exit(0)

    elif args.command == "scaffold-test":
        code = scaffold_regression_test(args.bug_id, args.summary, args.language, args.function_name)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(code)
            print(f"Regression test written to: {args.output}")
        else:
            print(code)
        sys.exit(0)

    elif args.command == "generate-pr-rca":
        md = generate_pr_rca(args.bug_id, args.root_cause, args.fix_summary, args.verification)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(md)
            print(f"PR RCA report written to: {args.output}")
        else:
            print(md)
        sys.exit(0)

    elif args.command == "self-test":
        ok = run_self_tests()
        if ok:
            print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
            sys.exit(0)
        print("\n[-] One or more self-tests failed! EXIT CODE 1.")
        sys.exit(1)

    else:
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
