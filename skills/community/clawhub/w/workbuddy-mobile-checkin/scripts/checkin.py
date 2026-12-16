#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WorkBuddy 每日签到 v1.3.0 —— 双令牌主动轮换 + 幂等签到

相对 v1.2.0 的核心变化：
  - 默认每次运行都主动做一次双令牌轮换（--refresh-policy always），
    不再等 access_token 401 才被动续期。链条每天走一次，断裂 24 小时内必被发现，
    而不是 60 天后才炸。
  - 轮换请求带 X-Domain 且失败自动切换备用域（修掉 v1.2.0 checkin.py 漏带 X-Domain 的问题）。
  - 旧 refresh_token 自动转存 refresh_token_prev，轮换失败时用它兜底重试。
  - 配置读写收敛到 wbcommon（原子写 + 合并 + 0600），四脚本路径唯一真相源。
  - RESULT 行新增 rotated=yes/no，定时任务可感知轮换是否发生。

退出码契约（与 v1.2.0 一致，定时任务汇报依据）：
  0 + RESULT=OK   签到成功
  0 + RESULT=SKIP 今日已签到（幂等）
  1 + RESULT=FAIL 网络/接口失败，稍后重试
  2 + RESULT=CREDENTIALS_* 凭证缺失/失效 → 引导短信登录

用法:
    python3 checkin.py                       # 签到（默认 always 轮换策略）
    python3 checkin.py --refresh-policy auto # 临近过期才轮换（过期前 3 天）
    python3 checkin.py --refresh-policy never# 纯被动续期（v1.2.0 行为）
    python3 checkin.py status                # 查看最近一次结果
    python3 checkin.py --dry-run             # 轮换 + 查状态，不领取
    python3 checkin.py --force               # 强制领取（忽略"今日已签"）
    python3 checkin.py --config /path/c.json
    python3 checkin.py --no-notify           # 关闭系统通知
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wbcommon as wb

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_STATUS_FILE = SCRIPT_DIR / "last_checkin.json"

CODE_OK = 0
CODE_ALREADY = 10001
AUTH_CODES = (401, 403)

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_CREDENTIALS = 2


def notify(title, message, enabled=True):
    """跨平台桌面/手机通知，任何失败均静默忽略。"""
    if not enabled:
        return
    if "com.termux" in os.environ.get("PREFIX", "") or os.path.isdir("/data/data/com.termux"):
        try:
            subprocess.run(["termux-notification", "--title", title,
                            "--content", message, "--id", "wbcheckin"],
                           check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except Exception:
            pass
    if sys.platform == "darwin":
        try:
            script = 'display notification "%s" with title "%s" sound name "Default"' % (
                message.replace('"', '\\"'), title.replace('"', '\\"'))
            subprocess.run(["osascript", "-e", script], check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except Exception:
            pass
    try:
        subprocess.run(["notify-send", title, message], check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def save_status(result, status_file):
    try:
        with open(status_file, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    except Exception as e:
        wb.log("状态写入失败: %s" % e)


def check_expiry(cfg, do_notify=True):
    """返回 (ok, days_left)；已过期或临期时提醒。"""
    exp = wb.norm_expires(cfg.get("expires_at", 0))
    if not exp:
        return True, None
    from datetime import datetime
    days = (datetime.fromtimestamp(exp / 1000) - datetime.now()).days
    if days < 0:
        wb.log("token 已过期（%s）" % wb.describe_exp(exp))
        notify("WorkBuddy 签到", "Token 已过期，将尝试自动轮换", do_notify)
        return False, days
    if days < 7:
        wb.log("提示: token 将在 %d 天后过期，主动轮换会自动处理" % days)
    return True, days


def cmd_checkin(cfg_path, force=False, do_notify=True, status_file=None,
                policy="always", dry_run=False):
    status_file = status_file or DEFAULT_STATUS_FILE
    rotated = "no"

    # 1. 载入配置（环境变量优先，三处路径合并）
    cfg = wb.read_runtime_config(cfg_path)
    has_at = wb.is_real(cfg.get("access_token"))
    has_rt = wb.is_real(cfg.get("refresh_token"))

    if not has_at and not has_rt:
        wb.log("凭证缺失: 未找到任何有效配置（已查找 %s）" % [str(p) for p in wb.CONFIG_PATHS])
        wb.log("RESULT=CREDENTIALS_MISSING")
        notify("WorkBuddy 签到", "凭证缺失，请先短信登录", do_notify)
        save_status({"status": "credentials_missing", "rotated": False,
                     "ts": wb.now_iso()}, status_file)
        return EXIT_CREDENTIALS

    if cfg.get("_source"):
        wb.log("配置来源: %s" % cfg["_source"])

    # 2. 双令牌主动轮换（v1.3.0 核心）
    need = (policy == "always") or \
           (policy == "auto" and (not has_at or wb.token_needs_refresh(cfg)))
    if need and has_rt:
        new_cfg, why = wb.rotate_tokens(cfg)
        if new_cfg:
            cfg = new_cfg
            has_at = True
            rotated = "yes"
            wb.write_configs({k: cfg[k] for k in
                              ("access_token", "uid", "refresh_token", "expires_at",
                               "domain", "enterprise_id", "rotated_at") if cfg.get(k)})
            wb.log("新令牌已回写配置（旧 refresh_token 已转存备份）")
        else:
            wb.log("轮换失败: %s" % why)
            if not has_at:
                wb.log("RESULT=CREDENTIALS_INVALID")
                notify("WorkBuddy 签到", "凭证失效，请重新短信登录", do_notify)
                save_status({"status": "credentials_invalid", "reason": why,
                             "rotated": False, "ts": wb.now_iso()}, status_file)
                return EXIT_CREDENTIALS
            wb.log("仍有 access_token，继续尝试签到（可能尚未过期）")
    elif need and not has_rt:
        wb.log("无 refresh_token，跳过轮换（建议补一次短信登录获得，之后即可全自动）")

    # 3. 过期检查（过期且轮换没轮到 → 强制再轮一次）
    ok, _ = check_expiry(cfg, do_notify)
    if not ok:
        if has_rt:
            new_cfg, why = wb.rotate_tokens(cfg)
            if new_cfg:
                cfg = new_cfg
                rotated = "yes"
                wb.write_configs({k: cfg[k] for k in
                                  ("access_token", "uid", "refresh_token", "expires_at",
                                   "domain", "enterprise_id", "rotated_at") if cfg.get(k)})
                ok = True
        if not ok:
            wb.log("RESULT=CREDENTIALS_EXPIRED")
            return EXIT_CREDENTIALS

    headers = wb.build_headers(cfg, cfg["access_token"])

    # 4. 查询状态（401/403 → 轮换重试一次，保留 v1.2.0 的被动兜底）
    status_resp = None
    try:
        status_resp = wb.http_post(wb.STATUS_API, {}, headers=headers)
    except urllib.error.HTTPError as e:
        wb.log("状态查询 HTTP 错误: %s" % e.code)
        if e.code in AUTH_CODES and has_rt:
            new_cfg, why = wb.rotate_tokens(cfg)
            if new_cfg:
                cfg = new_cfg
                rotated = "yes"
                wb.write_configs({k: cfg[k] for k in
                                  ("access_token", "uid", "refresh_token", "expires_at",
                                   "domain", "enterprise_id", "rotated_at") if cfg.get(k)})
                headers = wb.build_headers(cfg, cfg["access_token"])
                try:
                    status_resp = wb.http_post(wb.STATUS_API, {}, headers=headers)
                except Exception as e2:
                    wb.log("轮换后重试仍失败: %s" % e2)
        if status_resp is None:
            wb.log("RESULT=CREDENTIALS_INVALID")
            notify("WorkBuddy 签到", "凭证已失效，请重新短信登录", do_notify)
            save_status({"status": "credentials_invalid", "rotated": rotated == "yes",
                         "ts": wb.now_iso()}, status_file)
            return EXIT_CREDENTIALS
    except Exception as e:
        wb.log("状态查询失败: %s" % e)
        wb.log("RESULT=FAIL reason=status_query rotated=%s" % rotated)
        notify("WorkBuddy 签到", "网络异常：%s" % e, do_notify)
        return EXIT_FAILED

    if status_resp.get("code") != CODE_OK:
        code = status_resp.get("code")
        wb.log("状态查询失败: code=%s msg=%s" % (code, status_resp.get("msg")))
        wb.log("RESULT=FAIL reason=status_code_%s rotated=%s" % (code, rotated))
        notify("WorkBuddy 签到", "状态查询失败：%s" % status_resp.get("msg"), do_notify)
        return EXIT_CREDENTIALS if code in AUTH_CODES else EXIT_FAILED

    data = status_resp.get("data") or {}
    today_checked = data.get("today_checked_in", False)
    streak = data.get("streak_days", 0)
    total = data.get("total_credits", 0)
    daily_credit = data.get("daily_credit", 0)
    wb.log("当前状态: 今日已签=%s, 连续=%s天, 总积分=%s" % (today_checked, streak, total))

    if today_checked and not force:
        wb.log("今日已签到（连续 %s 天），跳过领取" % streak)
        wb.log("RESULT=SKIP streak_days=%s total_credits=%s rotated=%s" % (streak, total, rotated))
        notify("WorkBuddy 签到", "今日已签到（连续 %s 天，共 %s 分）" % (streak, total), do_notify)
        save_status({"status": "already_signed", "streak_days": streak,
                     "total_credits": total, "rotated": rotated == "yes",
                     "ts": wb.now_iso()}, status_file)
        return EXIT_OK

    if dry_run:
        wb.log("dry-run：未签到，跳过领取")
        return EXIT_OK

    # 5. 领取
    try:
        claim = wb.http_post(wb.CHECKIN_API, {}, headers=headers)
    except urllib.error.HTTPError as e:
        wb.log("领取 HTTP 错误: %s" % e.code)
        if e.code in AUTH_CODES:
            wb.log("RESULT=CREDENTIALS_INVALID rotated=%s" % rotated)
            notify("WorkBuddy 签到", "领取失败 HTTP %s，凭证已失效" % e.code, do_notify)
            return EXIT_CREDENTIALS
        wb.log("RESULT=FAIL reason=claim_http_%s rotated=%s" % (e.code, rotated))
        notify("WorkBuddy 签到", "领取失败 HTTP %s" % e.code, do_notify)
        return EXIT_FAILED
    except Exception as e:
        wb.log("领取失败: %s" % e)
        wb.log("RESULT=FAIL reason=claim_network rotated=%s" % rotated)
        notify("WorkBuddy 签到", "领取网络异常", do_notify)
        return EXIT_FAILED

    code = claim.get("code")
    cdata = claim.get("data") or {}

    if code == CODE_OK:
        credit = cdata.get("credit", daily_credit)
        new_streak = cdata.get("streak_days", streak)
        new_total = cdata.get("total_credits", total)
        wb.log("OK 签到成功: +%s 分, 连续=%s天, 总积分=%s" % (credit, new_streak, new_total))
        wb.log("RESULT=OK credit=%s streak_days=%s total_credits=%s rotated=%s"
               % (credit, new_streak, new_total, rotated))
        notify("WorkBuddy 签到", "签到成功！+%s 积分，连续 %s 天，共 %s 分"
               % (credit, new_streak, new_total), do_notify)
        save_status({"status": "claimed", "credit": credit, "streak_days": new_streak,
                     "total_credits": new_total, "rotated": rotated == "yes",
                     "ts": wb.now_iso()}, status_file)
        return EXIT_OK
    if code == CODE_ALREADY:
        wb.log("SKIP 今日已签到（幂等），连续=%s天, 总积分=%s" % (streak, total))
        wb.log("RESULT=SKIP streak_days=%s total_credits=%s rotated=%s" % (streak, total, rotated))
        notify("WorkBuddy 签到", "今日已签到，无需重复领取", do_notify)
        save_status({"status": "already_signed", "streak_days": streak,
                     "total_credits": total, "rotated": rotated == "yes",
                     "ts": wb.now_iso()}, status_file)
        return EXIT_OK
    if code in AUTH_CODES:
        wb.log("RESULT=CREDENTIALS_INVALID msg=%s rotated=%s" % (claim.get("msg"), rotated))
        notify("WorkBuddy 签到", "凭证已失效，请重新注入", do_notify)
        save_status({"status": "credentials_invalid", "code": code,
                     "rotated": rotated == "yes", "ts": wb.now_iso()}, status_file)
        return EXIT_CREDENTIALS

    wb.log("签到失败: code=%s msg=%s" % (code, claim.get("msg")))
    wb.log("RESULT=FAIL reason=claim_code_%s rotated=%s" % (code, rotated))
    notify("WorkBuddy 签到", "签到失败：%s" % claim.get("msg"), do_notify)
    save_status({"status": "failed", "code": code, "msg": claim.get("msg"),
                 "rotated": rotated == "yes", "ts": wb.now_iso()}, status_file)
    return EXIT_FAILED


def cmd_status(status_file):
    p = Path(status_file)
    if not p.exists():
        print("尚无签到记录")
        return 0
    with open(p, "r", encoding="utf-8") as f:
        print(json.dumps(json.load(f), ensure_ascii=False, indent=2))
    return 0


def main():
    ap = argparse.ArgumentParser(description="WorkBuddy 每日签到（双令牌主动轮换 v1.3.0）")
    ap.add_argument("command", nargs="?", choices=["status", "checkin"], default="checkin")
    ap.add_argument("--config", default=None,
                    help="配置文件路径（默认按 CONFIG_PATHS 顺序自动查找）")
    ap.add_argument("--status-file", default=str(DEFAULT_STATUS_FILE))
    ap.add_argument("--refresh-policy", choices=["always", "auto", "never"],
                    default="always",
                    help="轮换策略：always=每次运行都轮换（默认，推荐定时任务）；"
                         "auto=过期前 3 天才轮换；never=纯被动续期（v1.2.0 行为）")
    ap.add_argument("--dry-run", action="store_true", help="轮换 + 查状态，不领取")
    ap.add_argument("--force", action="store_true", help="强制领取（忽略今日已签）")
    ap.add_argument("--no-notify", action="store_true", help="关闭系统通知")
    args = ap.parse_args()
    do_notify = not args.no_notify

    if args.command == "status":
        sys.exit(cmd_status(args.status_file))

    if args.dry_run:
        sys.exit(cmd_checkin(args.config, force=False, do_notify=do_notify,
                             status_file=args.status_file, policy=args.refresh_policy,
                             dry_run=True))

    sys.exit(cmd_checkin(args.config, force=args.force, do_notify=do_notify,
                         status_file=args.status_file, policy=args.refresh_policy))


if __name__ == "__main__":
    main()
