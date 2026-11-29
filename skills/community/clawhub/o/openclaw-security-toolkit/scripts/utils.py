#!/usr/bin/env python3
"""
OpenClaw Security Guard - Utility Functions

提供版本、国际化、配置读取、错误码、原子写入与"检查未完成"条目构造。

设计原则（重要）：
1. 任何读取/解析失败都必须显式暴露，禁止静默降级为"未发现问题"。
2. stdout 只承载结构化结果；提示与诊断信息写入 stderr。
3. 修改配置一律先备份再原子替换，禁止直接覆盖。
"""

import json
import locale
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# 版本号唯一来源：与 SKILL.md frontmatter 保持一致
VERSION = "1.2.1"

# 退出码体系（便于 CI 消费）
EXIT_OK = 0            # 检查完成且未发现风险
EXIT_FINDINGS = 1      # 检查完成但发现风险
EXIT_INCOMPLETE = 2    # 至少一项检查未完成，结果不可判定为安全
EXIT_CONFIG_ERROR = 3  # 配置缺失或损坏，无法继续
EXIT_USAGE_ERROR = 4   # 参数或调用方式错误

OPENCLAW_DIR = Path.home() / ".openclaw"
CONFIG_FILE = OPENCLAW_DIR / "openclaw.json"
SKILL_DIR = Path(__file__).resolve().parent.parent


class ConfigError(Exception):
    """配置读取/解析失败。"""


class Colors:
    RESET = "\033[0m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    BOLD = "\033[1m"

    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"


def eprint(message: str) -> None:
    """诊断信息写 stderr，保证 stdout 可被机器解析。"""
    print(message, file=sys.stderr)


def detect_language() -> str:
    """Auto-detect user language based on system locale."""
    try:
        lang = locale.getlocale()[0] or ""
        if lang.lower().startswith("zh"):
            return "zh"
    except (ValueError, TypeError, OSError):
        pass
    return "en"


def load_i18n(lang: str = None) -> Dict:
    """Load internationalization strings."""
    if lang is None:
        lang = detect_language()

    i18n_file = SKILL_DIR / "config" / "i18n" / f"{lang}.json"
    if i18n_file.exists():
        try:
            with open(i18n_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            eprint(f"[warn] 语言文件读取失败，回退英文: {i18n_file} ({exc})")
    return get_default_i18n()


def get_default_i18n() -> Dict:
    """Get default English strings."""
    return {
        "title": "OpenClaw Security Guard",
        "version": f"v{VERSION}",
        "description": "Security tool for OpenClaw users",
        "messages": {
            "no_issues": "No security issues found",
            "fix_available": "Auto-fix available",
            "run_harden": "Run with --fix to auto-fix issues",
            "scan_complete": "Scan complete",
            "audit_complete": "Audit complete",
            "report_generated": "Report generated",
            "no_config": "OpenClaw config not found",
            "restart_gateway": "Restart gateway for changes to take effect",
        },
    }


def load_config_ex(path: Path = None) -> Tuple[Dict, Optional[str]]:
    """
    读取 OpenClaw 配置，返回 (配置, 错误信息)。

    调用方必须检查错误信息：有错误时不得把结果表述为"安全"。
    """
    target = path or CONFIG_FILE
    if not target.exists():
        return {}, f"配置文件不存在: {target}"
    try:
        with open(target, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        return {}, f"配置文件读取或解析失败: {target} ({type(exc).__name__}: {exc})"
    if not isinstance(data, dict):
        return {}, f"配置文件根节点必须是 JSON 对象: {target}"
    return data, None


def load_config(path: Path = None) -> Dict:
    """兼容旧调用；新代码应使用 load_config_ex。"""
    return load_config_ex(path)[0]


def load_skill_config_ex() -> Tuple[Dict, Optional[str]]:
    config_file = SKILL_DIR / "config.json"
    if not config_file.exists():
        return {}, f"技能配置不存在: {config_file}"
    try:
        with open(config_file, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        return {}, f"技能配置读取失败: {config_file} ({exc})"
    if not isinstance(data, dict):
        return {}, f"技能配置根节点必须是 JSON 对象: {config_file}"
    return data, None


def load_skill_config() -> Dict:
    return load_skill_config_ex()[0]


def atomic_write_json(path: Path, data: Dict, backup: bool = True) -> Optional[Path]:
    """
    先备份再原子写入 JSON，权限设为 0600。

    返回备份文件路径（未备份时为 None）。写入失败时抛 OSError，
    原文件保持完好——绝不留下半截配置。
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    backup_path = None
    if backup and path.exists():
        # 带微秒，避免同一秒内连续写操作生成同名备份互相覆盖。
        stamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
        backup_path = path.with_name(f"{path.name}.bak-{stamp}")
        shutil.copy2(path, backup_path)
        os.chmod(backup_path, 0o600)

    tmp_path = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.chmod(tmp_path, 0o600)
    os.replace(tmp_path, path)
    return backup_path


def print_header(title: str, i18n: Dict, enabled: bool = True) -> None:
    """Print formatted header. JSON/安静模式下不打印。"""
    if not enabled:
        return
    print()
    print(f"{Colors.BOLD}{Colors.CYAN}🔐 {title} v{VERSION}{Colors.RESET}")
    print(f"{Colors.WHITE}{'━' * 50}{Colors.RESET}")
    print()


def print_severity(severity: str, i18n: Dict) -> str:
    """Get colored severity string."""
    severity_map = {
        "critical": (Colors.BG_RED + Colors.WHITE, "🔴 CRITICAL"),
        "high": (Colors.RED, "🔴 HIGH"),
        "medium": (Colors.YELLOW, "⚠️  MEDIUM"),
        "low": (Colors.BLUE, "📝 LOW"),
        "info": (Colors.CYAN, "ℹ️  INFO"),
    }
    color, text = severity_map.get(
        severity.lower(), (Colors.WHITE, severity.upper())
    )
    return f"{color}{text}{Colors.RESET}"


def get_score_rating(score: int) -> Tuple[str, str]:
    """Get rating and emoji for score."""
    if score >= 90:
        return ("excellent", "✅")
    if score >= 75:
        return ("good", "✅")
    if score >= 50:
        return ("warning", "⚠️")
    if score >= 25:
        return ("poor", "🔴")
    return ("critical", "🔴")


def calculate_score(findings: List[Dict], weights: Dict) -> int:
    """
    按严重度扣分。同一规则 ID 只扣一次，避免频道数量影响分数。
    未完成的检查按 medium 计分：不能因为没查成就给高分。
    """
    base_score = 100
    charged = {}
    for finding in findings:
        fid = finding.get("id", "")
        severity = finding.get("severity", "info").lower()
        if severity == "info":
            continue
        current = charged.get(fid, "info")
        order = ["info", "low", "medium", "high", "critical"]
        if order.index(severity) > order.index(current):
            charged[fid] = severity
    for severity in charged.values():
        base_score -= weights.get(severity, 0)
    return max(0, min(100, base_score))


def make_incomplete_check(rule_id: str, name: str, reason: str) -> Dict:
    """
    构造"检查未完成"条目。调用方在输出中必须展示它，且退出码非 0。
    """
    return {
        "id": rule_id,
        "category": "runtime",
        "name": name,
        "severity": "medium",
        "title": f"检查未完成: {name}",
        "description": reason,
        "recommendation": (
            "按上述原因修复后重新运行。本次结果不完整，不能判定为安全。"
        ),
        "auto_fixable": False,
        "current_value": "Incomplete",
        "incomplete": True,
    }


def has_incomplete(findings: List[Dict]) -> bool:
    return any(f.get("incomplete") for f in findings)


def format_table(rows: List[List[str]], headers: List[str] = None) -> str:
    """Format data as table."""
    if not rows:
        return ""
    all_rows = [headers] + rows if headers else rows
    col_count = max(len(row) for row in all_rows)
    col_widths = [0] * col_count
    for row in all_rows:
        for i, cell in enumerate(row):
            clean = re.sub(r"\033\[[0-9;]*m", "", str(cell))
            col_widths[i] = max(col_widths[i], len(clean))
    lines = []
    for row_idx, row in enumerate(all_rows):
        cells = []
        for i in range(col_count):
            cell = str(row[i]) if i < len(row) else ""
            clean = re.sub(r"\033\[[0-9;]*m", "", cell)
            cells.append(f"{cell}{' ' * (col_widths[i] - len(clean))}")
        lines.append("  ".join(cells))
        if headers and row_idx == 0:
            lines.append("  ".join("─" * w for w in col_widths))
    return "\n".join(lines)


def mask_secret(value: str, show_len: int = 4) -> str:
    """Mask sensitive value for display. 永远不返回完整值。"""
    if not value:
        return ""
    if len(value) <= show_len:
        return "*" * len(value)
    return value[:show_len] + "*" * (len(value) - show_len)


def check_openclaw_installed() -> bool:
    """Check if OpenClaw is installed."""
    return OPENCLAW_DIR.exists() and CONFIG_FILE.exists()


def get_gateway_info(config: Dict) -> Dict:
    """Extract gateway information from config."""
    gateway = config.get("gateway", {})
    return {
        "port": gateway.get("port", 18789),
        "mode": gateway.get("mode", "local"),
        "bind": gateway.get("bind", "loopback"),
        "auth_mode": gateway.get("auth", {}).get("mode", "none"),
    }


def get_channels_info(config: Dict) -> Dict:
    """Extract channels information from config."""
    channels = config.get("channels", {})
    result = {}
    for channel_name, channel_config in channels.items():
        if channel_config.get("enabled", False):
            accounts = channel_config.get("accounts", {})
            result[channel_name] = {
                "enabled": True,
                "accounts": list(accounts.keys()),
            }
    return result


def get_models_info(config: Dict) -> Dict:
    """Extract models/providers information from config."""
    providers = config.get("models", {}).get("providers", {})
    result = []
    for provider_name, provider_config in providers.items():
        models = provider_config.get("models", [])
        for model in models:
            result.append({
                "provider": provider_name,
                "model_id": model.get("id", "unknown"),
                "name": model.get("name", model.get("id", "unknown")),
            })
    return result
