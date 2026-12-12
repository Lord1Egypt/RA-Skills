#!/usr/bin/env python3
"""
OpenClaw Security Guard - Access Control
Manage devices, users, and permissions.

读取失败必须显式暴露：任何错误都会写入 errors 并让调用方返回非 0，
绝不静默输出「无设备 / 无权限」这种看似安全的结论。
"""

import json
from pathlib import Path
from typing import Dict, List
from datetime import datetime

from utils import OPENCLAW_DIR, Colors, eprint, tr


def _read_json(path: Path, label: str, errors: List[str]):
    """读取 JSON 文件；失败时记录到 errors 并返回 None。"""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError, TypeError) as exc:
        message = f"{label}读取失败: {path} ({type(exc).__name__}: {exc})"
        eprint(f"[error] {message}")
        errors.append(message)
        return None


def get_paired_devices(errors: List[str] = None) -> List[Dict]:
    """Get list of paired devices."""
    errors = errors if errors is not None else []
    paired_file = OPENCLAW_DIR / "devices" / "paired.json"

    if not paired_file.exists():
        return []

    data = _read_json(paired_file, "设备配对", errors)
    if data is None:
        return []
    if not isinstance(data, dict):
        errors.append(f"设备配对的根节点必须是 JSON 对象: {paired_file}")
        return []

    devices = []
    for device_id, device_info in data.items():
        if not isinstance(device_info, dict):
            continue
        tokens = device_info.get("tokens", {}) or {}
        operator = tokens.get("operator", {}) if isinstance(tokens, dict) else {}
        last_used = operator.get("lastUsedAtMs") if isinstance(operator, dict) else None
        devices.append({
            "device_id": device_id[:20] + "...",
            "full_id": device_id,
            "client_id": device_info.get("clientId", "unknown"),
            "platform": device_info.get("platform", "unknown"),
            "role": device_info.get("role", "unknown"),
            "created_at": datetime.fromtimestamp(
                device_info.get("createdAtMs", 0) / 1000
            ).isoformat() if device_info.get("createdAtMs") else "unknown",
            "last_used": datetime.fromtimestamp(last_used / 1000).isoformat()
            if last_used else "unknown",
        })
    return devices


def get_pending_devices(errors: List[str] = None) -> List[Dict]:
    """Get list of pending device pairings."""
    errors = errors if errors is not None else []
    pending_file = OPENCLAW_DIR / "devices" / "pending.json"

    if not pending_file.exists():
        return []

    data = _read_json(pending_file, "待配对设备", errors)
    if data is None:
        return []
    if isinstance(data, list):
        return data
    errors.append(f"待配对设备的根节点必须是数组: {pending_file}")
    return []


def get_channel_users(errors: List[str] = None) -> Dict[str, List[str]]:
    """Get users allowed for each channel."""
    errors = errors if errors is not None else []
    credentials_dir = OPENCLAW_DIR / "credentials"
    result = {}

    if not credentials_dir.exists():
        return result

    for cred_file in sorted(credentials_dir.glob("*allowFrom.json")):
        data = _read_json(cred_file, "频道权限", errors)
        if data is None:
            continue
        if not isinstance(data, dict):
            errors.append(f"频道权限的根节点必须是 JSON 对象: {cred_file}")
            continue
        channel = cred_file.name.replace("-default-allowFrom.json", "").replace(
            "-allowFrom.json", "")
        result[channel] = data.get("allowFrom", [])
    return result


def list_access_info(verbose: bool = False, section: str = "list") -> Dict:
    """获取访问控制信息。section=devices 只读取设备，section=users 只读取频道。

    结果带 errors / incomplete 字段；调用方必须据此决定退出码。
    """
    errors: List[str] = []
    result: Dict = {"section": section, "errors": errors, "incomplete": False}

    if section in ("list", "devices"):
        paired = get_paired_devices(errors)
        pending = get_pending_devices(errors)
        result["devices"] = {"paired": paired, "pending": pending}
        result.setdefault("summary", {}).update({
            "total_devices": len(paired),
            "total_pending": len(pending),
        })

    if section in ("list", "users"):
        channels = get_channel_users(errors)
        result["channels"] = channels
        result.setdefault("summary", {}).update({
            "total_channels": len(channels),
        })

    result["incomplete"] = bool(errors)
    return result


def print_access_info(results: Dict, i18n: Dict, verbose: bool = False):
    """Print access control information."""
    print()

    if results.get("errors"):
        title = tr(i18n, "ui.incomplete_warning", "本次读取不完整（{n} 项未完成）")
        print(f"{Colors.RED}{Colors.BOLD}⚠️ {title.format(n=len(results['errors']))}{Colors.RESET}")
        for error in results["errors"]:
            print(f"  {Colors.YELLOW}•{Colors.RESET} {error}")
        print(f"  {Colors.RED}{tr(i18n, 'ui.cannot_conclude', '不能据此判定为安全。')}{Colors.RESET}\n")

    section = results.get("section", "list")
    devices = results.get("devices", {})

    if section in ("list", "devices"):
        paired = devices.get("paired", [])
        print(f"{Colors.BOLD}📱 {tr(i18n, 'ui.access_devices', '已配对设备')} ({len(paired)}){Colors.RESET}\n")
        if paired:
            for d in paired:
                print(f"  {Colors.CYAN}•{Colors.RESET} {d['client_id']} ({d['platform']})")
                if verbose:
                    print(f"    ID: {d['device_id']}")
                    print(f"    Role: {d['role']}")
                    print(f"    Created: {d['created_at']}")
                    print(f"    Last used: {d['last_used']}")
                print()
        else:
            print(f"  {Colors.YELLOW}{tr(i18n, 'ui.no_paired_devices', '无已配对设备')}{Colors.RESET}\n")

        pending = devices.get("pending", [])
        if pending:
            print(f"{Colors.BOLD}⏳ {tr(i18n, 'ui.access_pending', '待配对设备')} ({len(pending)}){Colors.RESET}\n")
            for p in pending:
                print(f"  {Colors.YELLOW}•{Colors.RESET} {p}")

    if section in ("list", "users"):
        channels = results.get("channels", {})
        print(f"\n{Colors.BOLD}👥 {tr(i18n, 'ui.access_channels', '频道权限')}{Colors.RESET}\n")
        if channels:
            for channel, users in channels.items():
                print(f"  {Colors.CYAN}•{Colors.RESET} {channel}: {len(users)} user(s)")
                if verbose:
                    for u in users:
                        print(f"      - {u}")
                print()
        else:
            print(f"  {Colors.YELLOW}{tr(i18n, 'ui.no_channel_permissions', '未配置频道权限')}{Colors.RESET}\n")


if __name__ == "__main__":
    results = list_access_info(verbose=True)
    print(json.dumps(results, indent=2, ensure_ascii=False))
