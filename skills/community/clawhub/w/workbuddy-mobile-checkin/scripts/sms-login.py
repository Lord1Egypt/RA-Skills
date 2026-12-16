#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WorkBuddy 短信验证码登录 v1.3.0 —— 换取 accessToken + refreshToken（移动优先，零依赖）

v1.2.0 的首选凭证方案：手机端 3 步完成，不需要 PC。
v1.3.0 变化：配置读写与轮换逻辑收敛到 wbcommon；verify 成功即视为链条起点，
记录 rotated_at；refresh 复用 wbcommon.rotate_tokens（X-Domain 兜底 + 旧令牌备份）。

接口:
  发验证码  POST https://www.workbuddy.cn/v2/plugin/login/send-sms  {"phone":"..."}
  换令牌    POST https://www.workbuddy.cn/v2/plugin/login/token
            {"login_method":"phone","phone":"...","sms_code":"..."}
  续期      POST https://copilot.tencent.com/v2/plugin/auth/token/refresh
            headers X-Refresh-Token + X-Auth-Refresh-Source: plugin + X-Domain

用法:
    python3 sms-login.py send --phone 13xxxxxxxxx
    python3 sms-login.py verify --phone 13xxxxxxxxx --code 123456
    python3 sms-login.py refresh
    python3 sms-login.py status
"""

import argparse
import sys
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wbcommon as wb


def cmd_send(phone):
    if not phone or not phone.strip().isdigit() or len(phone.strip()) != 11:
        wb.log("手机号格式不正确（应为 11 位数字）")
        return 1
    phone = phone.strip()
    wb.log("正在向 %s****%s 发送验证码..." % (phone[:3], phone[-4:]))
    try:
        r = wb.http_post(wb.SEND_SMS_API, {"phone": phone})
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", "ignore")[:200]
        except Exception:
            pass
        wb.log("发送失败 HTTP %s: %s" % (e.code, body))
        return 1
    except Exception as e:
        wb.log("发送失败: %s" % e)
        return 1
    if r.get("code") in (0, 200):
        wb.log("验证码已发送，有效期约 5 分钟。收到后执行：")
        wb.log("  python3 sms-login.py verify --phone %s --code <6位验证码>" % phone)
        return 0
    wb.log("发送失败: code=%s msg=%s" % (r.get("code"), r.get("msg")))
    return 1


def cmd_verify(phone, code):
    phone = (phone or "").strip()
    code = (code or "").strip()
    if not (phone.isdigit() and len(phone) == 11):
        wb.log("手机号格式不正确")
        return 1
    if not (code.isdigit() and len(code) == 6):
        wb.log("验证码应为 6 位数字")
        return 1
    try:
        r = wb.http_post(wb.TOKEN_API,
                         {"login_method": "phone", "phone": phone, "sms_code": code})
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", "ignore")[:200]
        except Exception:
            pass
        wb.log("验证失败 HTTP %s: %s" % (e.code, body))
        return 2
    except Exception as e:
        wb.log("验证失败: %s" % e)
        return 1
    if r.get("code") not in (0, 200):
        wb.log("验证失败: code=%s msg=%s" % (r.get("code"), r.get("msg")))
        return 2
    at = wb.deep_find(r, wb.TOKEN_KEYS)
    rt = wb.deep_find(r, wb.RT_KEYS)
    exp = wb.norm_expires(wb.deep_find_int(r, wb.EXP_KEYS))
    uid = wb.deep_find(r, wb.UID_KEYS) or (wb.jwt_sub(at) if at else None)
    if not at:
        wb.log("响应中未找到 accessToken: %s" % str(r)[:300])
        return 1
    cfg = {"access_token": at, "uid": uid or "", "domain": wb.DEFAULT_DOMAIN,
           "enterprise_id": wb.deep_find(r, wb.ENT_KEYS) or "",
           "expires_at": exp, "rotated_at": wb.now_iso()}
    if rt:
        cfg["refresh_token"] = rt
    written = wb.write_configs(cfg)
    wb.log("登录成功，凭证已写入 %d 处:" % len(written))
    for w in written:
        wb.log("  - %s" % w)
    wb.log("token=%s  uid=%s" % (wb.mask(at), wb.mask(uid or "", 6)))
    wb.log("有效期: %s" % wb.describe_exp(exp))
    wb.log("refreshToken: %s" % ("已保存，之后可全自动轮换" if rt
                                else "接口未返回（到期需重走短信登录）"))
    return 0


def cmd_refresh():
    cfg = wb.read_runtime_config()
    if not wb.is_real(cfg.get("refresh_token")) and not wb.is_real(cfg.get("refresh_token_prev")):
        wb.log("未找到 refresh_token，需要走一次短信登录")
        return 2
    new_cfg, why = wb.rotate_tokens(cfg)
    if not new_cfg:
        wb.log("续期失败: %s" % why)
        return 2 if "401" in why or "403" in why else 1
    wb.write_configs({k: new_cfg[k] for k in
                      ("access_token", "uid", "refresh_token", "expires_at",
                       "domain", "enterprise_id", "rotated_at") if new_cfg.get(k)})
    wb.log("续期成功，新 token=%s 有效期 %s" % (wb.mask(new_cfg["access_token"]),
                                              wb.describe_exp(new_cfg.get("expires_at", 0))))
    return 0


def cmd_status():
    for p in wb.CONFIG_PATHS:
        c = wb.load_cfg(p)
        at = c.get("access_token", "")
        ok = wb.is_real(at)
        print("%-52s %s" % (str(p), "已注入" if ok else "未注入"))
        if ok:
            print("    token=%s uid=%s 有效期=%s RT=%s 上次轮换=%s"
                  % (wb.mask(at), wb.mask(c.get("uid", ""), 6),
                     wb.describe_exp(c.get("expires_at", 0)),
                     "有" if wb.is_real(c.get("refresh_token")) else "无",
                     c.get("rotated_at") or "从未"))
    return 0


def main():
    ap = argparse.ArgumentParser(description="WorkBuddy 短信验证码登录（移动优先）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("send", help="发送短信验证码")
    s.add_argument("--phone", required=True)
    v = sub.add_parser("verify", help="用验证码换令牌")
    v.add_argument("--phone", required=True)
    v.add_argument("--code", required=True)
    sub.add_parser("refresh", help="用 refreshToken 续期（双令牌轮换）")
    sub.add_parser("status", help="查看凭证状态")
    args = ap.parse_args()

    if args.cmd == "send":
        sys.exit(cmd_send(args.phone))
    if args.cmd == "verify":
        sys.exit(cmd_verify(args.phone, args.code))
    if args.cmd == "refresh":
        sys.exit(cmd_refresh())
    if args.cmd == "status":
        sys.exit(cmd_status())


if __name__ == "__main__":
    main()
