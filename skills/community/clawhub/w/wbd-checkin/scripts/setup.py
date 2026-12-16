#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WorkBuddy 签到凭证注入器 v1.3.0（跨平台）

相对 v1.2.0:
  - 修复 refresh_token 提取缺陷：旧版 deep_extract 从未匹配 RT_KEYS，
    从登录态文件/JSON 注入时 refresh_token 会被静默丢掉（链条断在起点）。
  - 配置路径与写入统一走 wbcommon（唯一真相源 + 原子写 + 0600 + 旧 RT 备份）。
  - 透传 refresh_token_prev / rotated_at，不覆盖轮换状态。

凭证来源（按优先级）:
  1. 命令行：--token + --uid
  2. 命令行：--auth-json '<登录态JSON>'  或  --config <已有config.json>
  3. 命令行：--path <登录态文件>
  4. 环境变量：WB_ACCESS_TOKEN / WB_UID / WB_DOMAIN / WB_ENTERPRISE_ID / WB_EXPIRES_AT
  5. 自动探测：跨平台候选目录 + 目录内递归查找

用法:
    python3 setup.py                                  # 自动探测并注入
    python3 setup.py --token <t> --uid <u>            # 直接粘贴凭证注入
    python3 setup.py --auth-json '<json>'             # 从登录态 JSON 文本注入
    python3 setup.py --config /path/config.json       # 从已有配置复制
    python3 setup.py --path /自定义/路径.info          # 指定登录态文件
    echo '<json>' | python3 setup.py                  # 从管道读取
    python3 setup.py --check                          # 只检查当前注入状态
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wbcommon as wb

CONFIG_OUT = wb.HERE / "config.json"
CONFIG_PATHS = wb.CONFIG_PATHS

# 跨平台登录态候选位置（Win/macOS/Linux 全覆盖）
CANDIDATES = [
    # macOS
    "~/Library/Application Support/CodeBuddyExtension/Data/Public/auth/workbuddy-desktop.info",
    "~/Library/Application Support/WorkBuddy/Data/Public/auth/workbuddy-desktop.info",
    "~/Library/Application Support/CodeBuddy/auth/workbuddy-desktop.info",
    # Windows
    "%APPDATA%/CodeBuddyExtension/Data/Public/auth/workbuddy-desktop.info",
    "%APPDATA%/WorkBuddy/Data/Public/auth/workbuddy-desktop.info",
    "%LOCALAPPDATA%/CodeBuddyExtension/Data/Public/auth/workbuddy-desktop.info",
    # Linux / 容器
    "~/.config/CodeBuddyExtension/Data/Public/auth/workbuddy-desktop.info",
    "~/.config/WorkBuddy/Data/Public/auth/workbuddy-desktop.info",
    "~/.codebuddy/auth/workbuddy-desktop.info",
]

RT_KEYS = wb.RT_KEYS
PREV_RT_KEYS = ("refreshToken_prev", "refresh_token_prev")
ROTATED_KEYS = ("rotated_at", "rotatedAt")


def mask(v, n=8):
    return wb.mask(v, n)


def is_placeholder(v):
    return not wb.is_real(v)


def describe_expiry(exp):
    if not exp:
        return "未知"
    return wb.describe_exp(exp)


def deep_extract(obj, out):
    """在任意嵌套 JSON 里递归找凭证字段，兼容不同版本登录态结构。

    v1.3.0 修复：补上 refresh_token / refresh_token_prev / rotated_at 的提取
    （v1.2.0 定义了 RT_KEYS 却从未使用，导致注入即丢 RT）。
    """
    if isinstance(obj, dict):
        for k, v in obj.items():
            lk = k.lower()
            if isinstance(v, str) and v.strip():
                if not out.get("access_token") and lk in [x.lower() for x in wb.TOKEN_KEYS]:
                    if v.startswith("ey") or len(v) > 40:
                        out["access_token"] = v.strip()
                elif not out.get("uid") and lk in [x.lower() for x in wb.UID_KEYS]:
                    if not is_placeholder(v):
                        out["uid"] = v.strip()
                elif not out.get("domain") and lk in [x.lower() for x in wb.DOMAIN_KEYS]:
                    out["domain"] = v.strip()
                elif not out.get("enterprise_id") and lk in [x.lower() for x in wb.ENT_KEYS]:
                    out["enterprise_id"] = v.strip()
                elif not out.get("refresh_token") and lk in [x.lower() for x in RT_KEYS]:
                    if v.startswith("ey") or len(v) > 40:
                        out["refresh_token"] = v.strip()
                elif not out.get("refresh_token_prev") and lk in [x.lower() for x in PREV_RT_KEYS]:
                    if v.startswith("ey") or len(v) > 40:
                        out["refresh_token_prev"] = v.strip()
                elif not out.get("rotated_at") and lk in [x.lower() for x in ROTATED_KEYS]:
                    out["rotated_at"] = v.strip()
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                if not out.get("expires_at") and lk in [x.lower() for x in wb.EXP_KEYS]:
                    out["expires_at"] = int(v)
            elif isinstance(v, (dict, list)):
                deep_extract(v, out)
    elif isinstance(obj, list):
        for x in obj:
            deep_extract(x, out)
    return out


def normalize(d):
    out = {"access_token": "", "uid": "", "domain": "", "enterprise_id": "",
           "expires_at": 0, "refresh_token": "", "refresh_token_prev": "",
           "rotated_at": ""}
    deep_extract(d, out)
    out["domain"] = out.get("domain") or wb.DEFAULT_DOMAIN
    out["expires_at"] = wb.norm_expires(out.get("expires_at", 0))
    return out


def load_json_file(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def discover_auth_file():
    """跨平台探测登录态文件；找不到再在常见根目录里递归搜 .info / auth*.json。"""
    for c in CANDIDATES:
        p = Path(os.path.expandvars(os.path.expanduser(c)))
        if p.is_file():
            return p
    if sys.platform == "darwin":
        roots = ["~/Library/Application Support/CodeBuddyExtension",
                 "~/Library/Application Support/WorkBuddy",
                 "~/Library/Application Support/CodeBuddy"]
    elif sys.platform == "win32":
        roots = ["%APPDATA%/CodeBuddyExtension", "%APPDATA%/WorkBuddy",
                 "%LOCALAPPDATA%/CodeBuddyExtension"]
    else:
        roots = ["~/.config/CodeBuddyExtension", "~/.config/WorkBuddy",
                 "~/.codebuddy", "~/.codebuddy/local_storage"]
    for r in roots:
        root = Path(os.path.expandvars(os.path.expanduser(r)))
        if not root.is_dir():
            continue
        for pat in ("*.info", "auth*.json", "*auth*.json"):
            for h in sorted(root.rglob(pat)):
                try:
                    cfg = normalize(load_json_file(h))
                except Exception:
                    continue
                if cfg["access_token"] and cfg["uid"]:
                    return h
    return None


def do_check():
    if not CONFIG_OUT.exists():
        print("[状态] 未注入：缺少 %s" % CONFIG_OUT, file=sys.stderr)
        return 2
    try:
        cfg = normalize(load_json_file(CONFIG_OUT))
    except Exception as e:
        print("[状态] 配置损坏: %s" % e, file=sys.stderr)
        return 2
    if is_placeholder(cfg["access_token"]) or is_placeholder(cfg["uid"]):
        print("[状态] 未注入：配置中仍是占位符", file=sys.stderr)
        return 2
    print("[状态]   已注入凭证")
    print("[有效期] %s" % describe_expiry(cfg.get("expires_at")))
    print("[预览]   token=%s  uid=%s  domain=%s"
          % (mask(cfg["access_token"]), mask(cfg["uid"]), cfg.get("domain")))
    print("[轮换]   refresh_token=%s 上次轮换=%s"
          % ("有" if cfg.get("refresh_token") else "无", cfg.get("rotated_at") or "从未"))
    return 0


def main():
    ap = argparse.ArgumentParser(description="注入 WorkBuddy 签到凭证（跨平台 v1.3.0）")
    ap.add_argument("--token", help="access token（也可由 WB_ACCESS_TOKEN 提供）")
    ap.add_argument("--uid", help="用户 ID（也可由 WB_UID 提供）")
    ap.add_argument("--auth-json", help="登录态 JSON 文本")
    ap.add_argument("--config", help="从已有 config.json 读取凭证")
    ap.add_argument("--path", help="登录态文件路径")
    ap.add_argument("--check", action="store_true", help="只检查当前注入状态")
    args = ap.parse_args()

    if args.check:
        return do_check()

    cfg = {"access_token": "", "uid": "", "domain": wb.DEFAULT_DOMAIN,
           "enterprise_id": "", "expires_at": 0, "refresh_token": "",
           "refresh_token_prev": "", "rotated_at": ""}
    source = ""

    # 1) 命令行直接给凭证
    if args.token or args.uid:
        cfg["access_token"] = (args.token or "").strip()
        cfg["uid"] = (args.uid or "").strip()
        source = "命令行参数"

    # 2) 登录态 JSON 文本 / 已有配置文件 / 指定文件 / 管道
    raw = None
    if args.auth_json:
        raw, source = args.auth_json, "--auth-json"
    elif args.config:
        p = Path(os.path.expanduser(args.config))
        if not p.is_file():
            print("[错误] 配置文件不存在: %s" % p, file=sys.stderr)
            return 2
        raw, source = p.read_text(encoding="utf-8"), str(p)
    elif args.path:
        p = Path(os.path.expanduser(args.path))
        if not p.is_file():
            print("[错误] 登录态文件不存在: %s" % p, file=sys.stderr)
            return 2
        raw, source = p.read_text(encoding="utf-8"), str(p)
    elif not sys.stdin.isatty():
        txt = sys.stdin.read()
        if txt.strip():
            raw, source = txt, "stdin"

    if raw and not (cfg["access_token"] and cfg["uid"]):
        try:
            parsed = normalize(json.loads(raw))
        except Exception as e:
            print("[错误] 无法解析 JSON: %s" % e, file=sys.stderr)
            return 2
        for k in cfg:
            if not cfg[k] and parsed.get(k):
                cfg[k] = parsed[k]

    # 3) 环境变量
    if not (cfg["access_token"] and cfg["uid"]):
        cfg["access_token"] = cfg["access_token"] or os.environ.get("WB_ACCESS_TOKEN", "").strip()
        cfg["uid"] = cfg["uid"] or os.environ.get("WB_UID", "").strip()
        if not cfg["domain"]:
            cfg["domain"] = os.environ.get("WB_DOMAIN", "").strip() or wb.DEFAULT_DOMAIN
        if not cfg["enterprise_id"]:
            cfg["enterprise_id"] = os.environ.get("WB_ENTERPRISE_ID", "").strip()
        if not cfg["expires_at"]:
            cfg["expires_at"] = wb.norm_expires(os.environ.get("WB_EXPIRES_AT", "0") or 0)
        if cfg["access_token"] and cfg["uid"]:
            source = source or "环境变量"

    # 4) 自动探测
    if not (cfg["access_token"] and cfg["uid"]):
        p = discover_auth_file()
        if p:
            try:
                parsed = normalize(load_json_file(p))
            except Exception:
                parsed = {}
            for k in ("access_token", "uid", "domain", "enterprise_id", "expires_at",
                      "refresh_token", "refresh_token_prev", "rotated_at"):
                if parsed.get(k):
                    cfg[k] = parsed[k]
            source = str(p)

    if is_placeholder(cfg["access_token"]) or is_placeholder(cfg["uid"]):
        print("[错误] 未能获取有效凭证（access_token / uid 缺失或仍是占位符）。\n"
              "       当前平台 %s，请换一种注入方式：\n"
              "         python3 setup.py --token <access_token> --uid <uid>\n"
              "         python3 setup.py --auth-json '<登录态JSON>'\n"
              "         python3 setup.py --path /path/to/登录态文件.info\n"
              "         python3 sms-login.py send --phone <手机号>   # 移动端首选"
              % sys.platform, file=sys.stderr)
        return 2

    written = wb.write_configs({k: v for k, v in cfg.items() if v})
    print("[凭证来源] %s" % source)
    print("[有效期]   %s" % describe_expiry(cfg["expires_at"]))
    print("[预览]     token=%s  uid=%s" % (mask(cfg["access_token"]), mask(cfg["uid"])))
    if cfg.get("refresh_token"):
        print("[轮换]     refresh_token 已保存，之后每次签到自动轮换续期")
    print("[已写入]   %d 处配置（权限 0600）:" % len(written))
    for p in written:
        print("             - %s" % p)
    print("\n[下一步] 运行 python3 checkin.py 即可签到（默认每次运行自动轮换令牌）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
