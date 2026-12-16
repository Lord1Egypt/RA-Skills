#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WorkBuddy 签到+旅行统一入口 v1.1.0（报警 + 自愈并存）

双通道设计：
  主通道 = 移动（短信登录双令牌，零 PC 依赖）：checkin.py + travel.py
  辅通道 = 桌面（reward-helper 本地明文备份 token）：移动通道凭证失效时自动回退

执行顺序（互不阻断，分别汇报）：
  1. 签到（移动主通道）
  2. 旅行（移动主通道；签到失败不阻断旅行）
  3. 桌面通道检测（只读）
  4. 【自愈】若移动通道出凭证问题（退出码 2）且桌面通道可用 →
     自动调 reward-helper main.py all 用桌面备份 token 补做签到+旅行，
     并报警「移动通道凭证失效，已自动回退桌面通道完成」。

输出（stdout）：
  ALLINONE=OK / PARTIAL / FAIL / HEALED（HEALED=移动失败但桌面自愈成功）
  + CHECKIN_RESULT= / TRAVEL_RESULT= / DESKTOP_RESULT= / HEALED= 标记行
  + 末尾 JSON 汇总（不含 token）

退出码契约：
  0 = 全部成功（含幂等 SKIP）或桌面自愈成功（HEALED，仍返回 0 但报警行明示）
  1 = 部分失败（网络/接口）或全部失败
  2 = 凭证问题且桌面自愈也不可用

用法:
    python3 all-in-one.py             # 签到 + 旅行 + 桌面检测 + 按需自愈
    python3 all-in-one.py --no-travel # 只签到
    python3 all-in-one.py --no-checkin# 只旅行
    python3 all-in-one.py --json      # 仅输出 JSON 汇总
    python3 all-in-one.py --no-heal   # 禁用自愈（仅报警）
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wbcommon as wb
import checkin
import travel
import desktop_bridge

EXIT_OK = 0
EXIT_PARTIAL = 1
EXIT_CREDENTIALS = 2
EXIT_FAILED = 1


def _desktop_self_heal():
    """桌面自愈：调用 reward-helper main.py all（WB_REWARD_ALLOW_BACKUP=1）。

    只在桌面通道检测为 OK 时调用。返回 (rc, 输出摘要 dict)。
    """
    rh = desktop_bridge.find_reward_helper()
    if not rh:
        return None, {"heal": "NO_SKILL", "reason": "reward-helper 缺失，无法自愈"}
    main_py = rh / "scripts" / "main.py"
    if not main_py.exists():
        return None, {"heal": "NO_SCRIPT", "reason": "reward-helper main.py 缺失"}
    try:
        proc = subprocess.run(
            [sys.executable, str(main_py), "all"],
            capture_output=True, text=True, timeout=120,
            env={**os.environ, "WB_REWARD_ALLOW_BACKUP": "1"},
            cwd=str(rh),
        )
        out = (proc.stdout or "") + (proc.stderr or "")
        # 提取 JSON 结果行（reward-helper 输出单行 JSON）
        result = {}
        for line in out.splitlines():
            line = line.strip()
            if line.startswith("{") and line.endswith("}"):
                try:
                    result = json.loads(line)
                    break
                except json.JSONDecodeError:
                    continue
        return proc.returncode, {"heal": "OK" if proc.returncode == 0 else "FAIL",
                                 "rc": proc.returncode, "result": result}
    except subprocess.TimeoutExpired:
        return None, {"heal": "TIMEOUT", "reason": "reward-helper 执行超时（120s）"}
    except Exception as e:
        return None, {"heal": "ERROR", "reason": str(e)}


def run(do_checkin=True, do_travel=True, as_json=False, allow_heal=True):
    summary = {"checkin": None, "travel": None, "desktop": None, "heal": None}
    rc = EXIT_OK
    mobile_cred_failed = False

    if do_checkin:
        wb.log("==== 第 1 步 · 签到（移动主通道）====")
        # 复用 checkin.cmd_checkin，但捕获其 RESULT 行：直接调用并记录退出码
        crc = checkin.cmd_checkin(None, force=False, do_notify=False,
                                  status_file=checkin.DEFAULT_STATUS_FILE,
                                  policy="always", dry_run=False)
        summary["checkin"] = crc
        if crc == EXIT_CREDENTIALS:
            mobile_cred_failed = True
            rc = EXIT_CREDENTIALS
        elif crc == EXIT_FAILED:
            rc = EXIT_PARTIAL if rc == EXIT_OK else rc

    if do_travel:
        wb.log("==== 第 2 步 · 旅行（移动主通道）====")
        trc = travel.run_travel()
        summary["travel"] = trc
        if trc == EXIT_CREDENTIALS:
            mobile_cred_failed = True
            rc = EXIT_CREDENTIALS
        elif trc == EXIT_FAILED:
            rc = EXIT_PARTIAL if rc == EXIT_OK else rc

    # 第 3 步 · 桌面通道检测（仅当移动通道出凭证问题时才有诊断价值；始终跑，只读无副作用）
    wb.log("==== 第 3 步 · 桌面辅助通道检测（只读）====")
    try:
        rh = desktop_bridge.find_reward_helper()
        cfg = wb.read_runtime_config()
        backups = desktop_bridge.scan_backup_tokens(
            cfg.get("uid") or "", cfg.get("domain") or wb.DEFAULT_DOMAIN)
        if rh and backups:
            dres = {"desktop": "OK", "reward_helper": str(rh),
                    "backup_count": len(backups),
                    "latest_backup": {k: v for k, v in backups[0].items() if k != "mtime"}}
        elif rh:
            dres = {"desktop": "NO_TOKEN", "reward_helper": str(rh),
                    "reason": "无有效明文备份 token"}
        else:
            dres = {"desktop": "NO_SKILL", "reason": "reward-helper 技能缺失"}
        summary["desktop"] = dres
        wb.log("桌面通道: %s" % dres["desktop"])
    except Exception as e:
        summary["desktop"] = {"desktop": "ERROR", "reason": str(e)}
        wb.log("桌面通道检测失败: %s" % e)

    # 第 4 步 · 【自愈】移动通道凭证失效 + 桌面通道可用 → 自动回退补做
    healed = False
    if mobile_cred_failed and allow_heal and (summary["desktop"] or {}).get("desktop") == "OK":
        wb.log("==== 第 4 步 · 桌面自愈（移动通道凭证失效，自动回退）====")
        wb.log("⚠️ 报警：移动通道凭证失效，正在用桌面备份 token 自动补做签到+旅行…")
        hrc, hres = _desktop_self_heal()
        summary["heal"] = hres
        if hrc == 0:
            healed = True
            rc = EXIT_OK  # 自愈成功，整体视为成功（但报警行已明示）
            wb.log("✅ 自愈成功：桌面通道已完成签到+旅行")
        else:
            rc = EXIT_CREDENTIALS  # 自愈也失败，仍报凭证问题
            wb.log("❌ 自愈失败：%s" % (hres.get("reason") or hres.get("heal")))
    elif mobile_cred_failed and not allow_heal:
        wb.log("⚠️ 报警：移动通道凭证失效（--no-heal 已禁用自愈，请重走短信登录）")

    # 标记行（定时任务解析用）
    print("CHECKIN_RESULT=%s" % ("n/a" if not do_checkin else summary["checkin"]))
    print("TRAVEL_RESULT=%s" % ("n/a"if not do_travel else summary["travel"]))
    print("DESKTOP_RESULT=%s" % (summary["desktop"] or {}).get("desktop", "n/a"))
    print("HEALED=%s" % ("yes" if healed else "no"))
    level = "HEALED" if healed else ("OK" if rc == EXIT_OK else
                                      ("PARTIAL" if rc == EXIT_PARTIAL else "FAIL"))
    print("ALLINONE=%s" % level)
    if healed:
        print("⚠️ 注意：移动通道凭证失效，本轮由桌面通道自动补做（已报警）。"
              "请尽快重走短信登录恢复移动主通道。")

    if as_json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return rc


def main():
    ap = argparse.ArgumentParser(description="WorkBuddy 签到+旅行统一入口（双通道自愈 v1.1.0）")
    ap.add_argument("--no-travel", action="store_true", help="只签到不旅行")
    ap.add_argument("--no-checkin", action="store_true", help="只旅行不签到")
    ap.add_argument("--json", action="store_true", help="仅输出 JSON 汇总")
    ap.add_argument("--no-heal", action="store_true", help="禁用桌面自愈（仅报警）")
    args = ap.parse_args()
    sys.exit(run(do_checkin=not args.no_checkin,
                 do_travel=not args.no_travel, as_json=args.json,
                 allow_heal=not args.no_heal))


if __name__ == "__main__":
    main()