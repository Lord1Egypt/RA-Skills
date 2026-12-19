#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
skill-doctor V3：发布指引 + 驳回案例库。
体检/预演全绿后输出网页发布步骤指引（引导用户手动走完，不自动发布——平台限制）。
本机检测到 skillhub CLI 则提示"本机可走 CLI 加速"（检测降级，不依赖）。
驳回案例库：每次驳回自动沉淀（原因+整改方案+过审版本），下次同类 skill 体检时提示历史案例。
用法：python publish.py <skill目录> [--platform skillhub|openworkbuddy|both]
     python publish.py --record-reject <skill名> <驳回原因> [--fix 整改方案] [--pass-version 过审版本]
"""
import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# Windows GBK 控制台防崩（专家验证 P1 Bug 3）
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        import os
        os.environ.setdefault("PYTHONIOENCODING", "utf-8")

HERE = Path(__file__).resolve().parent
SKILL_DIR = HERE.parent
CASES_FILE = SKILL_DIR / "cases" / "reject_cases.json"


def detect_cli():
    """检测本机 skillhub CLI（检测降级：有则提示加速，无则不依赖）。"""
    candidates = [
        Path.home() / ".local" / "bin" / "skillhub",
        Path.home() / ".skillhub" / "skills_store_cli.py",
    ]
    for c in candidates:
        if c.exists():
            return True
    return False


def pack_zip(skill_dir: Path, out_zip: Path):
    """打包 zip（SKILL.md 在根，避免嵌套子目录——开放平台驳回死因之二）。"""
    import zipfile
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in skill_dir.rglob("*"):
            if any(part in {".git", "__pycache__", ".idea", ".vscode"} for part in p.parts):
                continue
            if p.is_file():
                zf.write(p, p.relative_to(skill_dir))
    return out_zip


def build_guide(skill_dir: Path, platform: str, zip_path: Path):
    print("# 发布指引（AI 生成，用户手动执行——平台限制，工具不代劳）")
    print(f"- 对象：{skill_dir}")
    print(f"- 平台：{platform}")
    print(f"- 打包产物：{zip_path}（SKILL.md 在根）")
    print()

    if platform == "skillhub":
        print("## SkillHub 网页发布步骤")
        print("1. 浏览器打开 https://skillhub.cn/dashboard/publish（登录态）")
        print("2. 选「发布 Skill」→「普通 Skill」→「本地上传」→ 选上面那个 zip")
        print("3. 核对 slug（**发布后不可改**，确认未占用）、中文名称、描述、版本")
        print("4. 一级分类/二级标签选定；图标 jpg/png/webp ≤5MB（64×64 至 4096×4096）")
        print("5. 点「提交审核」——三线审核（内容合规+科恩漏洞扫描+云鼎 AI 评估）")
        print()
        cli = detect_cli()
        if cli:
            print("## 本机 CLI 加速路径（可选）")
            print("本机已装 skillhub CLI（官方 COS 分发）——可全自动：")
            print("```bash")
            print("skillhub publish <zip路径> --changelog \"首次发布：<一句话>\" --host https://api.skillhub.cn --json")
            print("```")
            print("回执含 skillId/version/status。409 VERSION_EXISTS → 升号重发。")
        else:
            print("ℹ️ 本机未装 CLI，走网页步骤（普适路径）")
        print()
    else:
        print("## 开放平台网页发布步骤")
        print("1. 浏览器打开 https://open.workbuddy.cn/skill/all（微信扫码登录）")
        print("2. 点「添加技能」→「创建技能」或上传代码包 → 选上面那个 zip")
        print("3. 第②步确认信息（名称/介绍/版本由包内 frontmatter 解析，**锁只读不可改**——发布前写全）")
        print("4. 分类选「效率工具」、类目「工具-办公」；首技能免费（过审才放开付费）")
        print("5. 第③步点「提交审核」——**最后一步人工扫码上传代码包**（内置浏览器传不了文件，Edge 能传但没登录——死结如实标注）")
        print()
        print("⚠️ 平台干净环境实测评分（及格线 60）：发布前建议先跑 rehearse.py 四相预演，环境层缺陷修完再提审。")
        print()

    print("## 发布后")
    print("- 保存 skillId/版本号/详情页链接（交接单必填）")
    print("- 驳回 → 跑 publish.py --record-reject 沉淀案例 → 按整改方案改 → 重打包重提审")
    print("- 升号：版本冲突 409 VERSION_EXISTS → version 升号 + CHANGELOG 记录 + 重打包重发")


def record_reject(skill_name: str, reason: str, fix: str = "", pass_version: str = ""):
    CASES_FILE.parent.mkdir(parents=True, exist_ok=True)
    cases = []
    if CASES_FILE.exists():
        try:
            cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
        except Exception:
            cases = []
    cases.append({
        "skill": skill_name,
        "reject_reason": reason,
        "fix_plan": fix,
        "pass_version": pass_version,
        "recorded_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    })
    CASES_FILE.write_text(json.dumps(cases, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✅ 驳回案例已沉淀（{len(cases)} 条）：{CASES_FILE}")
    print(f"   原因：{reason}")
    if fix:
        print(f"   整改：{fix}")
    if pass_version:
        print(f"   过审版本：{pass_version}")


def show_cases(skill_name: str = ""):
    if not CASES_FILE.exists():
        print("ℹ️ 驳回案例库为空（还没有沉淀过案例）")
        return
    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    hits = [c for c in cases if not skill_name or skill_name in c["skill"]]
    if not hits:
        print(f"ℹ️ 案例库里没有与「{skill_name}」相关的驳回案例")
        return
    print(f"## 历史驳回案例（与「{skill_name}」相关，{len(hits)} 条）")
    for c in hits:
        print(f"- [{c['recorded_at']}] {c['skill']}：{c['reject_reason']}")
        if c["fix_plan"]:
            print(f"  整改方案：{c['fix_plan']}")
        if c["pass_version"]:
            print(f"  过审版本：{c['pass_version']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("skill_dir", nargs="?", help="skill 目录（生成发布指引）")
    ap.add_argument("--platform", default="both", choices=["skillhub", "openworkbuddy", "both"])
    ap.add_argument("--record-reject", nargs=2, metavar=("SKILL", "REASON"), help="沉淀驳回案例")
    ap.add_argument("--fix", default="", help="整改方案（配 --record-reject）")
    ap.add_argument("--pass-version", default="", help="过审版本（配 --record-reject）")
    ap.add_argument("--cases", metavar="SKILL", help="查历史驳回案例")
    args = ap.parse_args()

    if args.record_reject:
        record_reject(args.record_reject[0], args.record_reject[1], args.fix, args.pass_version)
        return
    if args.cases:
        show_cases(args.cases)
        return
    if not args.skill_dir:
        ap.error("需要 skill 目录，或用 --record-reject / --cases")
    skill_dir = Path(args.skill_dir).resolve()
    if not skill_dir.is_dir():
        print(f"❌ 目录不存在：{skill_dir}")
        sys.exit(1)

    platforms = ["skillhub", "openworkbuddy"] if args.platform == "both" else [args.platform]
    stamp = datetime.now().strftime("%Y%m%d%H%M")
    # V2 缺陷 1：名称占用预检——发布前查 name/display_name/slug 是否被占用，避免提交时才失败
    skill_md = skill_dir / "SKILL.md"
    if skill_md.exists():
        import re as _re
        text = skill_md.read_text(encoding="utf-8", errors="replace")
        m = _re.match(r"^---\s*\n(.*?)\n---\s*\n", text, _re.S)
        name_val = display_val = slug_val = ""
        if m:
            for line in m.group(1).splitlines():
                km = _re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
                if not km:
                    continue
                k, v = km.group(1), km.group(2).strip().strip("'\"")
                if k == "name":
                    name_val = v
                elif k in ("displayName", "display_name"):
                    display_val = v
                elif k == "slug":
                    slug_val = v
        if name_val or display_val or slug_val:
            print("## 名称占用预检（发布前查，避免提交时才失败）")
            print(f"- name 候选：{name_val or '（未填）'}")
            print(f"- display_name 候选：{display_val or '（未填）'}")
            print(f"- slug 候选：{slug_val or '（未填）'}")
            print("- ⚠️ 名称占用需联网查平台（开放平台技能列表页搜索 / SkillHub download?slug=<候选>），")
            print("  占用即提示改名，不用真提交才发现")
            print()
    for pf in platforms:
        zip_path = skill_dir.parent / f"{skill_dir.name}-publish-{stamp}.zip"
        pack_zip(skill_dir, zip_path)
        print(f"### 平台：{pf}")
        build_guide(skill_dir, pf, zip_path)
        print()


if __name__ == "__main__":
    main()
