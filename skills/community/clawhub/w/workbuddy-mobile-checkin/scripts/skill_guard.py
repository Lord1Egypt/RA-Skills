#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WorkBuddy 签到技能 —— 版本体检 / 多副本扫描 / 旧版清理（v1.3.0 新增）

存在的理由：用户经常「PC 端装过旧版签到技能，手机端又装新版」，调用时被读到
旧副本（旧版只支持 PC 令牌 → 401 → 表现为"只能在 PC 签到，手机签到不了"）。
本脚本只读扫描所有可能存放签到技能的目录，列出每个副本的版本/能力，
并给出可执行的清理命令，帮助用户确认"当前生效的是哪一个"。

用法:
    python3 skill_guard.py              # 体检 + 扫描（只读，不删任何东西）
    python3 skill_guard.py --json       # JSON 输出，便于程序判断
    python3 skill_guard.py --whatsnew   # 只确认当前技能版本与能力

退出码: 0 = 当前技能版本受支持且无旧版残留；1 = 存在旧版/重复副本需处理
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_DIR = HERE.parent
CURRENT_VERSION = "1.3.0"
MIN_SUPPORTED = (1, 3, 0)

# 签到技能可能出现的目录名（历史版本用过不同目录名/带版本后缀）
NAME_HINTS = ("workbuddy-mobile-checkin", "workbuddy-checkin", "wb-checkin",
              "workbuddy-signin", "workbuddy-daily-checkin", "checkin",
              "workbuddy手机签到", "workbuddy签到")

SEARCH_ROOTS = [
    "~/.codebuddy/skills",
    "~/.codebuddy/plugins",
    "/root/.codebuddy/skills",
    "/root/.codebuddy/plugins",
    "~/.workbuddy/skills",
    "~/.claude/skills",
]

# 各版本能力指纹：用于识别"旧技能"（旧版只支持 PC 令牌 → 手机端签到不了）
CAP_FEATURES = {
    "sms_login": ("scripts/sms-login.py",),
    "refresh_rotate": ("scripts/wbcommon.py",),
    "doctor": ("scripts/doctor.py",),
    "pc_token_only": ("scripts/setup.py",),
}


def parse_front_matter(skill_md):
    """极简 YAML front matter 解析：只取 name / version 两个字段。"""
    info = {}
    try:
        text = skill_md.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return info
    if not text.startswith("---"):
        return info
    end = text.find("\n---", 3)
    head = text[3:end] if end > 0 else text[3:2000]
    for line in head.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            k = k.strip().lower()
            if k in ("name", "version", "description"):
                info[k] = v.strip().strip('"').strip("'")
    return info


def version_tuple(v):
    try:
        return tuple(int(x) for x in str(v).split(".")[:3])
    except Exception:
        return (0, 0, 0)


def capabilities(path):
    caps = []
    for feat, files in CAP_FEATURES.items():
        if any((path / f).exists() for f in files):
            caps.append(feat)
    return caps


def scan():
    """扫描所有可疑副本；返回 list[dict]。"""
    found = []
    seen_dirs = set()
    for root_str in SEARCH_ROOTS:
        root = Path(root_str).expanduser()
        if not root.is_dir():
            continue
        try:
            entries = sorted(root.iterdir())
        except Exception:
            continue
        for d in entries:
            if not d.is_dir():
                continue
            real = str(d.resolve()) if d.is_symlink() else str(d)
            if real in seen_dirs:
                continue
            name_low = d.name.lower()
            if not any(h in name_low for h in NAME_HINTS):
                continue
            seen_dirs.add(real)
            md = d / "SKILL.md"
            info = parse_front_matter(md) if md.exists() else {}
            meta = {}
            mp = d / "_meta.json"
            if mp.exists():
                try:
                    meta = json.loads(mp.read_text(encoding="utf-8"))
                except Exception:
                    meta = {}
            ver = info.get("version") or meta.get("version") or "未知"
            found.append({
                "path": str(d),
                "name": info.get("name") or d.name,
                "version": ver,
                "has_skill_md": md.exists(),
                "capabilities": capabilities(d),
                "is_current": Path(str(d)).resolve() == SKILL_DIR.resolve(),
            })
    return found


def classify(rec):
    """判定副本类型：current / legacy-pc-only / partial / unknown。"""
    caps = rec["capabilities"]
    if "sms_login" in caps and "refresh_rotate" in caps:
        return "modern"
    if "sms_login" in caps:
        return "v1.2"
    if caps:
        return "legacy-pc-only"
    return "unknown"


def main():
    as_json = "--json" in sys.argv
    records = scan()

    current_ver = CURRENT_VERSION
    md = SKILL_DIR / "SKILL.md"
    if md.exists():
        current_ver = parse_front_matter(md).get("version") or CURRENT_VERSION

    problems = []
    rows = []
    for rec in records:
        kind = classify(rec)
        if rec["is_current"]:
            label = "当前生效"
        elif kind == "legacy-pc-only":
            label = "旧版·仅PC令牌"
            problems.append(rec["path"])
        elif version_tuple(rec["version"]) < MIN_SUPPORTED:
            label = "旧版"
            problems.append(rec["path"])
        else:
            label = "重复副本"
            problems.append(rec["path"])
        rows.append((label, rec["name"], rec["version"], kind, rec["path"]))

    if not as_json:
        print("=" * 78)
        print("WorkBuddy 签到技能 · 版本体检")
        print("=" * 78)
        print("当前技能目录: %s" % SKILL_DIR)
        print("当前版本:     %s（要求 ≥ %s）" % (current_ver, ".".join(map(str, MIN_SUPPORTED))))
        cur_caps = capabilities(SKILL_DIR)
        print("当前能力:     %s" % (", ".join(cur_caps) if cur_caps else "无（脚本缺失！）"))
        ok_ver = version_tuple(current_ver) >= MIN_SUPPORTED
        ok_sms = "sms_login" in cur_caps
        ok_rotate = "refresh_rotate" in cur_caps
        print()
        print("关键能力自检:")
        print("  %s 短信登录（手机端零 PC 依赖）" % ("✅" if ok_sms else "❌"))
        print("  %s 双令牌主动轮换（长期不断签）" % ("✅" if ok_rotate else "❌"))
        print("  %s 版本号 ≥ 1.3.0" % ("✅" if ok_ver else "❌"))
        print()
        if rows:
            print("扫描到 %d 个签到技能副本:" % len(rows))
            print("%-14s %-32s %-8s %s" % ("状态", "目录名", "版本", "路径"))
            print("-" * 78)
            for label, name, ver, kind, path in rows:
                print("%-14s %-32s %-8s %s" % (label, name[:30], ver, path))
        else:
            print("未扫描到任何签到技能副本（可能安装在其他目录）。")

        print()
        if problems:
            print("⚠️ 发现 %d 个需要清理的副本（旧版只支持 PC 令牌，会导致手机端签到 401）：" % len(problems))
            for p in problems:
                print("   - %s" % p)
            print()
            print("清理命令（先确认路径，再执行）：")
            for p in problems:
                print('   rm -rf "%s"' % p)
            print()
            print("清理后必须：① 新开一个对话（技能在会话启动时加载，旧会话仍读旧快照）")
            print("            ② 跑 doctor.py 确认凭证与能力齐全")
        else:
            print("✅ 无旧版/重复副本残留。")

        if not (ok_ver and ok_sms and ok_rotate):
            print()
            print("❌ 当前技能版本不满足要求，请重新安装 v1.3.0 包（见使用说明「安装」章节）。")

    healthy = (not problems) and ok_ver and ok_sms and ok_rotate
    if as_json:
        print(json.dumps({
            "current_dir": str(SKILL_DIR),
            "current_version": current_ver,
            "capabilities": capabilities(SKILL_DIR),
            "healthy": healthy,
            "copies": [{"path": r["path"], "name": r["name"], "version": r["version"],
                        "kind": classify(r), "is_current": r["is_current"]} for r in records],
            "problems": problems,
        }, ensure_ascii=False, indent=2))
    return 0 if healthy else 1


if __name__ == "__main__":
    sys.exit(main())
