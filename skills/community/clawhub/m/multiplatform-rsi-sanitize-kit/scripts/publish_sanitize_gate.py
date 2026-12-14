#!/usr/bin/env python3
"""公开发稿前双保险安检门禁（publish_sanitize_gate.py）。

100% 本地离线、零外部依赖，包含三大检查引擎：
1. 5 大敏感信息泄露阻断（本机用户路径 / 内网 IP / API Key / 数据库密码 / 个人隐私）+ 可选自定义敏感词表，自动对疑似凭据中段打码；
2. AI 公报味与空洞黑话量化评分（每千字密度）+ 逐词大白话替换建议；
3. 无源裸数字提示器（检测百分比/倍数等强声明数字是否缺少时间、样本或来源口径）。
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# 用于匹配需要附带来源/时间口径的强声明数值（如 95%、3.5倍、10x、500万）
BOLD_CLAIM_NUM_RE = re.compile(r"(?:\d+(?:\.\d+)?\s*%|(?<![A-Za-z0-9])\d+(?:\.\d+)?\s*(?:倍|[xX]\b|万|亿))")
TEXT_EXTS = {".md", ".txt", ".markdown", ".rst", ".html", ".json", ".yaml", ".yml", ".csv"}


@dataclasses.dataclass
class SanitizeIssue:
    rule_id: str
    category: str
    severity: str  # blocker | warning
    title: str
    file: str
    line: int
    snippet: str
    fix_hint: str

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def mask_match(text: str, rx: re.Pattern[str]) -> str:
    """对疑似敏感密钥或联系方式自动中段打码，防止扫描输出二次泄露。"""

    def _sub(m: re.Match[str]) -> str:
        raw = m.group(0)
        if len(raw) <= 8:
            return "***REDACTED***"
        return f"{raw[:4]}***REDACTED***{raw[-3:]}"

    return rx.sub(_sub, text)


def redact_all_masked(text: str, compiled_patterns: list[tuple[dict[str, Any], re.Pattern[str]]]) -> str:
    """对整行应用全部 mask_value=True 规则统一打码，防止同行多规则命中时从其他规则 snippet 漏出明文密钥。"""
    out = text
    for rule, rx in compiled_patterns:
        if rule.get("mask_value"):
            out = mask_match(out, rx)
    return out


def collect_target_files(input_path: Path) -> list[Path]:
    if input_path.is_file():
        return [input_path]
    files: list[Path] = []
    for p in sorted(input_path.rglob("*")):
        if p.is_file() and p.suffix.lower() in TEXT_EXTS and "__pycache__" not in p.parts:
            files.append(p)
    return files


def scan_draft_file(
    file_path: Path,
    base_root: Path,
    sanitize_cfg: dict[str, Any],
    jargon_cfg: dict[str, Any],
    custom_deny_words: list[str],
) -> dict[str, Any]:
    """对单个草稿文件执行敏感泄露、公报味密度与无源裸数字三重质检。"""
    text = file_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    rel_name = file_path.relative_to(base_root).as_posix() if file_path != base_root else file_path.name

    whitelist_res = [re.compile(p) for p in sanitize_cfg.get("placeholder_whitelist", [])]
    compiled_patterns = [(r, re.compile(r["pattern"])) for r in sanitize_cfg.get("patterns", [])]
    jargon_items = jargon_cfg.get("jargon_items", [])
    evidence_markers = jargon_cfg.get("evidence_context_markers", [])

    security_issues: list[SanitizeIssue] = []
    jargon_hits: dict[str, dict[str, Any]] = {}
    unsourced_numbers: list[dict[str, Any]] = []

    for idx, raw_line in enumerate(lines, start=1):
        stripped = raw_line.strip()
        if not stripped:
            continue

        # 1. 敏感泄露检测
        is_whitelisted = any(wr.search(raw_line) for wr in whitelist_res)
        safe_line_snippet = redact_all_masked(stripped, compiled_patterns)
        for rule, rx in compiled_patterns:
            if rx.search(raw_line):
                if is_whitelisted and rule["category"] in {"secret_token", "private_network", "personal_sensitive"}:
                    continue
                snippet = safe_line_snippet
                security_issues.append(
                    SanitizeIssue(
                        rule_id=rule["id"],
                        category=rule["category"],
                        severity=rule["severity"],
                        title=rule["title"],
                        file=rel_name,
                        line=idx,
                        snippet=snippet[:150],
                        fix_hint=rule["fix_hint"],
                    )
                )

        # 1b. 用户自定义私有敏感词检测（如内部项目代号、私有域名、真名等）
        for word in custom_deny_words:
            if word and word in raw_line:
                security_issues.append(
                    SanitizeIssue(
                        rule_id="SAN-CUSTOM-001",
                        category="custom_deny",
                        severity="blocker",
                        title="命中用户自定义禁止外发敏感词",
                        file=rel_name,
                        line=idx,
                        snippet=stripped.replace(word, "***CUSTOM_REDACTED***")[:150],
                        fix_hint="删除或脱敏替换该自定义内部词后再发稿。",
                    )
                )

        # 2. 公报味/黑话统计
        for item in jargon_items:
            w = item["word"]
            cnt = raw_line.count(w)
            if cnt > 0:
                entry = jargon_hits.setdefault(
                    w, {"word": w, "count": 0, "lines": [], "plain_alt": item["plain_alt"]}
                )
                entry["count"] += cnt
                if idx not in entry["lines"]:
                    entry["lines"].append(idx)

        # 3. 无源裸数字提示（跳过 Markdown 标题编号与代码块边界）
        if not stripped.startswith("```") and not stripped.startswith("#"):
            nums = BOLD_CLAIM_NUM_RE.findall(stripped)
            if nums:
                has_evidence = any(mk in stripped for mk in evidence_markers)
                if not has_evidence:
                    unsourced_numbers.append(
                        {
                            "file": rel_name,
                            "line": idx,
                            "numbers": nums[:4],
                            "snippet": safe_line_snippet[:140],
                            "hint": "该句包含强声明倍率/百分比，但同句未见时间、样本或来源口径（如『实测』『2026年Q4财报』『30天账单』），建议补齐证据来源防止被质疑水文或幻觉。",
                        }
                    )

    effective_chars = len(re.sub(r"\s+", "", text))
    total_jargon = sum(v["count"] for v in jargon_hits.values())
    jargon_density = round((total_jargon / max(effective_chars, 1)) * 1000, 2)

    return {
        "file": rel_name,
        "char_count": effective_chars,
        "security_issues": [x.to_dict() for x in security_issues],
        "jargon_count": total_jargon,
        "jargon_density_per_1k": jargon_density,
        "jargon_hits": sorted(jargon_hits.values(), key=lambda x: (-x["count"], x["word"])),
        "unsourced_numbers": unsourced_numbers,
    }


def render_markdown(report: dict[str, Any]) -> str:
    s = report["summary"]
    icon = {"BLOCKED": "🔴", "WARNING": "🟡", "PASS": "🟢"}.get(report["verdict"], "⚪")
    lines = [
        "# 多平台公开发稿前安检报告（`publish_sanitize_gate`）",
        "",
        f"- **最终裁定**：{icon} **`{report['verdict']}`** — {report['verdict_zh']}",
        f"- **检查目标**：`{report['target']}` | **文件数**：`{s['files_scanned']}` | **总有效字数**：`{s['total_chars']}`",
        f"- **敏感泄露统计**：红灯 **`{s['security_blockers']}`** / 黄灯 **`{s['security_warnings']}`**",
        f"- **内容去水统计**：AI 公报黑话 **`{s['total_jargon_hits']}`** 次（密度 **`{s['avg_jargon_density_per_1k']}`** 次/千字） | 无源裸数字提示 **`{s['unsourced_number_count']}`** 处",
        "",
        "## 一、敏感信息脱敏红线核查（密钥已自动打码）",
        "",
    ]
    if not report["security_issues"]:
        lines.append("✅ 未检出本机路径、内网 IP、明文密钥或自定义敏感词泄露。")
    else:
        for i, issue in enumerate(report["security_issues"], start=1):
            badge = "🔴 BLOCKER" if issue["severity"] == "blocker" else "🟡 WARNING"
            lines.extend(
                [
                    f"{i}. **[{badge}] `{issue['rule_id']}` {issue['title']}**",
                    f"   - 位置：`{issue['file']}:{issue['line']}`",
                    f"   - 脱敏片段：`{issue['snippet']}`",
                    f"   - 处理建议：{issue['fix_hint']}",
                ]
            )

    lines.extend(["", "## 二、去公报化 & AI 翻译腔诊断", ""])
    if not report["jargon_summary"]:
        lines.append("🟢 0 公报黑话，语言风格自然接地气！")
    else:
        lines.extend(["| 命中黑话 | 次数 | 大白话替换建议 |", "|---|---:|---|"])
        for j in report["jargon_summary"][:15]:
            lines.append(f"| `{j['word']}` | {j['count']} | {j['plain_alt']} |")

    lines.extend(["", "## 三、无源裸数字与证据口径核查", ""])
    if not report["unsourced_numbers"]:
        lines.append("🟢 文中核心百分比/倍率均附带清晰上下文口径。")
    else:
        for u in report["unsourced_numbers"][:15]:
            lines.append(f"- `{u['file']}:{u['line']}`（数字 `{', '.join(u['numbers'])}`）：`{u['snippet']}`")
            lines.append(f"  - 建议：{u['hint']}")

    lines.extend(
        [
            "",
            "---",
            f"> **合规免责声明**：{report['disclaimer']}",
            "",
        ]
    )
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    base_rules = Path(__file__).resolve().parent.parent / "rules"
    parser = argparse.ArgumentParser(
        prog="publish_sanitize_gate.py",
        description="公开发稿前纯本地敏感脱敏 + 去公报化黑话评分 + 无源裸数字检查 CLI。",
    )
    parser.add_argument("--input", required=True, help="待检草稿文件或草稿目录路径")
    parser.add_argument("--sanitize-rules", default=str(base_rules / "sanitize_patterns_v1.json"))
    parser.add_argument("--jargon-rules", default=str(base_rules / "jargon_blacklist_zh.json"))
    parser.add_argument("--custom-deny", default=None, help="可选：用户自定义敏感词列表文件（每行一个词）")
    parser.add_argument("--format", choices=["markdown", "md", "json"], default="markdown")
    parser.add_argument("--output", default=None, help="可选：报告落盘路径")
    parser.add_argument("--fail-on", choices=["blocker", "warning", "none"], default="blocker")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    target = Path(args.input).resolve()
    if not target.exists():
        print(f"错误：待检路径不存在：{target}", file=sys.stderr)
        return 1

    sanitize_cfg = load_json(Path(args.sanitize_rules).resolve())
    jargon_cfg = load_json(Path(args.jargon_rules).resolve())

    custom_deny: list[str] = []
    if args.custom_deny:
        cd_path = Path(args.custom_deny).resolve()
        if cd_path.is_file():
            custom_deny = [
                ln.strip()
                for ln in cd_path.read_text(encoding="utf-8").splitlines()
                if ln.strip() and not ln.strip().startswith("#")
            ]

    files = collect_target_files(target)
    base_root = target if target.is_dir() else target.parent

    all_sec: list[dict[str, Any]] = []
    all_unsourced: list[dict[str, Any]] = []
    merged_jargon: dict[str, dict[str, Any]] = {}
    total_chars = 0

    for fp in files:
        res = scan_draft_file(fp, base_root, sanitize_cfg, jargon_cfg, custom_deny)
        total_chars += res["char_count"]
        all_sec.extend(res["security_issues"])
        all_unsourced.extend(res["unsourced_numbers"])
        for j in res["jargon_hits"]:
            m = merged_jargon.setdefault(j["word"], {"word": j["word"], "count": 0, "plain_alt": j["plain_alt"]})
            m["count"] += j["count"]

    sec_blockers = sum(1 for x in all_sec if x["severity"] == "blocker")
    sec_warnings = sum(1 for x in all_sec if x["severity"] == "warning")
    total_jargon = sum(x["count"] for x in merged_jargon.values())
    avg_density = round((total_jargon / max(total_chars, 1)) * 1000, 2)

    jargon_warn_th = float(jargon_cfg.get("density_warning_per_1k_chars", 4.0))
    jargon_block_th = float(jargon_cfg.get("density_blocker_per_1k_chars", 10.0))

    if sec_blockers > 0:
        verdict = "BLOCKED"
        verdict_zh = "红灯阻断（检出敏感路径/密钥/自定义禁词，严禁直接发布！）"
    elif avg_density >= jargon_block_th:
        verdict = "WARNING"
        verdict_zh = "黄灯重度公报味（无敏感泄露，但 AI 黑话浓度过高，强烈建议先去水再发）"
    elif sec_warnings > 0 or avg_density >= jargon_warn_th or len(all_unsourced) > 0:
        verdict = "WARNING"
        verdict_zh = "黄灯提示（建议复核隐私片段、替换公报黑话或补齐裸数字口径）"
    else:
        verdict = "PASS"
        verdict_zh = "绿灯放行（脱敏与去公报化质检通过）"

    report = {
        "schema_version": "1.0.0",
        "tool": "multiplatform-rsi-sanitize-kit/publish_sanitize_gate",
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "target": target.name,
        "verdict": verdict,
        "verdict_zh": verdict_zh,
        "summary": {
            "files_scanned": len(files),
            "total_chars": total_chars,
            "security_blockers": sec_blockers,
            "security_warnings": sec_warnings,
            "total_jargon_hits": total_jargon,
            "avg_jargon_density_per_1k": avg_density,
            "unsourced_number_count": len(all_unsourced),
        },
        "security_issues": all_sec,
        "jargon_summary": sorted(merged_jargon.values(), key=lambda x: (-x["count"], x["word"])),
        "unsourced_numbers": all_unsourced,
        "disclaimer": "本工具为纯本地发稿前静态自检辅助，不联网、不接入任何第三方平台账号，不替代人工最终审读。",
    }

    rendered = json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report)
    if args.output:
        out_p = Path(args.output)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(rendered + "\n", encoding="utf-8")

    print(rendered)

    if args.fail_on == "blocker" and sec_blockers > 0:
        return 2
    if args.fail_on == "warning" and verdict != "PASS":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
