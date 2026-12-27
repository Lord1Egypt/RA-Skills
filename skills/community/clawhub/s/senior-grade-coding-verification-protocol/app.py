#!/usr/bin/env python3
"""
Senior-Grade Coding & Verification Protocol - Verification Engine (app.py)
Zero-dependency Python 3 static analysis, AST inspection, security rule enforcement,
and objective 0-100 scoring CLI with a built-in self-test.
"""

import ast
import json
import sys
import argparse
import pathlib
import py_compile
import re
from typing import List, Dict, Any, Tuple

# Severity Levels
SEVERITY_CRITICAL = "CRITICAL"
SEVERITY_HIGH = "HIGH"
SEVERITY_MEDIUM = "MEDIUM"
SEVERITY_LOW = "LOW"

# Dangerous function calls and patterns
DANGEROUS_CALLS = {
    "eval": "Execution of dynamic code via eval() introduces severe arbitrary code execution risks.",
    "exec": "Execution of dynamic code via exec() introduces severe arbitrary code execution risks.",
    "pickle.loads": "Deserializing untrusted data with pickle can lead to remote code execution.",
    "pickle.load": "Deserializing untrusted data with pickle can lead to remote code execution.",
    "os.system": "Executing shell commands via os.system() is vulnerable to shell injection.",
}

# Regex patterns for hardcoded secrets
SECRET_PATTERNS = [
    (re.compile(r"""(?i)(api[_-]?key|secret[_-]?key|auth[_-]?token|access[_-]?token|password|passwd|pwd)\s*=\s*['"][a-zA-Z0-9_\-\.]{8,}['"]"""),
     "Potential hardcoded secret or API key assignment detected."),
    (re.compile(r"""(sk-[a-zA-Z0-9]{20,})"""),
     "Exposed OpenAI-style secret key pattern detected."),
    (re.compile(r"""(bearer\s+[a-zA-Z0-9_\-\.]{16,})""", re.IGNORECASE),
     "Exposed bearer token pattern detected."),
]


class ASTSecurityInspector(ast.NodeVisitor):
    """
    AST Visitor that inspects Python source code for security violations,
    code smells, mutable default arguments, bare except blocks, and complexity.
    """

    def __init__(self, filename: str, source_code: str):
        self.filename = filename
        self.source_code = source_code
        self.lines = source_code.splitlines()
        self.violations: List[Dict[Any, Any]] = []
        self.function_metrics: List[Dict[Any, Any]] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._check_function(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._check_function(node)
        self.generic_visit(node)

    def _check_function(self, node: ast.FunctionDef) -> None:
        # Check mutable default arguments
        args = node.args
        defaults = args.defaults
        kw_defaults = args.kw_defaults

        # Map positional defaults to their argument names
        num_defaults = len(defaults)
        num_args = len(args.args)
        start_idx = num_args - num_defaults

        for i, default in enumerate(defaults):
            arg_name = args.args[start_idx + i].arg
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self.violations.append({
                    "file": self.filename,
                    "line": node.lineno,
                    "check": "mutable_default_argument",
                    "severity": SEVERITY_MEDIUM,
                    "message": f"Mutable default argument '{arg_name}=[]/{{}}/set()' detected in function '{node.name}'."
                })

        # Check function length and simple cyclomatic complexity
        func_lines = node.end_lineno - node.lineno + 1 if hasattr(node, 'end_lineno') and node.end_lineno else 1
        
        # Simple cyclomatic complexity estimator (count decision nodes)
        complexity = 1
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor, ast.ExceptHandler, ast.With, ast.AsyncWith, ast.Assert)):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                complexity += len(child.values) - 1

        self.function_metrics.append({
            "name": node.name,
            "line": node.lineno,
            "lines_of_code": func_lines,
            "complexity": complexity
        })

        if func_lines > 75:
            self.violations.append({
                "file": self.filename,
                "line": node.lineno,
                "check": "function_too_long",
                "severity": SEVERITY_LOW,
                "message": f"Function '{node.name}' is {func_lines} lines long (recommended max: 75)."
            })

        if complexity > 10:
            self.violations.append({
                "file": self.filename,
                "line": node.lineno,
                "check": "high_cyclomatic_complexity",
                "severity": SEVERITY_MEDIUM,
                "message": f"Function '{node.name}' has high cyclomatic complexity ({complexity}, recommended max: 10)."
            })

    def visit_Try(self, node: ast.Try) -> None:
        for handler in node.handlers:
            if handler.type is None:
                self.violations.append({
                    "file": self.filename,
                    "line": handler.lineno,
                    "check": "bare_except",
                    "severity": SEVERITY_HIGH,
                    "message": "Bare 'except:' block detected. Catch specific exceptions to prevent swallowing critical errors (e.g., KeyboardInterrupt, SystemExit)."
                })
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        # Check for dangerous calls
        call_name = self._get_call_name(node.func)
        if call_name in DANGEROUS_CALLS:
            self.violations.append({
                "file": self.filename,
                "line": node.lineno,
                "check": "dangerous_call",
                "severity": SEVERITY_HIGH,
                "message": f"Dangerous call '{call_name}()' detected: {DANGEROUS_CALLS[call_name]}"
            })

        # Check for subprocess shell=True
        if call_name in ("subprocess.run", "subprocess.call", "subprocess.Popen", "os.popen", "subprocess.check_output"):
            for keyword in node.keywords:
                if keyword.arg == "shell" and isinstance(keyword.value, ast.Constant) and keyword.value.value is True:
                    self.violations.append({
                        "file": self.filename,
                        "line": node.lineno,
                        "check": "subprocess_shell_true",
                        "severity": SEVERITY_HIGH,
                        "message": f"Subprocess call '{call_name}' with 'shell=True' detected, introducing command injection vulnerabilities."
                    })

        self.generic_visit(node)

    def _get_call_name(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            value_name = self._get_call_name(node.value)
            if value_name:
                return f"{value_name}.{node.attr}"
            return node.attr
        return ""


def inspect_code_string(code_content: str, filename: str = "<string>") -> Dict[str, Any]:
    """
    Inspects a Python source code string for syntax errors, AST security violations,
    code smells, and hardcoded secrets.
    """
    violations = []
    function_metrics = []

    # 1. Syntax Check via py_compile or ast.parse
    try:
        tree = ast.parse(code_content, filename=filename)
    except SyntaxError as e:
        violations.append({
            "file": filename,
            "line": e.lineno or 1,
            "check": "syntax_error",
            "severity": SEVERITY_CRITICAL,
            "message": f"Syntax error: {e.msg} at line {e.lineno}, column {e.offset}"
        })
        return {
            "filename": filename,
            "syntax_valid": False,
            "violations": violations,
            "function_metrics": []
        }
    except Exception as e:
        violations.append({
            "file": filename,
            "line": 1,
            "check": "parse_error",
            "severity": SEVERITY_CRITICAL,
            "message": f"Failed to parse file AST: {str(e)}"
        })
        return {
            "filename": filename,
            "syntax_valid": False,
            "violations": violations,
            "function_metrics": []
        }

    # 2. Regex-based secret scanning on raw lines
    for line_idx, line in enumerate(code_content.splitlines(), start=1):
        # Skip commented lines roughly or check them
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        for pattern, msg in SECRET_PATTERNS:
            if pattern.search(line):
                violations.append({
                    "file": filename,
                    "line": line_idx,
                    "check": "hardcoded_secret",
                    "severity": SEVERITY_CRITICAL,
                    "message": msg
                })

    # 3. AST Visitor Inspection
    inspector = ASTSecurityInspector(filename, code_content)
    inspector.visit(tree)
    violations.extend(inspector.violations)
    function_metrics.extend(inspector.function_metrics)

    return {
        "filename": filename,
        "syntax_valid": True,
        "violations": violations,
        "function_metrics": function_metrics
    }


def inspect_path(target_path: pathlib.Path) -> Dict[str, Any]:
    """
    Recursively inspects a directory or a single Python file.
    """
    target_path = pathlib.Path(target_path)
    all_violations = []
    files_analyzed = 0
    syntax_errors = 0
    security_violations = 0
    code_smells = 0

    files_to_check = []
    if target_path.is_file():
        if target_path.suffix == ".py":
            files_to_check.append(target_path)
    elif target_path.is_dir():
        # Exclude hidden and virtual environment directories
        for p in target_path.rglob("*.py"):
            parts = p.parts
            if any(part.startswith(".") or part in ("venv", "__pycache__", "env", "node_modules") for part in parts):
                continue
            files_to_check.append(p)

    for file_path in files_to_check:
        files_analyzed += 1
        try:
            code_content = file_path.read_text(encoding="utf-8")
        except Exception as e:
            all_violations.append({
                "file": str(file_path),
                "line": 1,
                "check": "file_read_error",
                "severity": SEVERITY_HIGH,
                "message": f"Could not read file: {str(e)}"
            })
            continue

        result = inspect_code_string(code_content, filename=str(file_path))
        for v in result["violations"]:
            all_violations.append(v)
            sev = v["severity"]
            if sev == SEVERITY_CRITICAL and v["check"] == "syntax_error":
                syntax_errors += 1
            elif sev in (SEVERITY_CRITICAL, SEVERITY_HIGH):
                security_violations += 1
            else:
                code_smells += 1

    score = calculate_readiness_score(all_violations, files_analyzed)
    status = "PASS" if score >= 80 and syntax_errors == 0 else "FAIL"

    return {
        "readiness_score": score,
        "status": status,
        "summary": {
            "files_analyzed": files_analyzed,
            "syntax_errors": syntax_errors,
            "security_violations": security_violations,
            "code_smells": code_smells
        },
        "violations": all_violations
    }


def calculate_readiness_score(violations: List[Dict[Any, Any]], file_count: int) -> int:
    """
    Calculates an objective 0-100 Engineering Readiness Score based on violation severities.
    """
    if file_count == 0:
        return 100

    base_score = 100
    penalties = {
        SEVERITY_CRITICAL: 25,
        SEVERITY_HIGH: 15,
        SEVERITY_MEDIUM: 5,
        SEVERITY_LOW: 2
    }

    total_penalty = 0
    for v in violations:
        sev = v.get("severity", SEVERITY_LOW)
        total_penalty += penalties.get(sev, 2)

    final_score = max(0, base_score - total_penalty)
    return final_score


def run_self_test() -> bool:
    """
    Built-in self-test verifying that app.py correctly detects syntax errors,
    mutable defaults, bare excepts, and hardcoded secrets.
    """
    print("Running AST & Security Verification CLI Self-Test...")

    test_cases = [
        # 1. Syntax Error
        ("def broken_func(\n    print('hello')", "syntax_error"),
        # 2. Mutable default argument
        ("def append_item(item, items=[]):\n    items.append(item)\n    return items", "mutable_default_argument"),
        # 3. Bare except
        ("try:\n    do_something()\nexcept:\n    pass", "bare_except"),
        # 4. Dangerous call
        ("result = eval('1 + 1')", "dangerous_call"),
        # 5. Hardcoded secret
        ("api_key = 'REDACTED-SECRET'", "hardcoded_secret"),
        # 6. Subprocess shell=True
        ("import subprocess\nsubprocess.run('ls -la', shell=True)", "subprocess_shell_true"),
    ]

    passed = 0
    for idx, (code_snippet, expected_check) in enumerate(test_cases, start=1):
        result = inspect_code_string(code_snippet, filename=f"test_case_{idx}.py")
        checks_found = [v["check"] for v in result["violations"]]
        if expected_check in checks_found or (expected_check == "syntax_error" and not result["syntax_valid"]):
            print(f"  [PASS] Test Case {idx}: Detected expected '{expected_check}'")
            passed += 1
        else:
            print(f"  [FAIL] Test Case {idx}: Expected '{expected_check}', got violations: {checks_found}")

    print(f"\nSelf-Test Complete: {passed}/{len(test_cases)} test cases passed.")
    return passed == len(test_cases)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Senior-Grade Coding & Verification Protocol - AST & Security Verification CLI"
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Path to Python file or directory to inspect (default: current directory)"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results in structured JSON format"
    )
    parser.add_argument(
        "--min-score",
        type=int,
        default=80,
        help="Minimum readiness score required for CI pass (default: 80)"
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run built-in verification self-test suite"
    )

    args = parser.parse_args()

    if args.self_test or len(sys.argv) == 1 and args.path == ".":
        # If no arguments provided or explicitly requested, run self test
        success = run_self_test()
        if not success:
            sys.exit(1)
        if len(sys.argv) == 1:
            print("\nTo inspect a specific file or directory, run: python3 app.py <path> [--json]")
            return

    target = pathlib.Path(args.path)
    if not target.exists():
        print(f"Error: Target path '{target}' does not exist.", file=sys.stderr)
        sys.exit(1)

    analysis_result = inspect_path(target)

    if args.json:
        print(json.dumps(analysis_result, indent=2))
    else:
        print("=" * 70)
        print(" VEXORA AI — SENIOR-GRADE CODING & VERIFICATION REPORT")
        print("=" * 70)
        print(f" Target Path       : {target.resolve()}")
        print(f" Files Analyzed    : {analysis_result['summary']['files_analyzed']}")
        print(f" Readiness Score   : {analysis_result['readiness_score']} / 100")
        print(f" Status            : {analysis_result['status']}")
        print("-" * 70)
        print(" Summary of Defects:")
        print(f"   - Syntax Errors       : {analysis_result['summary']['syntax_errors']}")
        print(f"   - Security Violations : {analysis_result['summary']['security_violations']}")
        print(f"   - Code Smells         : {analysis_result['summary']['code_smells']}")
        print("=" * 70)

        if analysis_result["violations"]:
            print("\n Detailed Violations:")
            for v in analysis_result["violations"]:
                print(f"   [{v['severity']}] {v['file']}:{v['line']} ({v['check']})")
                print(f"      -> {v['message']}")
            print("=" * 70)

    # Enforce minimum score threshold
    if analysis_result["readiness_score"] < args.min_score or analysis_result["summary"]["syntax_errors"] > 0:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
