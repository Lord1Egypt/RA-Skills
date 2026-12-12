#!/usr/bin/env python3
"""跨宿主发现技能根目录。

只做「目录是否存在 / 里面有没有 SKILL.md」这类元信息判断，
**不读取任何技能正文**，也不执行任何技能里的命令。

优先级：
  1. --extra 显式传入的目录
  2. 环境变量 SAFER_SKILLS_ROOTS（用 os.pathsep 分隔）
  3. 常见宿主的默认安装位置（存在才纳入）

用法：
  python3 scripts/discover_roots.py            # 输出 JSON：roots + skills
  python3 scripts/discover_roots.py --roots-only   # 只输出空格分隔的 roots，便于直接喂给 scan
"""
import argparse
import json
import os
import sys

# 常见宿主的技能安装位置。存在才会被采用，不存在不报错。
CANDIDATES = [
    "~/.claude/skills",
    "~/.openclaw/skills",
    "~/.config/openclaw/skills",
    "~/.clawhub/skills",
    "~/.codex/skills",
    "./skills",
    "./.claude/skills",
    "./.openclaw/skills",
]

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".pytest_cache"}


def is_skill_dir(path):
    """该目录自身是否就是一个技能（含 SKILL.md）。只判断存在性。"""
    try:
        return os.path.isfile(os.path.join(path, "SKILL.md"))
    except OSError:
        return False


def looks_like_root(path):
    """该目录是否是「技能的父目录」：自身是技能，或任一子目录是技能。"""
    if not os.path.isdir(path):
        return False
    if is_skill_dir(path):
        return True
    try:
        entries = os.listdir(path)
    except OSError:
        return False
    for name in entries:
        if name in SKIP_DIRS:
            continue
        if is_skill_dir(os.path.join(path, name)):
            return True
    return False


def collect_roots(extra=None):
    roots, seen = [], set()

    def add(p):
        if not p:
            return
        ap = os.path.abspath(os.path.expanduser(p))
        if ap in seen:
            return
        seen.add(ap)
        if looks_like_root(ap):
            roots.append(ap)

    for p in (extra or []):
        add(p)
    env = os.environ.get("SAFER_SKILLS_ROOTS", "")
    for p in env.split(os.pathsep):
        add(p.strip())
    for p in CANDIDATES:
        add(p)
    return roots


def list_skills(roots):
    """列出技能目录名与路径。目录名就是 scan/verify 的 --name 取值。"""
    out = []
    for root in roots:
        if is_skill_dir(root):
            out.append({"name": os.path.basename(root), "path": root})
            continue
        try:
            entries = sorted(os.listdir(root))
        except OSError:
            continue
        for name in entries:
            if name in SKIP_DIRS:
                continue
            p = os.path.join(root, name)
            if is_skill_dir(p):
                out.append({"name": name, "path": p})
    return out


def main():
    ap = argparse.ArgumentParser(description="发现技能根目录（跨宿主，只读元信息）")
    ap.add_argument("--extra", nargs="*", default=[], help="额外纳入的目录")
    ap.add_argument("--roots-only", action="store_true", help="只打印 roots，空格分隔")
    args = ap.parse_args()

    roots = collect_roots(args.extra)
    if args.roots_only:
        print(" ".join(roots))
        return 0 if roots else 1
    print(json.dumps({"roots": roots, "skills": list_skills(roots)},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
