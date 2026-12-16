#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WorkBuddy 桌面辅助通道 v1.0.0（v1.4.0 新增）

定位：移动通道（短信登录双令牌）失效时的桌面回退检测器。
只读检测，不写任何文件、不改动 reward-helper 技能目录。

检测三件事：
  1. reward-helper 技能是否存在（workbuddy-reward-helper/scripts/main.py）
  2. 本地明文备份 token 是否有效（同 uid + 同域名 + 明文 + 未过期，
     与 reward-helper/credentials.py 的 _load_backup 四重校验同口径）
  3. 给出建议动作（桌面通道可用 / 需重登桌面端 / 需重走短信登录）

输出（stdout，一行结论 + JSON 详情，不含 token 原文）：
  DESKTOP=OK        桌面通道可用（reward-helper 在 + 有效备份 token）
  DESKTOP=NO_SKILL  reward-helper 技能缺失
  DESKTOP=NO_TOKEN  无有效明文备份 token（桌面端需重新登录）
  DESKTOP=EXPIRED   备份 token 已过期

用法:
    python3 desktop_bridge.py            # 只读检测，输出结论
    python3 desktop_bridge.py --json     # 仅输出 JSON 详情
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wbcommon as wb

# reward-helper 技能常见位置（按优先级）
REWARD_HELPER_CANDIDATES = [
    Path.home() / ".workbuddy/skills/workbuddy-reward-helper",
    Path.home() / ".codebuddy/skills/workbuddy-reward-helper",
]

# 本地明文备份目录（macOS 主路径；其他平台按 reward-helper/credentials.py 同构）
AUTH_DIR_CANDIDATES = [
    Path.home() / "Library/Application Support/CodeBuddyExtension/Data/Public/auth",
    Path.home() / ".config/CodeBuddyExtension/Data/Public/auth",
]

MIN_TOKEN_LEN = 100          # 与 reward-helper _load_backup 同口径
MIN_TTL_MS = 60 * 1000       # 剩余有效期下限（1 分钟），避免"临过期"误判


def find_reward_helper():
    for p in REWARD_HELPER_CANDIDATES:
        if (p / "scripts" / "main.py").exists():
            return p
    return None


def scan_backup_tokens(expect_uid="", expect_domain=""):
    """扫描 auth 目录下的滚动明文备份，返回按 mtime 降序的有效候选列表。

    四重校验（与 reward-helper/credentials.py _load_backup 一致）：
      明文 token / 同 uid / 同 domain / 未临过期。只返回元信息，绝不返回 token 原文。
    """
    out = []
    for auth_dir in AUTH_DIR_CANDIDATES:
        if not auth_dir.is_dir():
            continue
        try:
            names = os.listdir(auth_dir)
        except OSError:
            continue
        for fname in names:
            if not fname.endswith(".info"):
                continue
            fpath = auth_dir / fname
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    gd = json.load(f)
            except (OSError, json.JSONDecodeError):
                continue
            g_auth = gd.get("auth") or {}
            g_account = gd.get("account") or {}
            g_token = g_auth.get("accessToken")
            g_uid = g_account.get("uid") or ""
            g_domain = g_auth.get("domain") or ""
            g_exp = wb.norm_expires(g_auth.get("expiresAt"))
            if not (isinstance(g_token, str) and len(g_token) > MIN_TOKEN_LEN):
                continue
            if expect_uid and g_uid != expect_uid:
                continue
            if expect_domain and g_domain != expect_domain:
                continue
            now_ms = datetime.now().timestamp() * 1000
            if not (g_exp and g_exp > now_ms + MIN_TTL_MS):
                continue
            out.append({
                "file": str(fpath),
                "uid": wb.mask(g_uid, 8),
                "domain": g_domain,
                "expires_at": g_exp,
                "expires_desc": wb.describe_exp(g_exp),
                "mtime": fpath.stat().st_mtime,
            })
    out.sort(key=lambda x: x["mtime"], reverse=True)
    return out


def main():
    ap = argparse.ArgumentParser(description="桌面辅助通道检测（只读）")
    ap.add_argument("--json", action="store_true", help="仅输出 JSON 详情")
    args = ap.parse_args()

    cfg = wb.read_runtime_config()
    expect_uid = cfg.get("uid") or ""
    expect_domain = cfg.get("domain") or wb.DEFAULT_DOMAIN

    rh = find_reward_helper()
    backups = scan_backup_tokens(expect_uid, expect_domain)

    if not rh:
        result = {"desktop": "NO_SKILL",
                  "reason": "reward-helper 技能缺失（%s）" % [str(p) for p in REWARD_HELPER_CANDIDATES]}
    elif not backups:
        result = {"desktop": "NO_TOKEN",
                  "reason": "无有效明文备份 token（同 uid/同域名/未过期均不满足），桌面端需重新登录",
                  "reward_helper": str(rh)}
    else:
        result = {"desktop": "OK",
                  "reward_helper": str(rh),
                  "backup_count": len(backups),
                  "latest_backup": {k: v for k, v in backups[0].items() if k != "mtime"}}

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("DESKTOP=%s" % result["desktop"])
        print(json.dumps(result, ensure_ascii=False))

    # 退出码：0=桌面通道可用；1=不可用（NO_SKILL/NO_TOKEN/EXPIRED）
    sys.exit(0 if result["desktop"] == "OK" else 1)


if __name__ == "__main__":
    main()