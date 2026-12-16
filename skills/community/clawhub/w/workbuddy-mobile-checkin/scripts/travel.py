#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WorkBuddy Buddy 旅行（派猫猫）v1.0.0 —— 自 reward-helper/travel.py 吸收

相对 reward-helper 版的改造：
  - 凭证来源改为 wbcommon.read_runtime_config()（短信登录双令牌，零 PC 依赖）
  - 401 时自动用 refresh_token 轮换一次再重试（checkin.py 同款兜底），
    轮换失败才报 CREDENTIALS_INVALID
  - 状态机决策逻辑与 reward-helper/travel.py 完全一致（不重新设计）：
      arrived   → claim（领取奖励）
      idle      → daily_limit_reached=false → depart（固定咖啡馆）
                  daily_limit_reached=true  → daily_limit_reached（不派遣）
      traveling → traveling（不重复派遣）
  - 输出含 TRAVEL= 标记行，退出码契约与 checkin.py 一致

退出码契约（定时任务汇报依据）：
  0 + TRAVEL=OK   执行成功（departed/claimed 均为 OK，细节看 TRAVEL_STATUS=）
  0 + TRAVEL=SKIP 今日旅行已完成 / 猫仍在路上（幂等跳过）
  1 + TRAVEL=FAIL 网络/接口失败，稍后重试
  2 + TRAVEL=CREDENTIALS_* 凭证缺失/失效 → 引导短信登录

用法:
    python3 travel.py            # 执行一次旅行状态机
    python3 travel.py --dry-run  # 只查状态不派遣/不领取
"""

import argparse
import json
import sys
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wbcommon as wb

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_CREDENTIALS = 2

CODE_OK = 0
AUTH_CODES = (401, 403)


def _out(status, **fields):
    """统一输出：打印 TRAVEL= 标记行 + 详情 JSON（不含 token）。"""
    detail = {"task": "travel", "status": status}
    detail.update(fields)
    print("TRAVEL_STATUS=%s" % status)
    print(json.dumps(detail, ensure_ascii=False))
    return detail


def _rotate_and_retry(cfg, has_rt):
    """401 兜底：用 refresh_token 轮换一次并回写。返回 (cfg, rotated) 或 (None, rotated)。"""
    if not has_rt:
        return None, "no"
    new_cfg, why = wb.rotate_tokens(cfg)
    if not new_cfg:
        wb.log("轮换失败: %s" % why)
        return None, "no"
    wb.write_configs({k: new_cfg[k] for k in
                      ("access_token", "uid", "refresh_token", "expires_at",
                       "domain", "enterprise_id", "rotated_at") if new_cfg.get(k)})
    wb.log("401 兜底轮换成功，新令牌已回写")
    return new_cfg, "yes"


def run_travel(cfg_path=None, dry_run=False):
    """执行一次旅行状态机，返回退出码。"""
    cfg = wb.read_runtime_config(cfg_path)
    has_at = wb.is_real(cfg.get("access_token"))
    has_rt = wb.is_real(cfg.get("refresh_token"))

    if not has_at and not has_rt:
        wb.log("凭证缺失: 未找到任何有效配置（已查找 %s）" % [str(p) for p in wb.CONFIG_PATHS])
        wb.log("TRAVEL=CREDENTIALS_MISSING")
        _out("failed", reason="凭证缺失，请先短信登录")
        return EXIT_CREDENTIALS

    if cfg.get("_source"):
        wb.log("配置来源: %s" % cfg["_source"])

    # 有 refresh_token 时先主动轮换一次（与 checkin.py 的 always 策略一致，链条每天走一遍）
    rotated = "no"
    if has_rt:
        new_cfg, why = wb.rotate_tokens(cfg)
        if new_cfg:
            cfg = new_cfg
            has_at = True
            rotated = "yes"
            wb.write_configs({k: cfg[k] for k in
                              ("access_token", "uid", "refresh_token", "expires_at",
                               "domain", "enterprise_id", "rotated_at") if cfg.get(k)})
            wb.log("双令牌轮换成功（新令牌已回写）")
        else:
            wb.log("轮换失败: %s（继续用现有 access_token）" % why)

    headers = wb.build_travel_headers(cfg, cfg.get("access_token", ""))

    # 1. 查询旅行状态
    try:
        st = wb.http_get(wb.TRAVEL_STATUS_API, headers=headers)
    except urllib.error.HTTPError as e:
        wb.log("状态查询 HTTP 错误: %s" % e.code)
        if e.code in AUTH_CODES:
            new_cfg, rotated = _rotate_and_retry(cfg, has_rt)
            if not new_cfg:
                wb.log("TRAVEL=CREDENTIALS_INVALID")
                _out("failed", reason="令牌已失效（401），轮换也未成功，请重走短信登录")
                return EXIT_CREDENTIALS
            cfg = new_cfg
            headers = wb.build_travel_headers(cfg, cfg["access_token"])
            try:
                st = wb.http_get(wb.TRAVEL_STATUS_API, headers=headers)
            except Exception as e2:
                wb.log("轮换后重试仍失败: %s" % e2)
                wb.log("TRAVEL=FAIL reason=status_retry rotated=%s" % rotated)
                _out("failed", reason="轮换后查询仍失败：%s" % e2)
                return EXIT_FAILED
        else:
            wb.log("TRAVEL=FAIL reason=status_http_%s rotated=%s" % (e.code, rotated))
            _out("failed", reason="状态查询 HTTP %s" % e.code)
            return EXIT_FAILED
    except Exception as e:
        wb.log("状态查询失败: %s" % e)
        wb.log("TRAVEL=FAIL reason=status_network rotated=%s" % rotated)
        _out("failed", reason="查询旅行状态失败（网络异常）：%s" % e)
        return EXIT_FAILED

    if st.get("code") != CODE_OK:
        wb.log("TRAVEL=FAIL reason=status_code_%s rotated=%s" % (st.get("code"), rotated))
        _out("failed", reason="状态接口业务错误：code=%s msg=%s" % (st.get("code"), st.get("msg")))
        return EXIT_CREDENTIALS if st.get("code") in AUTH_CODES else EXIT_FAILED

    d = st.get("data") or {}
    state = d.get("state")
    daily_limit = bool(d.get("daily_limit_reached"))
    arrive_at = d.get("arrive_at")
    wb.log("旅行状态: state=%s daily_limit=%s arrive_at=%s" % (state, daily_limit, arrive_at))

    if dry_run:
        wb.log("dry-run：只查状态，不派遣/不领取")
        _out("dry_run", state=state, daily_limit_reached=daily_limit, arrive_at=arrive_at)
        return EXIT_OK

    # 2. 状态机（与 reward-helper/travel.py 决策一致）
    if state == "arrived":
        try:
            c = wb.http_post(wb.TRAVEL_CLAIM_API, {}, headers=headers)
        except urllib.error.HTTPError as e:
            if e.code in AUTH_CODES:
                new_cfg, rotated = _rotate_and_retry(cfg, has_rt)
                if not new_cfg:
                    wb.log("TRAVEL=CREDENTIALS_INVALID")
                    _out("failed", reason="claim 401 且轮换失败，请重走短信登录")
                    return EXIT_CREDENTIALS
                cfg = new_cfg
                headers = wb.build_travel_headers(cfg, cfg["access_token"])
                try:
                    c = wb.http_post(wb.TRAVEL_CLAIM_API, {}, headers=headers)
                except Exception as e2:
                    wb.log("TRAVEL=FAIL reason=claim_retry rotated=%s" % rotated)
                    _out("failed", reason="claim 轮换后重试仍失败：%s" % e2)
                    return EXIT_FAILED
            else:
                wb.log("TRAVEL=FAIL reason=claim_http_%s rotated=%s" % (e.code, rotated))
                _out("failed", reason="claim 失败（HTTP %s）" % e.code)
                return EXIT_FAILED
        except Exception as e:
            wb.log("TRAVEL=FAIL reason=claim_network rotated=%s" % rotated)
            _out("failed", reason="claim 失败（网络异常）：%s" % e)
            return EXIT_FAILED
        if c.get("code") != CODE_OK:
            wb.log("TRAVEL=FAIL reason=claim_code_%s rotated=%s" % (c.get("code"), rotated))
            _out("failed", reason="claim 业务错误：code=%s msg=%s" % (c.get("code"), c.get("msg")))
            return EXIT_FAILED
        cd = c.get("data") or {}
        wb.log("TRAVEL=OK rotated=%s" % rotated)
        _out("claimed", reward_credit=cd.get("reward_credit"),
             record_id=cd.get("record_id"))
        return EXIT_OK

    if state == "idle":
        if daily_limit:
            wb.log("TRAVEL=SKIP reason=daily_limit rotated=%s" % rotated)
            _out("daily_limit_reached", message="今日旅行次数已完成")
            return EXIT_OK
        try:
            dp = wb.http_post(wb.TRAVEL_DEPART_API,
                              {"location_id": wb.TRAVEL_LOCATION_ID}, headers=headers)
        except urllib.error.HTTPError as e:
            if e.code in AUTH_CODES:
                new_cfg, rotated = _rotate_and_retry(cfg, has_rt)
                if not new_cfg:
                    wb.log("TRAVEL=CREDENTIALS_INVALID")
                    _out("failed", reason="depart 401 且轮换失败，请重走短信登录")
                    return EXIT_CREDENTIALS
                cfg = new_cfg
                headers = wb.build_travel_headers(cfg, cfg["access_token"])
                try:
                    dp = wb.http_post(wb.TRAVEL_DEPART_API,
                                      {"location_id": wb.TRAVEL_LOCATION_ID}, headers=headers)
                except Exception as e2:
                    wb.log("TRAVEL=FAIL reason=depart_retry rotated=%s" % rotated)
                    _out("failed", reason="depart 轮换后重试仍失败：%s" % e2)
                    return EXIT_FAILED
            else:
                wb.log("TRAVEL=FAIL reason=depart_http_%s rotated=%s" % (e.code, rotated))
                _out("failed", reason="depart 失败（HTTP %s）" % e.code)
                return EXIT_FAILED
        except Exception as e:
            wb.log("TRAVEL=FAIL reason=depart_network rotated=%s" % rotated)
            _out("failed", reason="depart 失败（网络异常）：%s" % e)
            return EXIT_FAILED
        if dp.get("code") != CODE_OK:
            wb.log("TRAVEL=FAIL reason=depart_code_%s rotated=%s" % (dp.get("code"), rotated))
            _out("failed", reason="depart 业务错误：code=%s msg=%s" % (dp.get("code"), dp.get("msg")))
            return EXIT_FAILED
        dd = dp.get("data") or {}
        loc = dd.get("location") or {}
        wb.log("TRAVEL=OK rotated=%s" % rotated)
        _out("departed", record_id=dd.get("record_id"),
             location=loc.get("name"), arrive_at=dd.get("arrive_at"))
        return EXIT_OK

    if state == "traveling":
        wb.log("TRAVEL=SKIP reason=traveling rotated=%s" % rotated)
        _out("traveling", arrive_at=arrive_at)
        return EXIT_OK

    wb.log("TRAVEL=FAIL reason=unknown_state rotated=%s" % rotated)
    _out("failed", reason="未知旅行状态：state=%s" % state)
    return EXIT_FAILED


def main():
    ap = argparse.ArgumentParser(description="WorkBuddy Buddy 旅行（派猫猫）v1.0.0")
    ap.add_argument("--config", default=None, help="配置文件路径")
    ap.add_argument("--dry-run", action="store_true", help="只查状态不派遣/不领取")
    args = ap.parse_args()
    sys.exit(run_travel(cfg_path=args.config, dry_run=args.dry_run))


if __name__ == "__main__":
    main()