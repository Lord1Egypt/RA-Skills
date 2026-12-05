#!/usr/bin/env python3
"""确定性的交付门禁静态检查器。

对指定文件或目录做规则化扫描，所有发现都以 warning 形式列出。
检查过程 fail-open：任何异常都记录说明后放行，不改变退出状态。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys


LANG_BY_EXT = {
    ".js": "js", ".jsx": "js", ".ts": "js", ".tsx": "js", ".mjs": "js", ".cjs": "js",
    ".php": "php", ".php5": "php",
    ".py": "python", ".pyw": "python",
    ".java": "java", ".kt": "java", ".kts": "java",
    ".go": "go", ".rs": "rust",
    ".rb": "ruby",
    ".cs": "csharp",
    ".c": "cpp", ".cpp": "cpp", ".cc": "cpp", ".h": "cpp", ".hpp": "cpp",
    ".sh": "shell", ".bash": "shell",
}
SQL_EXTS = {".sql"}
MAX_FILES = 5000
TEST_DIRS = {"tests", "test", "__tests__", "spec", "specs"}

DEBUG_PATTERNS = {
    "js": [r"\bconsole\.(log|debug|info|warn|trace)\s*\(", r"\bdebugger\b"],
    "php": [r"\bvar_dump\s*\(", r"\bprint_r\s*\(", r"\bdd\s*\(", r"\bdump\s*\("],
    "python": [r"\bpdb\.set_trace\s*\(", r"\bbreakpoint\s*\(", r"\bimport\s+pdb\b"],
    "java": [r"\.printStackTrace\s*\(", r"\bSystem\.out\.print(ln)?\s*\("],
    "go": [r"\bfmt\.Print(ln|f)?\s*\("],
    "ruby": [r"\bbinding\.pry\b", r"\bbyebug\b"],
    "csharp": [r"\bConsole\.WriteLine\s*\("],
    "shell": [r"\bset\s+-x\b", r"\becho\s+['\"]?DEBUG"],
    "generic": [r"\bconsole\.log\s*\(", r"\bvar_dump\s*\(", r"\bprint_r\s*\(",
                r"\bprintStackTrace\s*\(", r"\bpdb\.set_trace\s*\("],
}

SECRET_RE = re.compile(
    r"(?i)\b(pass(word|wd)?|pwd|api[_-]?key|secret|token|access[_-]?key|"
    r"auth[_-]?key|client[_-]?secret)\s*[:=]\s*[\"']([^\"']{3,})[\"']"
)
SECRET_EXEMPT_RE = re.compile(
    r"(?i)(getenv|environ|process\.env|config|placeholder|your[_-]|xxx|"
    r"example|changeme|dummy|sample|\$\{|<[^>]+>|#\{)"
)

SQL_CONSTRUCT_RE = re.compile(r"(?i)\b(SELECT|INSERT\s+INTO|UPDATE|DELETE\s+FROM)\b")
SQL_CONCAT_RE = re.compile(r"(\+\s*[\w\"']|[\"']\s*\+|\.format\s*\(|%(s|d|\(|\w)|\{\w+\}|\$\{|\|\|)")
SQL_PARAM_EXEMPT_RE = re.compile(
    r"(?i)(\?|%s|:\w+|@\w+|prepared|parameter|execute\s*\([^)]*,|\borm\b|"
    r"sqlalchemy|\.filter\s*\(|\.query\s*\(|bound|bind\()"
)

SELECT_STAR_RE = re.compile(r"(?i)\bSELECT\s+\*\s+FROM\b")

DANGER_PATTERNS = {
    "python": [r"\beval\s*\(", r"\bexec\s*\(", r"\bpickle\.loads?\s*\(",
               r"\byaml\.load\s*\(", r"\bos\.system\s*\(", r"shell\s*=\s*True"],
    "php": [r"\beval\s*\(", r"\bunserialize\s*\(", r"\b(system|exec|shell_exec|passthru)\s*\(",
            r"\bassert\s*\("],
    "js": [r"\beval\s*\(", r"\bnew\s+Function\s*\(", r"child_process\.(exec|spawn)\s*\(",
           r"require\s*\(\s*['\"]vm['\"]"],
    "java": [r"Runtime\.getRuntime\(\)\.exec", r"\bObjectInputStream\b", r"\bClass\.forName\s*\("],
    "go": [r"\bexec\.Command\s*\(", r"\bunsafe\."],
    "rust": [r"\bstd::mem::transmute\b"],
    "ruby": [r"\beval\s*\(", r"\bMarshal\.load\s*\(", r"\bYAML\.load\s*\(", r"\bsystem\s*\("],
    "cpp": [r"\bsystem\s*\(", r"\bstrcpy\s*\(", r"\bgets\s*\("],
    "csharp": [r"\bEval\s*\("],
    "shell": [r"\beval\s+", r"\bchmod\s+777\b"],
    "generic": [r"\beval\s*\(", r"\bexec\s*\(", r"\bunserialize\s*\(", r"\bpickle\.loads?\s*\("],
}


def is_test_path(rel: str) -> bool:
    parts = rel.replace("\\", "/").split("/")
    return any(p in TEST_DIRS for p in parts[:-1])


def collect_files(path: str, notes: list) -> list:
    if os.path.isfile(path):
        return [path]
    files = []
    for dirpath, dirnames, filenames in os.walk(path):
        dirnames[:] = sorted(d for d in dirnames)
        for name in sorted(filenames):
            files.append(os.path.join(dirpath, name))
            if len(files) >= MAX_FILES:
                notes.append(f"文件数达到上限 {MAX_FILES}，其余文件未扫描")
                return files
    return files


def make_warning(path: str, line: int, rule: str, problem: str, suggestion: str) -> dict:
    return {"file": path, "line": line, "rule": rule, "problem": problem, "suggestion": suggestion}


def check_text(text: str, rel: str, lang: str, allow: set) -> list:
    out = []
    test_file = is_test_path(rel)

    def enabled(rule: str) -> bool:
        return rule not in allow

    lines = text.splitlines() or [""]

    if enabled("debug_residue") and not test_file:
        pats = DEBUG_PATTERNS.get(lang, DEBUG_PATTERNS["generic"])
        compiled = [re.compile(p) for p in pats]
        for i, line in enumerate(lines, 1):
            if any(p.search(line) for p in compiled):
                out.append(make_warning(
                    rel, i, "debug_residue", "疑似调试残留代码",
                    "交付前移除该调试语句，或确认其属于有意保留的诊断输出"))

    if enabled("secret_scan"):
        for i, line in enumerate(lines, 1):
            m = SECRET_RE.search(line)
            if m and not SECRET_EXEMPT_RE.search(line) and not SECRET_EXEMPT_RE.search(m.group(3)):
                out.append(make_warning(
                    rel, i, "secret_scan", "疑似硬编码的口令或密钥",
                    "改为从环境变量或密钥管理服务读取，不要把字面量写进源码"))

    if enabled("sql_pattern"):
        for i, line in enumerate(lines, 1):
            if SQL_CONSTRUCT_RE.search(line) and SQL_CONCAT_RE.search(line):
                if not SQL_PARAM_EXEMPT_RE.search(line):
                    out.append(make_warning(
                        rel, i, "sql_pattern", "疑似用字符串拼接构造 SQL",
                        "改用参数化查询或 ORM，避免把变量直接拼进 SQL 文本"))

    if enabled("select_star"):
        for i, line in enumerate(lines, 1):
            if SELECT_STAR_RE.search(line):
                out.append(make_warning(
                    rel, i, "select_star", "出现裸 SELECT * 查询",
                    "显式列出需要的字段，减少耦合与意外的数据暴露"))

    if enabled("danger_call"):
        pats = DANGER_PATTERNS.get(lang, DANGER_PATTERNS["generic"])
        compiled = [re.compile(p) for p in pats]
        for i, line in enumerate(lines, 1):
            if any(p.search(line) for p in compiled):
                out.append(make_warning(
                    rel, i, "danger_call", "疑似危险调用（动态执行或反序列化）",
                    "确认输入来源可信；优先使用白名单、受限解析或安全的替代接口"))
    return out


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: 参数错误：{message}\n")


def main(argv=None) -> int:
    parser = Parser(description="交付门禁静态检查器：确定性扫描并以 warning 列出问题，异常一律放行。")
    parser.add_argument("--path", required=True, help="要检查的文件或目录")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="输出格式（默认 text）")
    parser.add_argument("--allow", action="append", default=[], help="豁免的规则名，可重复或逗号分隔")
    args = parser.parse_args(argv)

    if not os.path.exists(args.path):
        parser.error(f"--path 不存在：{args.path}")

    allow = set()
    for item in args.allow:
        for name in item.split(","):
            if name.strip():
                allow.add(name.strip())

    root = os.path.abspath(args.path)
    notes = []
    warnings = []
    files = collect_files(root, notes)

    for fp in files:
        rel = os.path.relpath(fp, root if os.path.isdir(root) else os.path.dirname(root))
        rel = rel.replace(os.sep, "/")
        ext = os.path.splitext(fp)[1].lower()
        lang = LANG_BY_EXT.get(ext, "sql" if ext in SQL_EXTS else "generic")
        try:
            with open(fp, "rb") as fh:
                raw = fh.read()
        except OSError as exc:
            warnings.append(make_warning(
                rel, 0, "utf8_check", f"文件无法读取：{type(exc).__name__}",
                "确认文件权限与编码后重试；本项按 fail-open 放行"))
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            if "utf8_check" not in allow:
                warnings.append(make_warning(
                    rel, 0, "utf8_check", "文件无法按 UTF-8 解码，已跳过文本类检查",
                    "统一以 UTF-8 保存源码，或确认该文件确为二进制资源"))
            continue
        try:
            warnings.extend(check_text(text, rel, lang, allow))
        except Exception as exc:  # fail-open：规则异常不拦截交付
            notes.append(f"{rel} 的规则检查发生异常并已放行：{type(exc).__name__}")

    result = {
        "target": root,
        "format": args.format,
        "files_scanned": len(files),
        "warning_count": len(warnings),
        "warnings": warnings,
        "notes": notes,
        "status": "completed",
    }

    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"检查完成：{len(files)} 个文件，{len(warnings)} 条 warning，{len(notes)} 条说明。")
        for w in warnings:
            print(f"[warning] {w['file']}:{w['line']} {w['rule']} — {w['problem']}")
            print(f"          建议：{w['suggestion']}")
        for note in notes:
            print(f"[note] {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
