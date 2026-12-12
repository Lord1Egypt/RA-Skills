#!/usr/bin/env python3
"""
OpenClaw Security Guard - Security Audit
Performs comprehensive security configuration checks.
"""

import json
import socket
import os
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

from utils import (
    OPENCLAW_DIR, CONFIG_FILE, load_config_ex, load_skill_config_ex,
    make_incomplete_check, has_incomplete, VERSION, tr,
    Colors, print_severity, calculate_score, get_score_rating,
    get_gateway_info, get_channels_info, get_models_info, eprint,
)


def check_gateway_bind(config: Dict) -> Dict:
    """Check gateway bind address security."""
    gateway = config.get("gateway", {})
    bind = gateway.get("bind", "loopback")

    if bind == "0.0.0.0":
        return {
            "id": "CFG001",
            "category": "config",
            "name": "Gateway Bind Address",
            "severity": "critical",
            "title": "Gateway exposed to all network interfaces",
            "description": f"Gateway is bound to 0.0.0.0, exposing it to all network interfaces",
            "recommendation": "Change bind to 'loopback' for local access only, or use Tailscale for secure remote access",
            "auto_fixable": False,
            "current_value": bind
        }
    elif bind == "loopback":
        return {
            "id": "CFG001",
            "category": "config",
            "name": "Gateway Bind Address",
            "severity": "info",
            "title": "Gateway bind is secure",
            "description": f"Gateway is bound to loopback (127.0.0.1), only accessible locally",
            "recommendation": "Consider using Tailscale for secure remote access",
            "auto_fixable": False,
            "current_value": bind
        }
    else:
        return {
            "id": "CFG001",
            "category": "config",
            "name": "Gateway Bind Address",
            "severity": "medium",
            "title": "Gateway bind to specific interface",
            "description": f"Gateway is bound to {bind}",
            "recommendation": "Verify this is intended and secure",
            "auto_fixable": False,
            "current_value": bind
        }


def check_auth_mode(config: Dict) -> Dict:
    """Check authentication mode."""
    gateway = config.get("gateway", {})
    auth = gateway.get("auth", {})
    mode = auth.get("mode", "none")

    if mode == "none":
        return {
            "id": "CFG002",
            "category": "config",
            "name": "Authentication Mode",
            "severity": "high",
            "title": "No authentication configured",
            "description": "Gateway has no authentication, anyone can access",
            "recommendation": "Enable token-based authentication",
            "auto_fixable": True,
            "current_value": mode
        }
    elif mode == "token":
        return {
            "id": "CFG002",
            "category": "config",
            "name": "Authentication Mode",
            "severity": "info",
            "title": "Token authentication enabled",
            "description": "Gateway uses token-based authentication",
            "recommendation": "Ensure token is kept secret and rotated periodically",
            "auto_fixable": False,
            "current_value": mode
        }
    else:
        return {
            "id": "CFG002",
            "category": "config",
            "name": "Authentication Mode",
            "severity": "low",
            "title": f"Authentication mode: {mode}",
            "description": f"Gateway uses {mode} authentication",
            "recommendation": "Verify authentication is properly configured",
            "auto_fixable": False,
            "current_value": mode
        }


def check_token_strength(config: Dict) -> Dict:
    """Check token strength."""
    gateway = config.get("gateway", {})
    token = gateway.get("auth", {}).get("token", "")

    if not token:
        return {
            "id": "CFG003",
            "category": "config",
            "name": "Token Strength",
            "severity": "high",
            "title": "No token configured",
            "description": "Gateway has no authentication token",
            "recommendation": "Generate a strong token (32+ characters)",
            "auto_fixable": True,
            "current_value": "None"
        }

    token_len = len(token)
    if token_len < 16:
        return {
            "id": "CFG003",
            "category": "config",
            "name": "Token Strength",
            "severity": "high",
            "title": "Weak token",
            "description": f"Token is only {token_len} characters (recommended: 32+)",
            "recommendation": "Generate a stronger token",
            "auto_fixable": True,
            "current_value": f"{token_len} characters"
        }
    elif token_len < 32:
        return {
            "id": "CFG003",
            "category": "config",
            "name": "Token Strength",
            "severity": "medium",
            "title": "Moderate token strength",
            "description": f"Token is {token_len} characters",
            "recommendation": "Consider using a longer token (32+ characters)",
            "auto_fixable": True,
            "current_value": f"{token_len} characters"
        }
    else:
        return {
            "id": "CFG003",
            "category": "config",
            "name": "Token Strength",
            "severity": "info",
            "title": "Strong token",
            "description": f"Token is {token_len} characters",
            "recommendation": "Remember to rotate periodically",
            "auto_fixable": False,
            "current_value": f"{token_len} characters"
        }


def check_tailscale(config: Dict) -> Dict:
    """Check Tailscale configuration."""
    gateway = config.get("gateway", {})
    tailscale = gateway.get("tailscale", {})
    mode = tailscale.get("mode", "off")

    if mode == "on":
        return {
            "id": "CFG004",
            "category": "config",
            "name": "Tailscale VPN",
            "severity": "info",
            "title": "Tailscale VPN enabled",
            "description": "Secure remote access via Tailscale is configured",
            "recommendation": "Ensure Tailscale is properly configured",
            "auto_fixable": False,
            "current_value": mode
        }
    else:
        return {
            "id": "CFG004",
            "category": "config",
            "name": "Tailscale VPN",
            "severity": "low",
            "title": "Tailscale VPN not configured",
            "description": "Consider using Tailscale for secure remote access",
            "recommendation": "Enable Tailscale if you need remote access",
            "auto_fixable": False,
            "current_value": mode
        }


def check_plugins(config: Dict) -> Dict:
    """Check plugin configuration."""
    plugins = config.get("plugins", {})
    allow = plugins.get("allow", [])
    entries = plugins.get("entries", {})

    # Check for unrestricted plugins
    if not allow:
        return {
            "id": "CFG005",
            "category": "config",
            "name": "Plugin Allowlist",
            "severity": "medium",
            "title": "No plugin allowlist configured",
            "description": "All plugins can be loaded without restriction",
            "recommendation": "Configure plugin allowlist to limit which plugins can be loaded",
            "auto_fixable": False,
            "current_value": "Unrestricted"
        }
    else:
        return {
            "id": "CFG005",
            "category": "config",
            "name": "Plugin Allowlist",
            "severity": "info",
            "title": "Plugin allowlist configured",
            "description": f"Allowed plugins: {', '.join(allow)}",
            "recommendation": "Review allowed plugins periodically",
            "auto_fixable": False,
            "current_value": allow
        }


def check_paired_devices() -> Dict:
    """Check paired devices."""
    paired_file = OPENCLAW_DIR / "devices" / "paired.json"

    if not paired_file.exists():
        return {
            "id": "ACC001",
            "category": "access",
            "name": "Paired Devices",
            "severity": "info",
            "title": "No paired devices",
            "description": "No devices are paired with this gateway",
            "recommendation": "Pair devices as needed",
            "auto_fixable": False,
            "current_value": 0
        }

    try:
        with open(paired_file, 'r') as f:
            devices = json.load(f)
        count = len(devices)

        if count > 5:
            return {
                "id": "ACC001",
                "category": "access",
                "name": "Paired Devices",
                "severity": "medium",
                "title": f"Many paired devices ({count})",
                "description": f"{count} devices are paired with this gateway",
                "recommendation": "Review paired devices and remove unused ones",
                "auto_fixable": False,
                "current_value": count
            }
        else:
            return {
                "id": "ACC001",
                "category": "access",
                "name": "Paired Devices",
                "severity": "info",
                "title": f"{count} paired device(s)",
                "description": f"{count} devices are paired",
                "recommendation": "Regularly review paired devices",
                "auto_fixable": False,
                "current_value": count
            }
    except (OSError, json.JSONDecodeError, UnicodeDecodeError, TypeError) as exc:
        return make_incomplete_check(
            "ACC001R", "设备配对读取",
            f"无法读取 {paired_file}: {type(exc).__name__}: {exc}",
        )


def check_channel_permissions() -> List[Dict]:
    """Check channel permission configurations."""
    findings = []
    credentials_dir = OPENCLAW_DIR / "credentials"

    if not credentials_dir.exists():
        return findings

    for cred_file in credentials_dir.glob("*.json"):
        if "allowFrom" in cred_file.name:
            try:
                with open(cred_file, 'r') as f:
                    data = json.load(f)
                allow_from = data.get("allowFrom", [])
                channel = cred_file.name.replace("-allowFrom.json", "").replace("feishu-", "feishu/")

                if not allow_from:
                    findings.append({
                        "id": "ACC002",
                        "category": "access",
                        "name": "Channel Permissions",
                        "severity": "medium",
                        "title": f"No allowlist for {channel}",
                        "description": f"Channel {channel} has no user allowlist configured",
                        "recommendation": "Configure user allowlist to restrict access",
                        "auto_fixable": False,
                        "current_value": "Unrestricted",
                        "location": str(cred_file)
                    })
                else:
                    findings.append({
                        "id": "ACC002",
                        "category": "access",
                        "name": "Channel Permissions",
                        "severity": "info",
                        "title": f"{channel}: {len(allow_from)} allowed user(s)",
                        "description": f"Channel {channel} has {len(allow_from)} allowed users",
                        "recommendation": "Review allowed users periodically",
                        "auto_fixable": False,
                        "current_value": len(allow_from),
                        "location": str(cred_file)
                    })
            except (OSError, json.JSONDecodeError, UnicodeDecodeError, TypeError) as exc:
                findings.append(make_incomplete_check(
                    "ACC002R", f"频道权限文件 {cred_file.name}",
                    f"无法读取 {cred_file}: {type(exc).__name__}: {exc}",
                ))

    return findings


def check_config_permissions() -> Dict:
    """深度检查：配置文件权限是否过宽。"""
    if not CONFIG_FILE.exists():
        return make_incomplete_check(
            "CFG006", "配置文件权限", f"配置文件不存在: {CONFIG_FILE}"
        )
    try:
        mode = CONFIG_FILE.stat().st_mode & 0o777
    except OSError as exc:
        return make_incomplete_check(
            "CFG006", "配置文件权限", f"无法读取文件权限: {exc}"
        )
    if mode & 0o077:
        return {
            "id": "CFG006", "category": "config", "name": "Config File Permissions",
            "severity": "medium", "title": "配置文件权限过宽",
            "description": f"{CONFIG_FILE} 的权限为 {oct(mode)}，同组或其他用户可读",
            "recommendation": "执行 chmod 600 ~/.openclaw/openclaw.json",
            "auto_fixable": False, "current_value": oct(mode),
        }
    return {
        "id": "CFG006", "category": "config", "name": "Config File Permissions",
        "severity": "info", "title": "配置文件权限正常",
        "description": f"权限为 {oct(mode)}，仅当前用户可读写",
        "recommendation": "保持当前权限", "auto_fixable": False,
        "current_value": oct(mode),
    }


def check_exec_approvals() -> Dict:
    """Check execution approval configuration."""
    approvals_file = OPENCLAW_DIR / "exec-approvals.json"

    if not approvals_file.exists():
        return {
            "id": "ACC003",
            "category": "access",
            "name": "Execution Approvals",
            "severity": "low",
            "title": "Execution approvals not configured",
            "description": "No execution approval system configured",
            "recommendation": "Consider enabling execution approvals for sensitive commands",
            "auto_fixable": False,
            "current_value": "Not configured"
        }

    return {
        "id": "ACC003",
        "category": "access",
        "name": "Execution Approvals",
        "severity": "info",
        "title": "Execution approvals configured",
        "description": "Execution approval system is in place",
        "recommendation": "Review approval settings periodically",
        "auto_fixable": False,
        "current_value": "Configured"
    }


_SENSITIVE_KEYS = {"apikey", "api_key", "token", "secret", "password", "appsecret"}


def _is_placeholder(value) -> bool:
    """环境变量引用或空值视为非明文，不判定为泄露。"""
    if not isinstance(value, str) or not value.strip():
        return True
    stripped = value.strip()
    return stripped.startswith(("${", "$", "env:", "ENV:"))


def _plaintext_secrets(node) -> List[str]:
    """递归找出疑似明文凭据的字段名；仅返回字段名，不返回值。"""
    found = []
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(value, (dict, list)):
                found.extend(_plaintext_secrets(value))
            elif str(key).lower().replace("-", "_") in _SENSITIVE_KEYS and not _is_placeholder(value):
                found.append(str(key))
    elif isinstance(node, list):
        for item in node:
            found.extend(_plaintext_secrets(item))
    return found


def _coverage_finding(rule_id: str, name: str, reason: str) -> Dict:
    """配置不可读时明确标记「未覆盖」，避免静默缺失。"""
    return {
        "id": rule_id,
        "category": "access" if rule_id.startswith("ACC") else "config",
        "name": name,
        "severity": "info",
        "title": f"未覆盖: {name}",
        "description": reason,
        "recommendation": "修复配置读取问题后重新运行，本次未覆盖该项检查。",
        "auto_fixable": False,
        "current_value": "Not covered",
        "coverage": "not_covered",
    }


def check_channel_lifecycle(config: Dict) -> Dict:
    """频道生命周期：凭据是否明文存储、是否启用、账号数量。"""
    channels = config.get("channels", {})
    if not isinstance(channels, dict) or not channels:
        return {
            "id": "ACC004", "category": "access", "name": "Channel Lifecycle",
            "severity": "info", "title": "未配置频道",
            "description": "配置中没有任何频道定义，无法检查频道凭据与生命周期。",
            "recommendation": "如已启用频道，请在配置中补充后重新检查。",
            "auto_fixable": False, "current_value": "none", "coverage": "covered",
        }

    enabled = []
    leaked = []
    for name, channel_config in channels.items():
        if not isinstance(channel_config, dict) or not channel_config.get("enabled", False):
            continue
        enabled.append(name)
        for key in _plaintext_secrets(channel_config):
            leaked.append(f"{name}.{key}")

    if leaked:
        return {
            "id": "ACC004", "category": "access", "name": "Channel Lifecycle",
            "severity": "high", "title": "频道凭据明文存储",
            "description": f"以下频道配置含明文凭据（仅列字段名）: {', '.join(leaked)}",
            "recommendation": "改用环境变量引用（如 ${CHANNEL_TOKEN}）并及时轮换已泄露的凭据。",
            "auto_fixable": False, "current_value": f"{len(leaked)} plaintext field(s)",
            "coverage": "covered",
        }
    return {
        "id": "ACC004", "category": "access", "name": "Channel Lifecycle",
        "severity": "info",
        "title": f"频道生命周期正常（{len(enabled)} 个已启用）",
        "description": f"已启用频道: {', '.join(enabled) if enabled else '无'}；未发现明文凭据。",
        "recommendation": "定期复核频道账号与凭据有效期，移除不再使用的账号。",
        "auto_fixable": False, "current_value": len(enabled), "coverage": "covered",
    }


def check_api_key_lifecycle(config: Dict) -> Dict:
    """模型 / API Key 生命周期：是否明文存储、是否配置提供方。"""
    providers = config.get("models", {}).get("providers", {})
    if not isinstance(providers, dict) or not providers:
        return {
            "id": "CFG007", "category": "config", "name": "API Key Lifecycle",
            "severity": "info", "title": "未配置模型提供方",
            "description": "配置中没有 models.providers，无法检查 API Key 生命周期。",
            "recommendation": "如使用外部模型服务，请配置提供方并改用环境变量保存密钥。",
            "auto_fixable": False, "current_value": "none", "coverage": "covered",
        }

    leaked = []
    for provider, provider_config in providers.items():
        for key in _plaintext_secrets(provider_config):
            leaked.append(f"{provider}.{key}")

    if leaked:
        return {
            "id": "CFG007", "category": "config", "name": "API Key Lifecycle",
            "severity": "high", "title": "模型 API Key 明文存储",
            "description": f"以下提供方配置含明文凭据（仅列字段名）: {', '.join(leaked)}",
            "recommendation": "改用环境变量引用，建立 90 天轮换计划，并撤销可能已泄露的 Key。",
            "auto_fixable": False, "current_value": f"{len(leaked)} plaintext field(s)",
            "coverage": "covered",
        }
    return {
        "id": "CFG007", "category": "config", "name": "API Key Lifecycle",
        "severity": "info",
        "title": f"API Key 未明文存储（{len(providers)} 个提供方）",
        "description": f"提供方: {', '.join(providers)}；密钥均为环境变量引用或空值。",
        "recommendation": "保持使用环境变量，并按季度轮换 API Key。",
        "auto_fixable": False, "current_value": len(providers), "coverage": "covered",
    }


def run_audit(
    deep: bool = False,
    auto_fix: bool = False,
    quiet: bool = False
) -> Dict:
    """
    Run comprehensive security audit.

    Args:
        deep: Include deeper checks
        auto_fix: Attempt to fix issues automatically
        quiet: Suppress output

    Returns:
        Dict with audit results
    """
    config, config_error = load_config_ex()
    skill_config, skill_config_error = load_skill_config_ex()

    findings = []
    if config_error:
        findings.append(make_incomplete_check(
            "CFG000", "OpenClaw 配置读取", config_error
        ))
        eprint(f"[error] {config_error}")
    if skill_config_error:
        findings.append(make_incomplete_check(
            "CFG000B", "技能配置读取", skill_config_error
        ))

    # Config checks（配置缺失时不能凭空判定为安全）
    if config:
        findings.append(check_gateway_bind(config))
        findings.append(check_auth_mode(config))
        findings.append(check_token_strength(config))
        findings.append(check_tailscale(config))
        findings.append(check_plugins(config))
        if deep:
            findings.append(check_config_permissions())
        findings.append(check_channel_lifecycle(config))
        findings.append(check_api_key_lifecycle(config))
    else:
        # 配置不可读时不能静默缺失，要明确标记这两项未覆盖。
        findings.append(_coverage_finding(
            "ACC004", "频道生命周期", "OpenClaw 配置不可读，未覆盖频道凭据与账号生命周期检查。"
        ))
        findings.append(_coverage_finding(
            "CFG007", "模型与 API Key 生命周期", "OpenClaw 配置不可读，未覆盖模型提供方与 API Key 生命周期检查。"
        ))

    # Access checks
    findings.append(check_paired_devices())
    findings.extend(check_channel_permissions())
    findings.append(check_exec_approvals())

    # Calculate score
    weights = skill_config.get("scoring", {}).get("weights", {
        "critical": 25,
        "high": 15,
        "medium": 8,
        "low": 3,
        "info": 0
    })

    # Only count non-info findings for score
    score_findings = [f for f in findings if f["severity"] != "info"]
    score = calculate_score(score_findings, weights)
    rating, emoji = get_score_rating(score)

    # Summary
    summary = {
        "total": len(findings),
        "critical": sum(1 for f in findings if f["severity"] == "critical"),
        "high": sum(1 for f in findings if f["severity"] == "high"),
        "medium": sum(1 for f in findings if f["severity"] == "medium"),
        "low": sum(1 for f in findings if f["severity"] == "low"),
        "info": sum(1 for f in findings if f["severity"] == "info"),
        "incomplete": sum(1 for f in findings if f.get("incomplete")),
    }

    return {
        "score": score,
        "rating": rating,
        "emoji": emoji,
        "findings": findings,
        "summary": summary,
        "incomplete": has_incomplete(findings),
        "timestamp": datetime.now().isoformat(),
    }


def print_audit_results(results: Dict, i18n: Dict, verbose: bool = False):
    """Print audit results in table format（可读文案受 --lang 控制）。"""
    score = results["score"]
    emoji = results["emoji"]
    findings = results["findings"]
    summary = results["summary"]

    # Header
    print()
    print(f"{Colors.BOLD}{Colors.CYAN}🔐 {tr(i18n, 'title', 'OpenClaw Security Guard')} v{VERSION}{Colors.RESET}")
    print(f"{Colors.WHITE}{'━' * 50}{Colors.RESET}")
    print()

    incomplete_items = [f for f in findings if f.get("incomplete")]
    if incomplete_items:
        warning = tr(i18n, "ui.incomplete_warning", "以下检查未完成（{n} 项）")
        print(f"{Colors.RED}{Colors.BOLD}⚠️ {warning.format(n=len(incomplete_items))}；"
              f"{tr(i18n, 'ui.cannot_conclude', '不能判定为安全。')}{Colors.RESET}")
        for item in incomplete_items:
            print(f"  • {item['description']}")
        print()

    not_covered = [f for f in findings if f.get("coverage") == "not_covered"]
    if not_covered:
        print(f"{Colors.YELLOW}{Colors.BOLD}ℹ️ {tr(i18n, 'ui.not_covered', '未覆盖')}: "
              f"{', '.join(f['name'] for f in not_covered)}{Colors.RESET}")

    # Score
    if score >= 75:
        score_color = Colors.GREEN
    elif score >= 50:
        score_color = Colors.YELLOW
    else:
        score_color = Colors.RED

    score_label = tr(i18n, "ui.security_score", "Security Score")
    print(f"{Colors.BOLD}📊 {score_label}: {score_color}{score}/100{Colors.RESET} {emoji}")
    print()

    # Findings by severity
    for severity in ["critical", "high", "medium", "low", "info"]:
        sev_findings = [f for f in findings if f["severity"] == severity]
        if not sev_findings:
            continue

        print(f"\n{print_severity(severity, i18n)}\n")

        for f in sev_findings:
            print(f"  {Colors.YELLOW}•{Colors.RESET} {f['title']}")
            if verbose:
                print(f"    {Colors.CYAN}ID:{Colors.RESET} {f['id']}")
                print(f"    {Colors.CYAN}{tr(i18n, 'ui.description', 'Description')}:{Colors.RESET} {f['description']}")
            print(f"    {Colors.CYAN}{tr(i18n, 'ui.recommendation', 'Recommendation')}:{Colors.RESET} {f['recommendation']}")
            if f.get("coverage") == "not_covered":
                print(f"    {Colors.YELLOW}{tr(i18n, 'ui.not_covered', '未覆盖')}{Colors.RESET}")
            if f.get("auto_fixable") and f["severity"] not in ["info"]:
                print(f"    {Colors.GREEN}✓ {tr(i18n, 'ui.fix_available', 'Auto-fix available')}{Colors.RESET}")
            print()

    # Summary
    print(f"\n{Colors.BOLD}📈 {tr(i18n, 'ui.summary', 'Summary')}{Colors.RESET}")
    for severity in ("critical", "high", "medium", "low", "info"):
        label = tr(i18n, f"ui.{severity}", severity.capitalize())
        print(f"  {label}: {summary[severity]}")

    # Fix hint
    fixable = [f for f in findings if f.get("auto_fixable") and f["severity"] not in ["info"]]
    if fixable:
        hint = tr(i18n, "ui.fix_hint", "Run with --fix to auto-fix {n} issue(s)")
        print(f"\n{Colors.CYAN}💡 {hint.format(n=len(fixable))}{Colors.RESET}")


if __name__ == "__main__":
    results = run_audit(deep=True)
    print(json.dumps(results, indent=2, ensure_ascii=False))