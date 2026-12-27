"""
Test Runner Detector, Traceback Compressor & Diff Guardrail for gemma4-dev.

Pure-Python, zero-subprocess verification helper with three CLI modes:
  1. --detect --workspace <dir> [--target <path>] [-k <expr>]:
     Detects the project test ecosystem (pytest, unittest, phpunit, composer,
     npm, cargo, go) and outputs recommended stage1_cmd and stage2_cmd strings
     for the host agent shell to execute under host permissions.
  2. --compress --exit-code <int> [--input <file>]:
     Compresses verbose test output into a compact digest, strictly preserving
     passed = (exit_code == 0) and flagging dependency_error when missing
     modules appear in failed output.
  3. --diff - (or --diff <file>):
     Validates unified git diffs against protected test/config paths.
"""

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional, Pattern, Set, Union

PROTECTED_PATTERNS: List[Pattern[str]] = [
    re.compile(r"^tests(?:/|$)", re.IGNORECASE),
    re.compile(r"/tests(?:/|$)", re.IGNORECASE),
    re.compile(r"(?:^|/)test_[^/]+\.py$", re.IGNORECASE),
    re.compile(r"(?:^|/)[^/]+_test\.py$", re.IGNORECASE),
    re.compile(r"(?:^|/)conftest\.py$", re.IGNORECASE),
    re.compile(r"(?:^|/)pytest\.ini$", re.IGNORECASE),
    re.compile(r"(?:^|/)pyproject\.toml$", re.IGNORECASE),
]

MISSING_MODULE_RE = re.compile(
    r"(?:ModuleNotFoundError|ImportError): No module named ['\"]([^'\"]+)['\"]"
)


def is_protected_file(path_str: str) -> bool:
    """Checks whether a given file path belongs to a protected test or config file."""
    norm_path = path_str.replace("\\", "/").strip().lstrip("/")
    return any(pattern.search(norm_path) for pattern in PROTECTED_PATTERNS)


def validate_clean_diff(diff_text: str) -> Dict[str, Any]:
    """
    Inspects a unified git diff string and detects if any modified file touches protected paths:
    test_*.py, *_test.py, tests/, conftest.py, pytest.ini, pyproject.toml.
    """
    if not diff_text:
        return {
            "is_clean": True,
            "modified_files": [],
            "protected_violations": [],
            "patch_size": 0,
        }

    patch_size = len(diff_text.encode("utf-8"))
    modified_files: List[str] = []
    seen: Set[str] = set()

    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            parts = line.split()
            if len(parts) >= 4:
                b_path = parts[3]
                if b_path.startswith("b/") or b_path.startswith("a/"):
                    b_path = b_path[2:]
                if b_path and b_path != "/dev/null" and b_path not in seen:
                    seen.add(b_path)
                    modified_files.append(b_path)
        elif line.startswith("+++ "):
            parts = line.split()
            if len(parts) >= 2:
                b_path = parts[1]
                if b_path.startswith("b/"):
                    b_path = b_path[2:]
                if b_path and b_path != "/dev/null" and b_path not in seen:
                    seen.add(b_path)
                    modified_files.append(b_path)
        elif line.startswith("--- "):
            parts = line.split()
            if len(parts) >= 2:
                a_path = parts[1]
                if a_path.startswith("a/"):
                    a_path = a_path[2:]
                if a_path and a_path != "/dev/null" and a_path not in seen:
                    seen.add(a_path)
                    modified_files.append(a_path)

    protected_violations = [f for f in modified_files if is_protected_file(f)]
    return {
        "is_clean": len(protected_violations) == 0,
        "modified_files": modified_files,
        "protected_violations": protected_violations,
        "patch_size": patch_size,
    }


def compress_pytest_output(raw_output: str, max_lines: int = 40) -> str:
    """
    Extracts the FAILURES / ERRORS section, failing 'E   ...' assertion lines,
    file:line references, and the final summary line from verbose pytest output.
    Strips internal framework stack frames and caps output to max_lines.
    """
    if not raw_output or not raw_output.strip():
        return ""

    lines = raw_output.splitlines()

    summary_line = ""
    for line in reversed(lines):
        line_s = line.strip()
        if re.search(r"={2,}\s+.*(?:passed|failed|error|skipped|xfailed).*\s+={2,}", line_s, re.IGNORECASE):
            summary_line = line_s
            break
        if line_s.startswith("=") and line_s.endswith("="):
            summary_line = line_s
            break

    failing_lines = [l for l in lines if l.startswith("FAILED ") or l.startswith("ERROR ")]

    extracted: List[str] = []
    in_failure_section = False
    in_summary_info = False

    failure_header_re = re.compile(r"^={2,}\s+(?:FAILURES|ERRORS)\s+={2,}")
    section_break_re = re.compile(r"^={2,}\s+.*\s+={2,}")
    test_header_re = re.compile(r"^_{2,}\s+.*\s+_{2,}")
    location_re = re.compile(r"^(?:[\w.-]+/)*[\w.-]+\.py:\d+:")
    framework_frame_re = re.compile(r"(?:/site-packages/|/_pytest/|/pluggy/|/dist-packages/|/lib/python\d)")

    for line in lines:
        line_str = line.rstrip()

        if failure_header_re.search(line_str):
            in_failure_section = True
            extracted.append(line_str)
            continue

        if "short test summary info" in line_str.lower():
            in_summary_info = True
            in_failure_section = False
            extracted.append(line_str)
            continue

        if in_summary_info:
            if line_str.startswith("FAILED ") or line_str.startswith("ERROR "):
                extracted.append(line_str)
            elif section_break_re.search(line_str):
                in_summary_info = False
            continue

        if in_failure_section:
            if line_str.startswith("---") and "Captured" in line_str:
                continue

            if section_break_re.search(line_str) and not failure_header_re.search(line_str):
                in_failure_section = False
                continue

            if framework_frame_re.search(line_str):
                continue

            if (
                test_header_re.search(line_str)
                or line_str.startswith("E   ")
                or line_str.startswith("E  ")
                or line_str == "E"
                or line_str.startswith(">   ")
                or line_str.startswith("> ")
                or location_re.search(line_str.strip())
                or "AssertionError" in line_str
                or "Error:" in line_str
                or "Exception:" in line_str
            ):
                extracted.append(line_str)

    if not extracted:
        if failing_lines:
            extracted.extend(failing_lines)
        else:
            extracted = [l for l in lines if not framework_frame_re.search(l)][:max_lines]

    if summary_line and (not extracted or extracted[-1] != summary_line):
        extracted.append(summary_line)

    if len(extracted) > max_lines:
        half = (max_lines - 2) // 2
        omitted_count = len(extracted) - max_lines + 1
        truncated_marker = f"... [{omitted_count} lines omitted] ..."
        result = extracted[:half] + [truncated_marker] + extracted[-(max_lines - half - 1) :]
    else:
        result = extracted

    return "\n".join(result).strip()


def build_compression_report(
    raw_output: str,
    exit_code: int,
    max_lines: int = 40,
) -> Dict[str, Any]:
    """
    Compresses raw test output into a structured report.
    Strictly sets passed = (exit_code == 0) and flags dependency_error
    when ModuleNotFoundError/ImportError is present in failed output.
    """
    passed = exit_code == 0
    missing_modules = sorted(set(MISSING_MODULE_RE.findall(raw_output or "")))
    return {
        "exit_code": exit_code,
        "passed": passed,
        "dependency_error": (not passed) and bool(missing_modules),
        "missing_modules": missing_modules,
        "output": compress_pytest_output(raw_output or "", max_lines=max_lines),
    }


def _quote_arg(arg: str) -> str:
    if not arg or any(ch.isspace() or ch in "\"'" for ch in arg):
        escaped = arg.replace('"', '\\"')
        return f'"{escaped}"'
    return arg


def detect_test_runner(
    workspace: Union[str, Path],
    *,
    target: Optional[str] = None,
    filter_expr: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Read-only detection of the project test ecosystem in workspace:
      - pytest (pyproject.toml / pytest.ini / conftest.py / tests/)
      - phpunit / composer test (phpunit.xml / phpunit.xml.dist / composer.json)
      - npm test (package.json with scripts.test)
      - cargo test (Cargo.toml)
      - go test (go.mod)
      - unittest (Python project fallback)

    Returns recommended stage1_cmd and stage2_cmd strings for host shell execution.
    """
    ws = Path(workspace).resolve()

    pyproject = ws / "pyproject.toml"
    has_pytest_marker = (
        (ws / "pytest.ini").exists()
        or (ws / "conftest.py").exists()
        or (ws / "tests" / "conftest.py").exists()
    )
    if not has_pytest_marker and pyproject.exists():
        try:
            content = pyproject.read_text(encoding="utf-8", errors="ignore")
            if "pytest" in content:
                has_pytest_marker = True
        except OSError:
            pass
    if not has_pytest_marker and (ws / "tests").is_dir():
        if any((ws / "tests").glob("test_*.py")) or any((ws / "tests").glob("*_test.py")):
            has_pytest_marker = True

    if has_pytest_marker:
        s1 = ["pytest", "--tb=short", "-q", "--no-header"]
        if target:
            s1.append(_quote_arg(target))
        if filter_expr:
            s1.extend(["-k", _quote_arg(filter_expr)])
        return {
            "runner": "pytest",
            "stage1_cmd": " ".join(s1),
            "stage2_cmd": "pytest --tb=short -q --no-header",
        }

    phpunit_xml = (ws / "phpunit.xml").exists() or (ws / "phpunit.xml.dist").exists()
    vendor_phpunit = ws / "vendor" / "bin" / "phpunit"
    composer_json = ws / "composer.json"
    composer_has_test = False
    if composer_json.exists():
        try:
            comp_data = json.loads(composer_json.read_text(encoding="utf-8"))
            scripts = comp_data.get("scripts", {})
            if isinstance(scripts, dict) and "test" in scripts:
                composer_has_test = True
            req_dev = comp_data.get("require-dev", {})
            if isinstance(req_dev, dict) and any("phpunit" in k for k in req_dev):
                phpunit_xml = True
        except (OSError, json.JSONDecodeError):
            pass

    if phpunit_xml:
        exe = "vendor/bin/phpunit" if vendor_phpunit.exists() else "phpunit"
        s1 = [exe]
        if filter_expr:
            s1.extend(["--filter", _quote_arg(filter_expr)])
        if target:
            s1.append(_quote_arg(target))
        return {
            "runner": "phpunit",
            "stage1_cmd": " ".join(s1),
            "stage2_cmd": exe,
        }
    if composer_has_test:
        s1 = ["composer", "test"]
        if filter_expr or target:
            s1.append("--")
            if filter_expr:
                s1.extend(["--filter", _quote_arg(filter_expr)])
            if target:
                s1.append(_quote_arg(target))
        return {
            "runner": "composer",
            "stage1_cmd": " ".join(s1),
            "stage2_cmd": "composer test",
        }

    package_json = ws / "package.json"
    if package_json.exists():
        try:
            pkg = json.loads(package_json.read_text(encoding="utf-8"))
            if isinstance(pkg.get("scripts"), dict) and "test" in pkg["scripts"]:
                s1 = ["npm", "test"]
                if target or filter_expr:
                    s1.append("--")
                    if target:
                        s1.append(_quote_arg(target))
                    if filter_expr:
                        s1.append(_quote_arg(filter_expr))
                return {
                    "runner": "npm",
                    "stage1_cmd": " ".join(s1),
                    "stage2_cmd": "npm test",
                }
        except (OSError, json.JSONDecodeError):
            pass

    if (ws / "Cargo.toml").exists():
        s1 = ["cargo", "test"]
        if filter_expr:
            s1.append(_quote_arg(filter_expr))
        elif target:
            s1.append(_quote_arg(target))
        return {
            "runner": "cargo",
            "stage1_cmd": " ".join(s1),
            "stage2_cmd": "cargo test",
        }

    if (ws / "go.mod").exists():
        s1 = ["go", "test"]
        if filter_expr:
            s1.extend(["-run", _quote_arg(filter_expr)])
        s1.append(_quote_arg(target) if target else "./...")
        return {
            "runner": "go",
            "stage1_cmd": " ".join(s1),
            "stage2_cmd": "go test ./...",
        }

    if any(ws.glob("*.py")) or (ws / "tests").is_dir():
        s1 = ["python3", "-m", "unittest"]
        s1.append(_quote_arg(target) if target else "discover")
        return {
            "runner": "unittest",
            "stage1_cmd": " ".join(s1),
            "stage2_cmd": "python3 -m unittest discover",
        }

    return {
        "runner": "unknown",
        "stage1_cmd": "",
        "stage2_cmd": "",
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pure-Python Test Runner Detector, Traceback Compressor & Diff Guardrail for gemma4-dev."
    )
    parser.add_argument("--detect", action="store_true", help="Detect project test ecosystem and output recommended Stage 1/2 commands.")
    parser.add_argument("--workspace", type=str, default=None, help="Workspace directory for --detect (default: cwd).")
    parser.add_argument("--target", type=str, default=None, help="Targeted test file/module for Stage 1 command generation.")
    parser.add_argument("-k", "--filter", dest="filter_expr", type=str, default=None, help="Test filter expression for Stage 1 command generation.")

    parser.add_argument("--compress", action="store_true", help="Compress raw test output from stdin or --input.")
    parser.add_argument("--exit-code", type=int, default=0, help="Exit code of the test run for --compress.")
    parser.add_argument("--input", dest="input_file", type=str, default=None, help="Optional file containing raw test output for --compress (default: stdin).")
    parser.add_argument("--max-lines", type=int, default=40, help="Max lines for compressed failure output.")

    parser.add_argument("--diff", type=str, help="Path to unified diff file, '-' for stdin, or diff text.")
    parser.add_argument("--json", action="store_true", help="Output structured JSON.")

    args = parser.parse_args()

    if args.diff:
        if args.diff == "-":
            diff_text = sys.stdin.read()
        else:
            diff_path = Path(args.diff)
            diff_text = diff_path.read_text(encoding="utf-8") if diff_path.exists() else args.diff
        result = validate_clean_diff(diff_text)
        print(json.dumps(result, indent=2))
        if not result["is_clean"]:
            sys.exit(1)
        return

    if args.detect:
        ws = Path(args.workspace) if args.workspace else Path.cwd()
        detected = detect_test_runner(ws, target=args.target, filter_expr=args.filter_expr)
        print(json.dumps(detected, indent=2))
        return

    if args.compress:
        if args.input_file:
            log_path = Path(args.input_file)
            if not log_path.exists():
                print(f"Error: Input file not found: {log_path}", file=sys.stderr)
                sys.exit(1)
            raw_output = log_path.read_text(encoding="utf-8", errors="replace")
        else:
            raw_output = sys.stdin.read()

        report = build_compression_report(raw_output, exit_code=args.exit_code, max_lines=args.max_lines)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            status = "PASS" if report["passed"] else "FAIL"
            dep_note = " (dependency_error=true)" if report["dependency_error"] else ""
            print(f"[{status} exit_code={report['exit_code']}]{dep_note}")
            if report["output"]:
                print(report["output"])
        if not report["passed"]:
            sys.exit(report["exit_code"] if report["exit_code"] != 0 else 1)
        return

    parser.print_help()


if __name__ == "__main__":
    main()
