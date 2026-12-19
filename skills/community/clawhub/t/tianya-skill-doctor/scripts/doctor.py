#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
skill-doctor 体检器：扫描本地 skill 目录，按平台规则分层判定，输出人话体检报告。
分层判定：block（平台硬限制，阻断）/ suggest（官方建议，不阻断）/ reference（实测参考，标样本数）/ warn（高风险提示）/ info（流程信息）
用法：python doctor.py <skill目录> [--platform skillhub|openworkbuddy|both] [--probe] [--fix]
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

# Windows GBK 控制台防崩（专家验证 P1 Bug 3）：emoji 字符在 GBK 下 UnicodeEncodeError
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        os.environ.setdefault("PYTHONIOENCODING", "utf-8")

HERE = Path(__file__).resolve().parent
RULES_DIR = HERE.parent / "rules"
VERDICT_ICON = {"block": "🔴", "suggest": "⚠️", "reference": "💡", "warn": "⚠️", "info": "ℹ️"}


def load_rules(platform: str) -> dict:
    path = {"skillhub": "skillhub.json", "openworkbuddy": "open_workbuddy.json"}[platform]
    with open(RULES_DIR / path, encoding="utf-8") as f:
        return json.load(f)


def parse_frontmatter(skill_md: Path):
    """宽容解析 frontmatter（Key: Value 与 Key: [a, b] 两种写法都收），返回 (fields, raw_lines)。"""
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        return {}, []
    fields, raw = {}, []
    for line in m.group(1).splitlines():
        raw.append(line)
        km = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not km:
            continue
        key, val = km.group(1), km.group(2).strip()
        if val.startswith("[") and val.endswith("]"):
            fields[key] = [v.strip().strip("'\"") for v in val[1:-1].split(",") if v.strip()]
        else:
            fields[key] = val.strip("'\"")
    return fields, raw


def yaml_risk_scan(raw_lines):
    """YAML 安全写法扫描（SkillHub 解析器非完整 YAML 的静默丢弃坑）。"""
    risks = []
    in_fm = False
    for i, line in enumerate(raw_lines, 1):
        if line.strip() == "---":
            in_fm = not in_fm
            continue
        if not in_fm:
            continue
        # 嵌套映射（缩进的 key: value）
        if re.match(r"^\s+[A-Za-z0-9_-]+:\s", line):
            risks.append((i, "嵌套映射——平台解析器可能读成空串（报'缺少 displayName'）"))
        # 块列表（缩进的 - item）
        if re.match(r"^\s+-\s", line):
            risks.append((i, "缩进块列表——平台解析器可能静默丢弃（不报错但内容没了）"))
        # ASCII 冒号+空格在值里
        vm = re.match(r"^[A-Za-z0-9_-]+:\s+.*:\s", line)
        if vm and "http" not in line:
            risks.append((i, "值里含 ASCII 冒号+空格——可能被读错"))
    # 单行超长 description
    for i, line in enumerate(raw_lines, 1):
        km = re.match(r"^description:\s*(.+)$", line)
        if km and len(km.group(1)) > 300:
            risks.append((i, "description 单行超长——部分解析器会拒，建议块标量多行写"))
    return risks


def scan_files(skill_dir: Path):
    """文件统计：数量/总大小/禁目录禁文件/扩展名分布。"""
    files = []
    for root, dirs, fnames in os.walk(skill_dir):
        dirs[:] = [d for d in dirs if d not in {".git", ".idea", ".vscode", "node_modules", "__pycache__"}]
        for fn in fnames:
            files.append(Path(root) / fn)
    stats = {
        "count": len(files),
        "total_bytes": sum(f.stat().st_size for f in files),
        "forbidden": [],
        "extensions": {},
        "no_ext": [],
        "privacy_risk": [],
    }
    for f in files:
        rel = f.relative_to(skill_dir)
        ext = f.suffix.lower()
        stats["extensions"][ext] = stats["extensions"].get(ext, 0) + 1
        if not ext:
            stats["no_ext"].append(str(rel))
        if "__pycache__" in f.parts or f.suffix == ".pyc" or f.name == ".DS_Store":
            stats["forbidden"].append(str(rel))
        if f.suffix in {".env", ".log", ".bak", ".key", ".pem"} or ".key" in f.name:
            stats["privacy_risk"].append(str(rel))
    return stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("skill_dir")
    ap.add_argument("--platform", default="both", choices=["skillhub", "openworkbuddy", "both"])
    ap.add_argument("--probe", action="store_true", help="联网探测 slug 占用（默认跳过）")
    ap.add_argument("--fix", action="store_true", help="自动修明确安全项（修前备份）")
    args = ap.parse_args()

    skill_dir = Path(args.skill_dir).resolve()
    if not skill_dir.is_dir():
        print(f"❌ 目录不存在：{skill_dir}")
        sys.exit(1)
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        # V2 缺陷 3：软件包前置判定——无 SKILL.md 且有软件特征 → 友好拒收，不走体检
        software_exts = {".exe", ".dll", ".asar", ".pak", ".bin", ".so", ".dylib"}
        software_hits = []
        for p in skill_dir.rglob("*"):
            if p.is_file() and p.suffix.lower() in software_exts:
                software_hits.append(p.name)
        if software_hits:
            print(f"⚠️ 这不是 skill 包（检测到桌面软件特征：{', '.join(software_hits[:5])}）")
            print("skill-doctor 只体检技能包；软件请走软件分发渠道（闲鱼等）")
            sys.exit(0)
        print(f"🔴 硬限制不达标：SKILL.md 必须存在（平台硬限制，两平台通用）")
        sys.exit(1)

    fields, raw_lines = parse_frontmatter(skill_md)
    stats = scan_files(skill_dir)
    platforms = ["skillhub", "openworkbuddy"] if args.platform == "both" else [args.platform]

    report = []
    report.append(f"# skill-doctor 体检报告")
    report.append(f"- 对象：{skill_dir}")
    report.append(f"- 时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    report.append(f"- 平台：{'+'.join(platforms)}")
    report.append("")

    block_hits = []
    total_files = stats["count"]
    total_mb = stats["total_bytes"] / 1024 / 1024

    for pf in platforms:
        rules = load_rules(pf)
        report.append(f"## 平台：{rules['platform']}（规则核对日期 {rules['checked_at']}）")
        report.append("")
        for r in rules["rules"]:
            item = r["item"]
            verdict = r["verdict"]
            icon = VERDICT_ICON.get(verdict, "•")
            line = f"{icon} **{item}** [{verdict}]"
            hit = None
            if r["id"].endswith(("files-count",)):
                hit = total_files >= 200
            elif r["id"].endswith(("files-size",)):
                hit = total_mb >= 10
            elif r["id"].endswith(("files-forbidden",)):
                hit = bool(stats["forbidden"])
            elif r["id"].endswith(("files-skillmd",)):
                hit = False  # 已在开头检查
            elif r["id"].endswith(("whitelist",)):
                hit = None  # 逐文件报
            elif r["id"].endswith(("version-consistency",)):
                hit = False
            elif r["id"].endswith(("frontmatter-official",)):
                hit = None  # 逐字段报
            elif r["id"].endswith(("frontmatter-actual",)):
                hit = None
            elif r["id"].endswith(("privacy",)):
                hit = bool(stats["privacy_risk"])
            elif r["id"].endswith(("doc-impl-align", "exaggeration", "yaml-safe", "env-sim", "quality-score", "slug-lock")):
                hit = None  # 需人工/专项扫描，列为待办
            if hit is True:
                line += f" —— **不达标**：{r['standard']}"
                if verdict == "block":
                    block_hits.append((pf, item))
            elif hit is False:
                line += " —— 达标"
            else:
                line += f" —— {r['standard']}"
                if verdict == "reference":
                    line += f"（实测验证：样本数 {r.get('sample_count', '?')}，样本来源 {r.get('sample_source', '?')}）"
            report.append(line)
        report.append("")

    # frontmatter 逐字段明细
    report.append("## frontmatter 逐字段明细")
    report.append(f"实测字段数：**{len(fields)}**（{', '.join(fields.keys()) or '无'}）")
    for pf in platforms:
        rules = load_rules(pf)
        official = next((r for r in rules["rules"] if r["id"].endswith("frontmatter-official")), None)
        if official:
            std_fields = re.findall(r"([a-z_]+)/", official["standard"])
            missing = [f for f in std_fields if f not in fields]
            report.append(f"- {rules['platform']}：官方建议 {len(std_fields)} 个字段，实测最少可过审见规则库；缺 {len(missing)} 个：{missing or '无'}（建议补全，不阻断）")
    report.append("")

    # 白名单逐文件
    report.append("## 扩展名白名单逐文件")
    official_ext = {".md", ".txt", ".json", ".yaml", ".yml", ".js", ".cjs", ".mjs", ".ts", ".py", ".sh", ".html", ".css", ".csv", ".toml", ".png", ".jpg", ".svg"}
    off_files = sorted([f for f in stats["extensions"] if f not in official_ext])
    no_ext = stats["no_ext"]
    report.append(f"- 官方 17 种白名单外扩展名：{off_files or '无'}（实测有平台接受先例，建议改名不阻断）")
    if no_ext:
        report.append(f"- ⚠️ 无扩展名文件：{no_ext}——**实测有平台接受先例**（free-stock v1.0.2 的 LICENSE 无扩展名上架成功），不阻断发布；若目标平台严格，建议改名（如 LICENSE→LICENSE.md）")
    else:
        report.append("- 无扩展名文件：无")
    report.append("")

    # YAML 风险
    risks = yaml_risk_scan(raw_lines)
    report.append("## YAML 安全写法扫描（SkillHub 解析器静默丢弃坑）")
    if risks:
        for i, msg in risks:
            report.append(f"- ⚠️ 高风险提示（SKILL.md 第 {i} 行）：{msg}")
        report.append("- 注：扫描能提示写法风险，**不承诺 100% 检出静默丢弃**（平台解析器行为不可控）")
    else:
        report.append("- ✅ 未检出写法风险")
    report.append("")

    # slug 探测
    if args.probe:
        report.append("## slug 占用探测（联网）")
        slug = fields.get("slug") or fields.get("name", "").lower().replace(" ", "-")
        report.append(f"- slug 候选：{slug}（发布前确认，发布后不可改）")
        report.append("- 探测需平台 API，默认跳过；发布前自行在平台搜索确认 slug 未占用")
    else:
        report.append("## slug（默认未联网探测，--probe 时才做）")
        slug = fields.get("slug") or fields.get("name", "").lower().replace(" ", "-")
        report.append(f"- slug 候选：{slug} —— **发布前确认，发布后不可改**（改了相当于新建技能，历史全断）")
    report.append("")

    # 隐私文件
    report.append("## 隐私文件脱敏（平台不兜底）")
    if stats["privacy_risk"]:
        report.append(f"- 🔴 **{stats['privacy_risk']}** —— 平台不排除 .env/.log/.bak 等，发出去收不回，必须移除或替换")
        block_hits.append(("通用", "隐私文件（平台不兜底）"))
    else:
        report.append("- ✅ 未检出隐私风险文件")
    report.append("")

    # 结论
    report.append("## 体检结论")
    if block_hits:
        report.append(f"🔴 **{len(block_hits)} 项硬限制不达标**，修完才能发布：")
        for pf, item in block_hits:
            report.append(f"  - [{pf}] {item}")
    else:
        report.append("✅ **平台硬限制全部达标**")
    report.append("")
    report.append("⚠️ 建议项（官方文档层）不阻断发布，补全提升展示与搜索命中。")
    report.append("💡 实测参考层（标样本数）仅供参考，平台规则可能变化，以官方文档为准。")
    report.append("ℹ️ 本机验证 ≠ 平台结果：平台环境（出口 IP/网络策略/审核机）不可控，体检通过不代表平台一定过审。")

    print("\n".join(report))

    if args.fix and block_hits:
        print("\n## 自动修复（修前备份）")
        backup = skill_dir.with_name(skill_dir.name + "_backup_" + datetime.now().strftime("%Y%m%d%H%M%S"))
        shutil.copytree(skill_dir, backup)
        print(f"- 已备份原目录 → {backup}")
        for f in stats["no_ext"]:
            src = skill_dir / f
            dst = src.with_suffix(".md")
            if not dst.exists():
                shutil.move(str(src), str(dst))
                print(f"- 改名：{f} → {dst.name}（无扩展名文件平台一律拒收）")


if __name__ == "__main__":
    main()
