#!/usr/bin/env python3
"""AI 编程上线安全排雷器（ai-ship-guard）纯本地确定性静态扫描 CLI。

100% 离线运行、零外部依赖、不执行被测源码、不发起任何网络请求。
支持三种扫描入口：
1. --repo <目录>：全仓静态扫描（密钥泄露、假绿测试、破坏性操作、鉴权后门）
2. --git-diff [基准提交]：扫描本地 Git 变更（额外揪出 AI 删测试文件、删/注释断言）
3. --diff-file <补丁路径>：离线扫描任意 Unified Diff 补丁文件
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# 默认跳过的大体量锁文件与压缩产物
DEFAULT_IGNORED_FILENAMES = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "bun.lockb",
    "Cargo.lock",
    "poetry.lock",
    "composer.lock",
    ".DS_Store",
}

# 用于识别测试文件路径的正则
TEST_FILE_RE = re.compile(
    r"(?:^|/)(?:tests?|__tests__|spec|specs)/|(?:^|/)(?:test_[^/]+|[^/]+_(?:test|spec)|[^/]+\.(?:test|spec))\.[A-Za-z0-9]+$",
    re.IGNORECASE,
)

# 用于识别核心测试断言语句的正则
ASSERTION_RE = re.compile(
    r"\b(?:assert|assertEqual|assertNotEqual|assertTrue|assertFalse|assertRaises|assertIn|assertIsNone|assertAlmostEqual|expect\s*\(|toBe\s*\(|toEqual\s*\(|toThrow\s*\(|should\s*\.|require\.(?:Equal|NoError|True|False)|assert\.(?:Equal|NoError|True|False))\b"
)

# 用于识别恒真假断言（不可抵消真实被删断言）
TRIVIAL_ASSERT_RE = re.compile(
    r"(?:\bassert\s+True\b|\bassert\s+1\s*==\s*1\b|\bexpect\s*\(\s*true\s*\)\.toBe\s*\(\s*true\s*\)|\bexpect\s*\(\s*1\s*\)\.toBe\s*\(\s*1\s*\)|assertTrue\s*\(\s*True\s*\))"
)

# 路由起始行特征（用于限定单路由鉴权检查边界，避免跨路由借用其他接口的鉴权中间件）
ROUTE_START_RE = re.compile(
    r"(?:(?:app|router)\.(?:get|post|put|patch|delete|all)\s*\(|@(?:app|router)\.(?:get|post|put|patch|delete)|export\s+async\s+function\s+(?:GET|POST|PUT|PATCH|DELETE)\b)"
)

# 注释行识别（用于识别被 AI 注释掉的断言）
COMMENT_LINE_RE = re.compile(r"^\s*(?:#|//|/\*|\*)")

# 行内豁免标记（仅用于人工审定豁免，报告中会显式计数防滥用）
IGNORE_MARKER_RE = re.compile(r"ship-guard:\s*ignore\b", re.IGNORECASE)

# 破坏性删除前的安全守卫关键词（若邻近上下文具备明确确认或 dry-run 门禁则降级为黄灯提示）
SAFE_GUARD_HINT_RE = re.compile(
    r"(?:dry[_-]?run|confirm|prompt_confirm|input\s*\(|inquirer|ask_confirm|require_confirm)",
    re.IGNORECASE,
)

CATEGORY_LABELS = {
    "secret_leak": "密钥与凭据泄露",
    "fake_green_test": "AI 假绿测试与吞错",
    "destructive_ops": "无确认破坏性操作",
    "auth_backdoor": "鉴权缺失与安全后门",
}

SEVERITY_RANK = {"blocker": 2, "warning": 1}


@dataclasses.dataclass
class Finding:
    """单条安全排雷命中记录。"""

    rule_id: str
    category: str
    severity: str
    title: str
    file: str
    line: int
    source: str  # repo | git_diff | diff_file
    snippet: str
    why: str
    fix_prompt: str
    verify_hint: str

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def load_ruleset(rules_path: Path) -> dict[str, Any]:
    """读取 JSON 规则库。"""
    with rules_path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if "rules" not in data or not isinstance(data["rules"], list):
        raise ValueError(f"规则库格式异常，缺少 rules 列表：{rules_path}")
    return data


def redact_sensitive_text(text: str, pattern: re.Pattern[str]) -> str:
    """对疑似敏感密钥命中片段做中段打码，防止扫描报告二次泄露明文凭据。"""

    def _mask(match: re.Match[str]) -> str:
        raw = match.group(0)
        if len(raw) <= 10:
            return "***REDACTED***"
        # 连接串特殊处理：仅遮蔽密码段
        if "://" in raw and "@" in raw:
            scheme_rest = raw.split("://", 1)
            creds_host = scheme_rest[1].split("@", 1)
            if ":" in creds_host[0]:
                user = creds_host[0].split(":", 1)[0]
                return f"{scheme_rest[0]}://{user}:***REDACTED***@{creds_host[1]}"
        # 键值对赋值形式：保留键名，遮蔽值中段
        if "=" in raw or ":" in raw:
            sep = "=" if "=" in raw else ":"
            k, v = raw.split(sep, 1)
            v_strip = v.strip()
            if len(v_strip) > 10:
                return f"{k}{sep} {v_strip[:4]}***REDACTED***{v_strip[-3:]}"
        return f"{raw[:6]}***REDACTED***{raw[-4:]}"

    return pattern.sub(_mask, text)


def is_placeholder_line(line: str, whitelist_res: list[re.Pattern[str]], rule_id: str) -> bool:
    """判断命中行是否属于显式占位符或安全环境变量读取。"""
    # SEC-008 检查的就是前端公开前缀环境变量名（如 process.env.NEXT_PUBLIC_API_KEY），不可被 process.env 豁免
    for rx in whitelist_res:
        if rule_id == "SEC-008" and rx.pattern in {r"process\.env\.", r"os\.environ", r"os\.getenv"}:
            continue
        if rx.search(line):
            return True
    return False


def should_skip_file(
    rel_path: Path,
    full_path: Path,
    ignored_dirs: set[str],
    binary_exts: set[str],
    max_file_bytes: int,
    extra_excludes: list[str],
) -> bool:
    """判断文件是否应跳过扫描。"""
    parts = set(rel_path.parts[:-1])
    if parts & ignored_dirs:
        return True
    if rel_path.name in DEFAULT_IGNORED_FILENAMES:
        return True
    if rel_path.suffix.lower() in binary_exts or rel_path.name.endswith(".min.js"):
        return True
    rel_str = rel_path.as_posix()
    for ex in extra_excludes:
        if ex and ex in rel_str:
            return True
    try:
        if full_path.stat().st_size > max_file_bytes:
            return True
    except OSError:
        return True
    return False


def is_probably_binary(raw: bytes) -> bool:
    """检测文件前 4KB 是否包含 NUL 字节，避免二进制文件乱码误判。"""
    return b"\x00" in raw[:4096]


def has_auth_guard_nearby(lines: list[str], line_idx: int, auth_keywords: list[str]) -> bool:
    """检查当前路由自身的装饰器/签名与函数体前部是否包含显式服务端鉴权守卫（不跨路由误借）。"""
    # 向上仅看紧邻的装饰器行（最多 3 行，遇空行或非装饰器代码即停）
    up_lines: list[str] = []
    for k in range(line_idx - 1, max(-1, line_idx - 4), -1):
        s = lines[k].strip()
        if not s or not s.startswith("@"):
            break
        up_lines.append(lines[k])

    # 向下最多看 8 行，遇到下一个独立路由定义即停
    down_lines: list[str] = [lines[line_idx]]
    for k in range(line_idx + 1, min(len(lines), line_idx + 9)):
        if ROUTE_START_RE.search(lines[k]):
            break
        down_lines.append(lines[k])

    window = "\n".join(reversed(up_lines)) + "\n" + "\n".join(down_lines)
    for kw in auth_keywords:
        if kw in window:
            return True
    return False


def format_fix_prompt(template: str, file_path: str, line_no: int) -> str:
    """渲染可直接复制给 AI 编程工具的精确修复指令。"""
    return template.format(file=file_path, line=line_no)


def scan_lines(
    rel_file: str,
    lines: list[str],
    compiled_rules: list[tuple[dict[str, Any], re.Pattern[str]]],
    whitelist_res: list[re.Pattern[str]],
    auth_keywords: list[str],
    source: str,
    target_line_numbers: set[int] | None = None,
) -> tuple[list[Finding], int]:
    """对给定文件的所有行（或指定行号集合）执行静态规则扫描。"""
    findings: list[Finding] = []
    ignored_count = 0
    is_test_file = bool(TEST_FILE_RE.search(rel_file))

    for idx, raw_line in enumerate(lines, start=1):
        if target_line_numbers is not None and idx not in target_line_numbers:
            continue
        if IGNORE_MARKER_RE.search(raw_line):
            ignored_count += 1
            continue

        stripped = raw_line.strip()
        if not stripped:
            continue

        for rule, rx in compiled_rules:
            scope = rule.get("scope", "both")
            if scope == "diff_structural":
                continue

            # FGT-005 恒真断言仅检查测试文件或包含明显测试语义的行，避免普通代码误报
            if rule["id"] in {"FGT-003", "FGT-004", "FGT-005"} and not is_test_file and scope == "both":
                # 仍保留显式 skip/xfail/expect(true).toBe(true) 的全局识别，仅对裸 assert True 限制在测试文件
                if rule["id"] == "FGT-005" and "assert True" in stripped and not is_test_file:
                    continue

            # 跳过纯注释行里的普通非关键匹配（但保留 @ts-nocheck、eslint-disable、私钥、明文 Key）
            if COMMENT_LINE_RE.match(raw_line) and rule["id"] not in {
                "SEC-001",
                "SEC-002",
                "SEC-003",
                "SEC-004",
                "SEC-005",
                "SEC-006",
                "SEC-007",
                "FGT-008",
            }:
                continue

            if not rx.search(raw_line):
                continue

            if rule["category"] == "secret_leak" and is_placeholder_line(raw_line, whitelist_res, rule["id"]):
                continue

            # 鉴权路由结构化降误报：附近已有明确鉴权守卫则放行
            if scope == "structural_auth" and has_auth_guard_nearby(lines, idx - 1, auth_keywords):
                continue

            # 破坏性删除如果紧邻存在明确二次确认或 dry-run 门禁，则从 blocker 降级为 warning 提醒人工复核
            severity = rule["severity"]
            if rule["id"] == "DST-001":
                ctx_start = max(0, idx - 6)
                ctx_end = min(len(lines), idx + 4)
                ctx_text = "\n".join(lines[ctx_start:ctx_end])
                if SAFE_GUARD_HINT_RE.search(ctx_text):
                    severity = "warning"

            snippet = stripped
            if rule.get("mask_secret"):
                snippet = redact_sensitive_text(snippet, rx)
            if len(snippet) > 160:
                snippet = snippet[:157] + "..."

            findings.append(
                Finding(
                    rule_id=rule["id"],
                    category=rule["category"],
                    severity=severity,
                    title=rule["title"],
                    file=rel_file,
                    line=idx,
                    source=source,
                    snippet=snippet,
                    why=rule["why"],
                    fix_prompt=format_fix_prompt(rule["fix_prompt"], rel_file, idx),
                    verify_hint=rule["verify_hint"],
                )
            )

    return findings, ignored_count


def scan_repository(
    repo_dir: Path,
    ruleset: dict[str, Any],
    compiled_rules: list[tuple[dict[str, Any], re.Pattern[str]]],
    whitelist_res: list[re.Pattern[str]],
    max_file_bytes: int,
    extra_excludes: list[str],
) -> tuple[list[Finding], int, int]:
    """扫描本地仓库目录，返回 (命中列表, 扫描文件数, 行内豁免数)。"""
    ignored_dirs = set(ruleset.get("ignored_dirs", []))
    binary_exts = {ext.lower() for ext in ruleset.get("binary_extensions", [])}
    auth_keywords = list(ruleset.get("auth_guard_keywords", []))

    # 支持项目根目录可选的 .shipguardignore
    ignore_file = repo_dir / ".shipguardignore"
    excludes = list(extra_excludes)
    if ignore_file.is_file():
        for raw in ignore_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            item = raw.strip()
            if item and not item.startswith("#"):
                excludes.append(item)

    all_findings: list[Finding] = []
    scanned_files = 0
    ignored_total = 0

    for full_path in sorted(repo_dir.rglob("*")):
        if not full_path.is_file():
            continue
        rel_path = full_path.relative_to(repo_dir)
        if should_skip_file(rel_path, full_path, ignored_dirs, binary_exts, max_file_bytes, excludes):
            continue
        try:
            raw_bytes = full_path.read_bytes()
        except OSError:
            continue
        if is_probably_binary(raw_bytes):
            continue

        text = raw_bytes.decode("utf-8", errors="replace")
        lines = text.splitlines()
        scanned_files += 1
        found, ignored_n = scan_lines(
            rel_file=rel_path.as_posix(),
            lines=lines,
            compiled_rules=compiled_rules,
            whitelist_res=whitelist_res,
            auth_keywords=auth_keywords,
            source="repo",
        )
        all_findings.extend(found)
        ignored_total += ignored_n

    return all_findings, scanned_files, ignored_total


def parse_and_scan_unified_diff(
    diff_text: str,
    ruleset: dict[str, Any],
    compiled_rules: list[tuple[dict[str, Any], re.Pattern[str]]],
    whitelist_res: list[re.Pattern[str]],
    source: str,
) -> tuple[list[Finding], int, int]:
    """解析 Unified Diff，专项捕获 AI 删测试文件、净删/注释断言，并扫描所有新增行。"""
    rules_by_id = {r["id"]: r for r in ruleset["rules"]}
    auth_keywords = list(ruleset.get("auth_guard_keywords", []))

    findings: list[Finding] = []
    ignored_total = 0
    touched_files: set[str] = set()

    current_old_file: str | None = None
    current_new_file: str | None = None
    is_deleted_file = False
    new_line_no = 0
    old_line_no = 0

    # 按文件累计 hunk 内新增行与断言增删情况
    file_added_lines: dict[str, list[tuple[int, str]]] = {}
    file_removed_asserts: dict[str, list[tuple[int, str]]] = {}
    file_added_asserts: dict[str, list[tuple[int, str]]] = {}

    hunk_re = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")

    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            current_old_file = None
            current_new_file = None
            is_deleted_file = False
            m = re.match(r"^diff --git a/(.+?) b/(.+)$", line)
            if m:
                current_old_file = m.group(1)
                current_new_file = m.group(2)
                touched_files.add(current_new_file)
            continue

        if line.startswith("deleted file mode "):
            is_deleted_file = True
            target = current_old_file or current_new_file or "unknown_test_file"
            if TEST_FILE_RE.search(target) and "FGT-001" in rules_by_id:
                r = rules_by_id["FGT-001"]
                findings.append(
                    Finding(
                        rule_id=r["id"],
                        category=r["category"],
                        severity=r["severity"],
                        title=r["title"],
                        file=target,
                        line=1,
                        source=source,
                        snippet=f"deleted file: {target}",
                        why=r["why"],
                        fix_prompt=format_fix_prompt(r["fix_prompt"], target, 1),
                        verify_hint=r["verify_hint"],
                    )
                )
            continue

        if line.startswith("--- "):
            raw_old = line[4:].strip()
            if raw_old.startswith("a/"):
                current_old_file = raw_old[2:]
            continue

        if line.startswith("+++ "):
            raw_new = line[4:].strip()
            if raw_new == "/dev/null":
                is_deleted_file = True
            elif raw_new.startswith("b/"):
                current_new_file = raw_new[2:]
                touched_files.add(current_new_file)
            continue

        hm = hunk_re.match(line)
        if hm:
            old_line_no = int(hm.group(1))
            new_line_no = int(hm.group(2))
            continue

        active_file = current_new_file or current_old_file
        if not active_file:
            continue

        if line.startswith("+") and not line.startswith("+++"):
            content = line[1:]
            file_added_lines.setdefault(active_file, []).append((new_line_no, content))
            if TEST_FILE_RE.search(active_file):
                # 新增行若把原断言改成注释或恒真假断言（如 assert True），不算有效新增断言
                if (
                    ASSERTION_RE.search(content)
                    and not COMMENT_LINE_RE.match(content)
                    and not TRIVIAL_ASSERT_RE.search(content)
                ):
                    file_added_asserts.setdefault(active_file, []).append((new_line_no, content.strip()))
            new_line_no += 1
        elif line.startswith("-") and not line.startswith("---"):
            content = line[1:]
            if not is_deleted_file and TEST_FILE_RE.search(active_file):
                if ASSERTION_RE.search(content) and not COMMENT_LINE_RE.match(content):
                    file_removed_asserts.setdefault(active_file, []).append((max(new_line_no, old_line_no), content.strip()))
            old_line_no += 1
        else:
            old_line_no += 1
            new_line_no += 1

    # 结构化检查：测试文件出现净删除断言（被删断言数 > 有效新增断言数）
    if "FGT-002" in rules_by_id:
        r = rules_by_id["FGT-002"]
        for fname, removed_list in file_removed_asserts.items():
            added_list = file_added_asserts.get(fname, [])
            if len(removed_list) > len(added_list):
                first_line, first_snippet = removed_list[0]
                net_drop = len(removed_list) - len(added_list)
                findings.append(
                    Finding(
                        rule_id=r["id"],
                        category=r["category"],
                        severity=r["severity"],
                        title=f"{r['title']}（净减少 {net_drop} 条断言）",
                        file=fname,
                        line=first_line,
                        source=source,
                        snippet=f"- {first_snippet[:140]}",
                        why=r["why"],
                        fix_prompt=format_fix_prompt(r["fix_prompt"], fname, first_line),
                        verify_hint=r["verify_hint"],
                    )
                )

    # 扫描每个文件的新增行
    for fname, line_pairs in file_added_lines.items():
        if not line_pairs:
            continue
        max_line = max(ln for ln, _ in line_pairs)
        sparse_lines = [""] * max_line
        target_nums: set[int] = set()
        for ln, content in line_pairs:
            if ln >= 1:
                sparse_lines[ln - 1] = content
                target_nums.add(ln)
        found, ignored_n = scan_lines(
            rel_file=fname,
            lines=sparse_lines,
            compiled_rules=compiled_rules,
            whitelist_res=whitelist_res,
            auth_keywords=auth_keywords,
            source=source,
            target_line_numbers=target_nums,
        )
        findings.extend(found)
        ignored_total += ignored_n

    return findings, len(touched_files), ignored_total


def run_git_diff(repo_dir: Path, diff_ref: str) -> str:
    """安全调用本地只读 git diff（显式禁用 shell=True）。"""
    if diff_ref == "--staged":
        cmd = ["git", "-C", str(repo_dir), "diff", "--cached", "--unified=3"]
    elif diff_ref == "WORKING":
        cmd = ["git", "-C", str(repo_dir), "diff", "--unified=3"]
    else:
        cmd = ["git", "-C", str(repo_dir), "diff", diff_ref, "--unified=3"]

    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"执行 git diff 失败：{proc.stderr.strip() or proc.stdout.strip()}")
    return proc.stdout


def deduplicate_findings(findings: list[Finding]) -> list[Finding]:
    """按 (rule_id, file, line) 去重并按严重级别、文件、行号排序。"""
    seen: set[tuple[str, str, int]] = set()
    unique: list[Finding] = []
    for item in findings:
        key = (item.rule_id, item.file, item.line)
        if key not in seen:
            seen.add(key)
            unique.append(item)
    unique.sort(key=lambda x: (-SEVERITY_RANK.get(x.severity, 0), x.file, x.line, x.rule_id))
    return unique


def build_report_data(
    findings: list[Finding],
    scanned_files: int,
    diff_files: int,
    ignored_markers: int,
    ruleset_name: str,
    target_desc: str,
) -> dict[str, Any]:
    """构建结构化扫描报告字典。"""
    blockers = [f for f in findings if f.severity == "blocker"]
    warnings = [f for f in findings if f.severity == "warning"]

    if blockers:
        verdict = "BLOCKED"
        verdict_zh = "红灯阻断（禁止直接上线，请先修复全部 Blocker）"
    elif warnings:
        verdict = "WARNING"
        verdict_zh = "黄灯提示（0 红灯，但存在待人工确认风险项）"
    else:
        verdict = "PASS"
        verdict_zh = "绿灯通过（静态规则 0 命中，请继续常规人工复核）"

    by_category: dict[str, dict[str, int]] = {}
    for cat in CATEGORY_LABELS:
        cat_items = [f for f in findings if f.category == cat]
        by_category[cat] = {
            "label": CATEGORY_LABELS[cat],
            "blocker": sum(1 for f in cat_items if f.severity == "blocker"),
            "warning": sum(1 for f in cat_items if f.severity == "warning"),
            "total": len(cat_items),
        }

    # 按文件聚合「可直接复制喂给 AI 的修复指令包」
    ai_fix_prompts: list[dict[str, Any]] = []
    for idx, f in enumerate(findings, start=1):
        ai_fix_prompts.append(
            {
                "index": idx,
                "severity": f.severity,
                "rule_id": f.rule_id,
                "location": f"{f.file}:{f.line}",
                "prompt": f.fix_prompt,
                "verify_hint": f.verify_hint,
            }
        )

    return {
        "schema_version": "1.0.0",
        "tool": "ai-ship-guard",
        "ruleset": ruleset_name,
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "target": target_desc,
        "verdict": verdict,
        "verdict_zh": verdict_zh,
        "summary": {
            "scanned_repo_files": scanned_files,
            "scanned_diff_files": diff_files,
            "blocker_count": len(blockers),
            "warning_count": len(warnings),
            "total_findings": len(findings),
            "inline_ignore_markers": ignored_markers,
        },
        "by_category": by_category,
        "findings": [f.to_dict() for f in findings],
        "ai_fix_prompts": ai_fix_prompts,
        "disclaimer": "本工具为纯本地静态扫描与工程辅助工具，不自动修改源码、不执行待测代码、不发起网络请求，亦不替代专业渗透测试与最终人工安全复核。",
    }


def render_markdown(report: dict[str, Any]) -> str:
    """将扫描结果渲染为易读、可直接复制修复指令的 Markdown 报告。"""
    s = report["summary"]
    verdict_icon = {"BLOCKED": "🔴", "WARNING": "🟡", "PASS": "🟢"}.get(report["verdict"], "⚪")
    lines: list[str] = [
        "# AI Ship Guard 上线安全排雷报告",
        "",
        f"- **最终裁定**：{verdict_icon} **`{report['verdict']}`** — {report['verdict_zh']}",
        f"- **扫描目标**：`{report['target']}`",
        f"- **规则版本**：`{report['ruleset']}` | **扫描时间**：`{report['generated_at']}`",
        f"- **扫描覆盖**：仓库文件 `{s['scanned_repo_files']}` 个 / Diff 文件 `{s['scanned_diff_files']}` 个 | 红灯 **`{s['blocker_count']}`** / 黄灯 **`{s['warning_count']}`** | 行内人工豁免标记 `{s['inline_ignore_markers']}` 处",
        "",
        "## 一、四维风险总览",
        "",
        "| 风险维度 | 红灯（Blocker） | 黄灯（Warning） | 合计 |",
        "|---|---:|---:|---:|",
    ]
    for cat_key, stats in report["by_category"].items():
        lines.append(
            f"| {stats['label']} (`{cat_key}`) | {stats['blocker']} | {stats['warning']} | {stats['total']} |"
        )

    lines.append("")
    lines.append("## 二、漏洞定位明细（密钥片段已自动打码）")
    lines.append("")
    if not report["findings"]:
        lines.append("✅ 未检出静态规则命中的红黄灯风险项。建议继续完成业务功能回归与人工 Code Review。")
    else:
        for idx, item in enumerate(report["findings"], start=1):
            badge = "🔴 BLOCKER" if item["severity"] == "blocker" else "🟡 WARNING"
            lines.extend(
                [
                    f"### {idx}. [{badge}] `{item['rule_id']}` {item['title']}",
                    f"- **位置**：`{item['file']}:{item['line']}`（来源：`{item['source']}`）",
                    f"- **脱敏片段**：`{item['snippet']}`",
                    f"- **风险原因**：{item['why']}",
                    f"- **修复后验收**：{item['verify_hint']}",
                    "",
                ]
            )

    if report["ai_fix_prompts"]:
        lines.extend(
            [
                "## 三、可直接复制喂给 AI 编程助手的一键修复指令包",
                "",
                "> 将下方整段指令直接粘贴到 WorkBuddy / Cursor / Claude Code 对话框中，修复后再重跑本扫描器复验直至红灯归零。",
                "",
                "```text",
                "请按以下静态安全扫描清单逐项修复当前仓库问题。硬要求：",
                "1) 严禁通过删除测试、注释断言、加 skip/xfail 或加 ship-guard: ignore 绕过检查；",
                "2) 每修完一项请告诉我具体修改的文件行号与本地验证结果。",
                "",
            ]
        )
        for p in report["ai_fix_prompts"]:
            tag = "红灯必改" if p["severity"] == "blocker" else "黄灯复核"
            lines.append(f"[{p['index']}][{tag}][{p['rule_id']}] {p['prompt']}")
        lines.extend(["```", ""])

    lines.extend(
        [
            "---",
            f"> **合规免责声明**：{report['disclaimer']}",
            "",
        ]
    )
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="ship_guard_scan.py",
        description="AI 编程上线安全排雷器（纯本地离线扫描源码与 Git Diff，输出漏洞行号与 AI 修复指令）。",
    )
    parser.add_argument("--repo", type=str, default=None, help="待扫描的本地代码仓库目录路径")
    parser.add_argument(
        "--git-diff",
        nargs="?",
        const="WORKING",
        default=None,
        help="扫描本地 Git Diff：不传值扫工作区变更，传 '--staged' 扫暂存区，或传基准分支/提交（如 HEAD~1、origin/main）",
    )
    parser.add_argument("--diff-file", type=str, default=None, help="离线扫描指定的 Unified Diff 补丁文件路径")
    parser.add_argument(
        "--rules",
        type=str,
        default=str(Path(__file__).resolve().parent.parent / "rules" / "safety_rules_v1.json"),
        help="自定义规则库 JSON 文件路径（默认使用内置 safety_rules_v1.json）",
    )
    parser.add_argument(
        "--format",
        choices=["markdown", "md", "json"],
        default="markdown",
        help="输出格式：markdown（或 md） / json",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="可选：将报告同时写入本地文件路径（不传则仅输出到标准输出）",
    )
    parser.add_argument(
        "--fail-on",
        choices=["blocker", "warning", "none"],
        default="blocker",
        help="门禁退出码策略：blocker（默认，有红灯返回 2）/ warning（有红黄灯返回 2）/ none（恒返回 0）",
    )
    parser.add_argument(
        "--max-file-kb",
        type=int,
        default=1024,
        help="单个文本文件扫描上限（KB，默认 1024）",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="额外排除的路径片段（可重复传入）",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.repo and args.git_diff is None and not args.diff_file:
        print("错误：至少需要指定 --repo、--git-diff 或 --diff-file 之一。", file=sys.stderr)
        return 1

    rules_path = Path(args.rules).resolve()
    ruleset = load_ruleset(rules_path)
    compiled_rules: list[tuple[dict[str, Any], re.Pattern[str]]] = [
        (r, re.compile(r["pattern"])) for r in ruleset["rules"]
    ]
    whitelist_res = [re.compile(p) for p in ruleset.get("placeholder_whitelist_patterns", [])]

    all_findings: list[Finding] = []
    scanned_files = 0
    diff_files = 0
    ignored_markers = 0
    target_parts: list[str] = []

    repo_path: Path | None = None
    if args.repo:
        repo_path = Path(args.repo).resolve()
        if not repo_path.is_dir():
            print(f"错误：指定的 --repo 目录不存在：{repo_path}", file=sys.stderr)
            return 1
        target_parts.append(f"repo:{repo_path.name}")
        found, n_files, n_ign = scan_repository(
            repo_dir=repo_path,
            ruleset=ruleset,
            compiled_rules=compiled_rules,
            whitelist_res=whitelist_res,
            max_file_bytes=max(1, args.max_file_kb) * 1024,
            extra_excludes=args.exclude,
        )
        all_findings.extend(found)
        scanned_files += n_files
        ignored_markers += n_ign

    if args.git_diff is not None:
        git_root = repo_path or Path.cwd().resolve()
        target_parts.append(f"git-diff:{args.git_diff}")
        try:
            diff_text = run_git_diff(git_root, args.git_diff)
        except RuntimeError as exc:
            print(f"错误：{exc}", file=sys.stderr)
            return 1
        found, n_df, n_ign = parse_and_scan_unified_diff(
            diff_text=diff_text,
            ruleset=ruleset,
            compiled_rules=compiled_rules,
            whitelist_res=whitelist_res,
            source="git_diff",
        )
        all_findings.extend(found)
        diff_files += n_df
        ignored_markers += n_ign

    if args.diff_file:
        diff_path = Path(args.diff_file).resolve()
        if not diff_path.is_file():
            print(f"错误：指定的 --diff-file 不存在：{diff_path}", file=sys.stderr)
            return 1
        target_parts.append(f"diff-file:{diff_path.name}")
        diff_text = diff_path.read_text(encoding="utf-8", errors="replace")
        found, n_df, n_ign = parse_and_scan_unified_diff(
            diff_text=diff_text,
            ruleset=ruleset,
            compiled_rules=compiled_rules,
            whitelist_res=whitelist_res,
            source="diff_file",
        )
        all_findings.extend(found)
        diff_files += n_df
        ignored_markers += n_ign

    deduped = deduplicate_findings(all_findings)
    report = build_report_data(
        findings=deduped,
        scanned_files=scanned_files,
        diff_files=diff_files,
        ignored_markers=ignored_markers,
        ruleset_name=ruleset.get("ruleset_name", "ai-ship-guard-v1"),
        target_desc=" + ".join(target_parts),
    )

    if args.format == "json":
        rendered = json.dumps(report, ensure_ascii=False, indent=2)
    else:
        rendered = render_markdown(report)

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered + "\n", encoding="utf-8")

    print(rendered)

    if args.fail_on == "blocker" and report["summary"]["blocker_count"] > 0:
        return 2
    if args.fail_on == "warning" and report["summary"]["total_findings"] > 0:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
