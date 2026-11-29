#!/usr/bin/env python3
"""
OpenClaw Security Guard - Recovery & Doctor

提供两能力：
1. 配置回滚：把 token rotate / harden --fix 产生的备份恢复回去（一等命令，非手写 cp）。
2. 环境自检：在执行任何写操作前检查运行环境，输出结构化结果。

安全约束：
- 只接受本工具生成的 openclaw.json.bak-<时间戳> 备份，拒绝任意路径。
- 回滚前先备份当前配置，避免因误回滚丢失现状。
- 全程原子写入、权限 0600，失败不破坏原文件。
"""

import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

from utils import (
    VERSION, CONFIG_FILE, OPENCLAW_DIR, SKILL_DIR,
    atomic_write_json, load_config_ex, load_skill_config_ex, eprint,
)

BACKUP_RE = re.compile(r"^openclaw\.json\.bak-(\d{20})$")


def list_backups() -> Dict:
    """列出本工具生成的配置备份（ newest first）。"""
    backups: List[Dict] = []
    if OPENCLAW_DIR.exists():
        for path in sorted(OPENCLAW_DIR.glob("openclaw.json.bak-*"), reverse=True):
            match = BACKUP_RE.match(path.name)
            if not match:
                continue
            try:
                stat = path.stat()
                backups.append({
                    "name": path.name,
                    "path": str(path),
                    "created": match.group(1),
                    "size": stat.st_size,
                    "mode": oct(stat.st_mode & 0o777),
                    "valid_json": _is_valid_config(path),
                })
            except OSError as exc:
                backups.append({"name": path.name, "path": str(path),
                                "valid_json": False, "error": str(exc)})
    return {"count": len(backups), "backups": backups}


def _is_valid_config(path: Path) -> bool:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return isinstance(json.load(handle), dict)
    except (OSError, ValueError, UnicodeDecodeError):
        return False


def _resolve_backup(name: Optional[str], latest: bool) -> tuple:
    """解析用户指定的备份，返回 (path, error)。不接受任意路径。"""
    if not name and not latest:
        return None, "请指定 --from <备份文件名> 或使用 --latest"
    if name and latest:
        return None, "--from 与 --latest 不能同时使用"

    if latest:
        candidates = sorted(
            (p for p in OPENCLAW_DIR.glob("openclaw.json.bak-*")
             if BACKUP_RE.match(p.name)), reverse=True)
        if not candidates:
            return None, "没有可用的配置备份"
        path = candidates[0]
    else:
        # 只接受文件名，不接受路径；防止读取任意文件
        if "/" in name or "\\" in name or ".." in name:
            return None, "只能指定备份文件名，不能包含路径"
        if not BACKUP_RE.match(name):
            return None, "备份名格式不合法，应为 openclaw.json.bak-<14位时间戳>"
        path = OPENCLAW_DIR / name

    if not path.exists():
        return None, f"备份不存在: {path}"
    if not _is_valid_config(path):
        return None, f"备份不是合法 JSON 配置，拒绝恢复: {path}"
    return path, None


def restore_config(name: Optional[str] = None, latest: bool = False) -> Dict:
    """恢复配置：先备份现状，再原子写回指定备份内容。"""
    # 先校验用户输入，再检查文件状态——避免非法参数被环境噪音掩盖。
    backup_path, error = _resolve_backup(name, latest)
    if error:
        return {"success": False, "error": error}

    if not CONFIG_FILE.exists():
        return {"success": False, "error": f"当前配置文件不存在: {CONFIG_FILE}"}

    try:
        with open(backup_path, "r", encoding="utf-8") as handle:
            restored = json.load(handle)
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        return {"success": False, "error": f"备份读取失败: {type(exc).__name__}: {exc}"}

    try:
        safety_backup = atomic_write_json(CONFIG_FILE, restored, backup=True)
    except (OSError, ValueError) as exc:
        return {"success": False, "error": f"恢复写入失败，原配置未改动: {exc}"}

    return {
        "success": True,
        "restored_from": str(backup_path),
        "safety_backup": str(safety_backup) if safety_backup else None,
        "message": "配置已恢复。请执行 openclaw gateway restart 使更改生效。",
    }


def doctor() -> Dict:
    """环境自检：写操作前确认运行环境与文件状态。"""
    checks: List[Dict] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "ok": ok, "detail": detail})

    add("python", sys.version_info >= (3, 6),
        f"Python {sys.version.split()[0]}（要求 >= 3.6）")

    add("skill_config", load_skill_config_ex()[1] is None,
        load_skill_config_ex()[1] or "config.json 可读取")

    rules_file = SKILL_DIR / "config" / "rules.json"
    if rules_file.exists():
        try:
            rules = json.loads(rules_file.read_text(encoding="utf-8"))
            count = len(rules) if isinstance(rules, (list, dict)) else 0
            add("rules", count > 0, f"内置规则 {count} 条")
        except (OSError, ValueError) as exc:
            add("rules", False, f"规则文件解析失败: {exc}")
    else:
        add("rules", False, "规则文件不存在")

    config, config_error = load_config_ex()
    add("openclaw_config", config_error is None,
        config_error or "~/.openclaw/openclaw.json 可读取且为 JSON 对象")

    if CONFIG_FILE.exists():
        try:
            mode = oct(CONFIG_FILE.stat().st_mode & 0o777)
            add("config_permission", mode in ("0o600", "0o400"),
                f"配置文件权限 {mode}（建议 0600）")
        except OSError as exc:
            add("config_permission", False, f"无法读取权限: {exc}")
    else:
        add("config_permission", False, "配置文件不存在")

    add("home_writable", os.access(str(OPENCLAW_DIR.parent), os.W_OK),
        f"HOME 目录可写: {OPENCLAW_DIR.parent}")

    snapshots = list_backups()
    add("backup_channel", snapshots["count"] > 0,
        f"已有 {snapshots['count']} 份配置备份；写操作会自动新建备份")

    failed = [c["name"] for c in checks if not c["ok"]]
    return {
        "version": VERSION,
        "ok": not failed,
        "checks": checks,
        "failed": failed,
        "summary": f"{len(checks) - len(failed)}/{len(checks)} 项检查通过",
    }


def print_doctor(result: Dict) -> None:
    print("🔐 OpenClaw Security Doctor\n")
    for check in result["checks"]:
        mark = "✅" if check["ok"] else "⚠️ "
        print(f"  {mark} {check['name']:18} {check['detail']}")
    print(f"\n  {result['summary']}")
    if not result["ok"]:
        print("  环境存在待修复项；写操作仍可使用，但结果可能不完整。")
