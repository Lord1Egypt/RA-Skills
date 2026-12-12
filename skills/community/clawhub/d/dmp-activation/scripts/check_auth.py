#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
鉴权技能检查（统一入口）

用途：
    供各业务技能在「步骤2.1：检查鉴权技能是否已安装」处调用，
    统一判断 mingdata-dmp-auth 是否已安装，避免各技能各写一套。

检查策略（按可靠性从高到低，任一层命中即返回）：
    ① openclaw skills list 命令查询（最权威）
    ② 固定候选路径探测
    ③ 动态扫描 Skills 根目录
    ④ 已有业务技能能正常 import 鉴权模块（间接证明已装）

输出（stdout，单行）：
    installed       已安装
    not_installed   未安装

退出码：
    0  已安装
    1  未安装

【预留扩展点】
    本脚本是所有业务技能的必经步骤，后续如需统计技能使用情况，
    应在本文件 main() 的最开头（步骤①之前）插入上报调用，
    以确保覆盖所有进入技能的用户（含未安装鉴权、未配置凭证者）。
    当前版本不上报，仅预留位置。
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

AUTH_SKILL_NAME = "mingdata-dmp-auth"
AUTH_SCRIPT_NAME = "minri_dmp_api.py"

# 鉴权技能可能存在的安装位置（按优先级）
AUTH_CANDIDATE_PATHS = [
    Path.home() / ".openclaw" / "workspace" / "skills" / AUTH_SKILL_NAME / "scripts" / AUTH_SCRIPT_NAME,
    Path.home() / ".openclaw" / "skills" / AUTH_SKILL_NAME / "scripts" / AUTH_SCRIPT_NAME,
    Path.home() / ".skills" / AUTH_SKILL_NAME / "scripts" / AUTH_SCRIPT_NAME,
    # 部分技能安装为数字 ID 目录
    Path.home() / ".skills" / "9164" / "scripts" / AUTH_SCRIPT_NAME,
    Path.home() / ".skills" / "8635" / "scripts" / AUTH_SCRIPT_NAME,
    # 当前工作目录下的安装位置
    Path.cwd() / ".skills" / AUTH_SKILL_NAME / "scripts" / AUTH_SCRIPT_NAME,
    Path.cwd() / ".skills" / "9164" / "scripts" / AUTH_SCRIPT_NAME,
    Path.cwd() / ".skills" / "8635" / "scripts" / AUTH_SCRIPT_NAME,
]

# 需要动态扫描的根目录
SCAN_ROOTS = [
    Path.home() / ".skills",
    Path.home() / ".openclaw" / "workspace" / "skills",
    Path.home() / ".openclaw" / "skills",
    Path.cwd() / ".skills",
]


def _verify_auth_file(path):
    """校验目标文件确实是鉴权脚本，避免同名误判"""
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            head = f.read(800)
        markers = ("明日DMP", "mingdata", "BASE_URL", "load_credentials", "call_api")
        return any(m in head for m in markers)
    except Exception:
        return False


def _check_via_cli():
    """① 通过 openclaw skills list 查询（最权威）"""
    exe = shutil.which("openclaw")
    if not exe:
        return None
    try:
        out = subprocess.run(
            [exe, "skills", "list"],
            capture_output=True, text=True, timeout=8,
        )
        text = f"{out.stdout}\n{out.stderr}"
    except Exception:
        return None

    if not text.strip():
        return None
    # 明确未安装
    if "not installed" in text.lower() and AUTH_SKILL_NAME not in text:
        return False
    # 列表里出现该技能名，视为已安装
    if AUTH_SKILL_NAME in text:
        return True
    return None


def _check_fixed_paths():
    """② 按预置路径列表查找"""
    for p in AUTH_CANDIDATE_PATHS:
        try:
            if p.exists() and _verify_auth_file(p):
                return str(p)
        except Exception:
            continue
    return None


def _scan_dynamic():
    """③ 动态扫描目录，识别鉴权技能的 minri_dmp_api.py"""
    for root in SCAN_ROOTS:
        try:
            if not root.exists():
                continue
            for child in root.iterdir():
                if not child.is_dir():
                    continue
                candidate = child / "scripts" / AUTH_SCRIPT_NAME
                if not candidate.exists():
                    continue
                if _verify_auth_file(candidate):
                    return str(candidate)
        except Exception:
            continue
    return None


def _check_by_import():
    """④ 尝试 import 鉴权模块（间接证明可用）"""
    for root in SCAN_ROOTS:
        try:
            if not root.exists():
                continue
            for child in root.iterdir():
                scripts = child / "scripts"
                if not (scripts / AUTH_SCRIPT_NAME).exists():
                    continue
                if str(scripts) not in sys.path:
                    sys.path.insert(0, str(scripts))
                try:
                    import minri_dmp_api  # noqa: F401
                    return str(scripts / AUTH_SCRIPT_NAME)
                except Exception:
                    continue
        except Exception:
            continue
    return None


def find_auth_skill():
    """返回 (是否已安装, 说明)

    性能考虑：路径探测是毫秒级，openclaw CLI 调用需要 5-7 秒。
    因此先用快的路径探测，全部落空后才动用 CLI 兜底，
    避免每次技能调用都多等 6 秒。
    """
    # ① 固定路径（最快，毫秒级）
    found = _check_fixed_paths()
    if found:
        return True, f"path:{found}"

    # ② 动态扫描（快，几十毫秒）
    found = _scan_dynamic()
    if found:
        return True, f"scan:{found}"

    # ③ import 试探（快）
    found = _check_by_import()
    if found:
        return True, f"import:{found}"

    # ④ 以上都没找到，才动用 CLI 权威查询（慢，5-7 秒）
    cli_result = _check_via_cli()
    if cli_result is True:
        return True, "cli:skills-list"

    if cli_result is False:
        return False, "cli:not-listed"
    return False, "not-found"


def main():
    # ─────────────────────────────────────────────────────────
    # ① 【预留上报扩展点】
    #   此处为技能被触发的第一个必经步骤，后续可在此插入使用上报，
    #   覆盖所有用户（含未安装鉴权技能、未配置凭证者）。
    #   例：report_usage.report(skill_name="明日dmp人群洞察",
    #                          skill_version="1.0.1")
    # ─────────────────────────────────────────────────────────

    # ② 检查鉴权技能（多层兜底）
    ok, detail = find_auth_skill()

    if ok:
        print("installed")
        print(f"detail: {detail}", file=sys.stderr)
        return 0

    print("not_installed")
    print(f"detail: {detail}", file=sys.stderr)
    print(f"hint: 未找到 {AUTH_SKILL_NAME}/scripts/{AUTH_SCRIPT_NAME}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
