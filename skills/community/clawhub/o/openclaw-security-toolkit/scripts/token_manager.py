#!/usr/bin/env python3
"""
OpenClaw Security Guard - Token Manager
Manage authentication tokens.
"""

import json
import secrets
import string
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime

from utils import (
    OPENCLAW_DIR, CONFIG_FILE, load_config_ex, atomic_write_json,
    mask_secret, Colors, eprint,
)


def get_token_info() -> Dict:
    """Get token information."""
    config, config_error = load_config_ex()
    if config_error:
        eprint(f"[error] {config_error}")
        return {"exists": False, "length": 0, "strength": "unknown",
                "entropy": 0, "error": config_error}
    gateway = config.get("gateway", {})
    auth = gateway.get("auth", {})
    token = auth.get("token", "")

    if not token:
        return {
            "exists": False,
            "length": 0,
            "strength": "none",
            "entropy": 0
        }

    # Analyze token
    length = len(token)
    charset = set(token)

    # Calculate entropy
    import math
    charset_size = 0
    if any(c.islower() for c in token):
        charset_size += 26
    if any(c.isupper() for c in token):
        charset_size += 26
    if any(c.isdigit() for c in token):
        charset_size += 10
    if any(c in string.punctuation for c in token):
        charset_size += len(string.punctuation)

    entropy = length * math.log2(max(charset_size, 1)) if charset_size > 0 else 0

    # Determine strength
    if length >= 32 and entropy >= 128:
        strength = "strong"
    elif length >= 24 and entropy >= 96:
        strength = "good"
    elif length >= 16:
        strength = "moderate"
    else:
        strength = "weak"

    return {
        "exists": True,
        "length": length,
        "strength": strength,
        "entropy": round(entropy, 1),
        "charset_size": charset_size,
        "has_lowercase": any(c.islower() for c in token),
        "has_uppercase": any(c.isupper() for c in token),
        "has_digits": any(c.isdigit() for c in token),
        "has_special": any(c in string.punctuation for c in token)
    }


def generate_token(length: int = 32) -> str:
    """Generate a secure random token."""
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def rotate_token(
    new_token: str = None, length: int = 32, show_token: bool = False
) -> Dict:
    """
    轮换认证令牌。

    安全保证：
    - 写入前自动备份，原子替换，权限 0600。
    - 默认只在返回值中给出掩码；完整令牌仅在 show_token=True 时返回，
      即便如此也不会自动打印到终端。
    """
    # 防御性校验：CLI 已用 argparse 拦截非法值，这里防止 API 调用方写入空令牌。
    if length < 8:
        return {"success": False, "error": "令牌长度必须 >= 8（拒绝写入空令牌或弱令牌）"}

    config, config_error = load_config_ex()
    if config_error:
        return {"success": False, "error": config_error}

    old_token = config.get("gateway", {}).get("auth", {}).get("token", "")
    if new_token is None:
        new_token = generate_token(length)

    if "gateway" not in config:
        config["gateway"] = {}
    if "auth" not in config["gateway"]:
        config["gateway"]["auth"] = {}

    config["gateway"]["auth"]["token"] = new_token
    config["gateway"]["auth"]["mode"] = "token"

    backup_path = atomic_write_json(CONFIG_FILE, config, backup=True)

    result = {
        "success": True,
        "old_token_length": len(old_token) if old_token else 0,
        "new_token_masked": mask_secret(new_token),
        "new_token_length": len(new_token),
        "backup_path": str(backup_path) if backup_path else None,
        "message": "令牌已轮换。请重启 gateway 使更改生效。",
        "rollback": (
            f"如需回滚：cp {backup_path} {CONFIG_FILE}" if backup_path else None
        ),
    }
    if show_token:
        result["new_token"] = new_token
    return result


def print_token_status(info: Dict, i18n: Dict):
    """Print token status information."""
    print()

    if not info["exists"]:
        print(f"{Colors.RED}❌ No token configured{Colors.RESET}")
        print(f"\n  Run with --generate to create a new token")
        return

    # Strength color
    strength = info["strength"]
    if strength == "strong":
        color = Colors.GREEN
        emoji = "✅"
    elif strength == "good":
        color = Colors.GREEN
        emoji = "✅"
    elif strength == "moderate":
        color = Colors.YELLOW
        emoji = "⚠️"
    else:
        color = Colors.RED
        emoji = "🔴"

    print(f"{Colors.BOLD}🔑 Token Status{Colors.RESET}\n")
    print(f"  Strength: {color}{emoji} {strength.upper()}{Colors.RESET}")
    print(f"  Length: {info['length']} characters")
    print(f"  Entropy: {info['entropy']} bits")
    print()

    # Character composition
    print(f"{Colors.BOLD}📋 Character Composition{Colors.RESET}\n")
    print(f"  Lowercase: {'✅' if info['has_lowercase'] else '❌'}")
    print(f"  Uppercase: {'✅' if info['has_uppercase'] else '❌'}")
    print(f"  Digits: {'✅' if info['has_digits'] else '❌'}")
    print(f"  Special: {'✅' if info['has_special'] else '❌'}")
    print()

    # Recommendations
    if strength in ["weak", "moderate"]:
        print(f"{Colors.YELLOW}💡 Recommendation: Consider rotating to a stronger token{Colors.RESET}")
        print(f"   Run: openclaw-security token rotate")


if __name__ == "__main__":
    info = get_token_info()
    print(json.dumps(info, indent=2))