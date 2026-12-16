#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WorkBuddy 签到技能 v1.3.0 —— 一站式诊断（doctor）

存在的理由：执行者（Agent/人）拿到技能时，无法从 SKILL.md 判断当前是
「分发态（无凭证）」还是「运行态（已注入）」，也没有办法区分
「脚本丢失 / 凭证缺失 / 凭证失效 / 网络不通 / 轮换停滞」。本脚本把这些问题一次查清。

v1.3.0 新增检查：
  - 轮换新鲜度：rotated_at 超过 3 天未更新 → 说明定时任务可能没在跑，或轮换一直失败
  - 旧令牌备份：refresh_token_prev 是否存在（轮换兜底的另一把钥匙）

用法:
    python3 doctor.py            # 完整诊断（只读，不发送短信、不签到）
    python3 doctor.py --json     # JSON 输出（便于程序判断）

退出码: 0 = 健康（可签到）；1 = 需要注入凭证；2 = 环境/脚本异常
"""

import json
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wbcommon as wb

HERE = Path(__file__).resolve().parent
SKILL_DIR = HERE.parent
TIMEOUT = 15

REQUIRED_SCRIPTS = ["wbcommon.py", "checkin.py", "sms-login.py", "setup.py",
                    "doctor.py", "skill_guard.py", "daily-checkin.sh",
                    "travel.py", "desktop_bridge.py", "all-in-one.py"]

results = []


def scan_other_copies():
    """扫描同名/相似目录里的其他签到技能副本（v1.3.0 新增）。

    存在旧版只支持 PC 令牌的副本时，会话可能加载到旧技能 → 手机端签到 401。
    """
    try:
        import json as _json
        sys.path.insert(0, str(HERE))
        import skill_guard
        recs = skill_guard.scan()
        others = [r for r in recs if not r["is_current"]]
        old = [r for r in others
               if "refresh_rotate" not in r["capabilities"]
               or skill_guard.version_tuple(r["version"]) < skill_guard.MIN_SUPPORTED]
        return others, old
    except Exception as e:
        return None, str(e)


def check(name, ok, detail, fix="", warn_only=False):
    results.append({"check": name, "ok": bool(ok), "detail": detail,
                    "fix": fix, "warn_only": warn_only})
    mark = "✅" if ok else ("⚠️" if warn_only else "❌")
    print("%s %-22s %s" % (mark, name, detail))
    if not ok and fix:
        print("   → 修复: %s" % fix)


def main():
    as_json = "--json" in sys.argv

    # 1. 脚本完整性（技能目录是否被沙箱重置过）
    missing = [s for s in REQUIRED_SCRIPTS if not (HERE / s).exists()]
    check("脚本完整性", not missing,
          "%d 个必需脚本齐全" % len(REQUIRED_SCRIPTS) if not missing
          else "缺失: %s" % ", ".join(missing),
          "" if not missing else "从技能仓库重新解包技能到 ~/.codebuddy/skills/")

    # 2. 配置文件存在性
    existing = [p for p in wb.CONFIG_PATHS if p.exists()]
    check("配置文件", bool(existing),
          "%d/3 处存在" % len(existing) if existing else "三处均不存在（分发态/沙箱已重置）",
          "" if existing else "python3 scripts/sms-login.py send --phone <手机号>")

    # 3. 凭证有效性（非占位符）
    cfg = {}
    for p in existing:
        try:
            with open(p, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            if wb.is_real(cfg.get("access_token")) or wb.is_real(cfg.get("refresh_token")):
                break
        except Exception:
            continue
    has_at = wb.is_real(cfg.get("access_token"))
    has_uid = wb.is_real(cfg.get("uid"))
    check("access_token", has_at,
          "已注入（脱敏 %s****）" % cfg.get("access_token", "")[:6] if has_at
          else "缺失或仍是占位符",
          "" if has_at else "短信登录: python3 scripts/sms-login.py send --phone <手机号>")
    check("uid", has_uid, "已注入" if has_uid else "缺失",
          "" if has_uid else "uid 会在短信登录时自动从 JWT 提取，无需手工填写")
    has_rt = wb.is_real(cfg.get("refresh_token"))
    check("refresh_token", has_rt, "已保存（可自动轮换）" if has_rt
          else "缺失（到期需重走短信登录）",
          "" if has_rt else "重跑一次短信登录即可获得")

    # 4. 轮换健康度（v1.3.0 新增）
    rotated_at = (cfg.get("rotated_at") or "").strip()
    if not rotated_at:
        check("轮换新鲜度", False, "从未轮换（rotated_at 缺失）",
              "跑一次 python3 scripts/checkin.py，默认 always 策略会自动轮换",
              warn_only=True)
    else:
        try:
            dt = datetime.fromisoformat(rotated_at)
            # 时区感知比较：rotated_at 带 +08:00 时区，now 也须带时区，否则相减报错
            from datetime import timezone, timedelta
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone(timedelta(hours=8)))
            days = (datetime.now(dt.tzinfo) - dt).days
            fresh = days <= wb.ROTATE_STALE_DAYS
            check("轮换新鲜度", fresh,
                  "上次轮换 %s（%d 天前）" % (rotated_at[:16], days),
                  "" if fresh else "超过 %d 天未轮换：检查定时任务是否在跑，或手动跑一次 checkin.py"
                  % wb.ROTATE_STALE_DAYS,
                  warn_only=True)
        except Exception:
            check("轮换新鲜度", False, "rotated_at 无法解析: %s" % rotated_at,
                  "手动跑一次 checkin.py 刷新", warn_only=True)
    has_prev = wb.is_real(cfg.get("refresh_token_prev"))
    check("旧令牌备份", has_prev,
          "refresh_token_prev 已保存（轮换失败时的兜底钥匙）" if has_prev
          else "暂无（首次轮换后自动生成）",
          "", warn_only=True)

    # 5. 网络与接口可达性（不带凭证，仅探活）
    net_ok, net_detail = False, ""
    try:
        req = urllib.request.Request(
            wb.STATUS_API, data=b"{}",
            headers={"Content-Type": "application/json",
                     "X-Domain": wb.DEFAULT_DOMAIN}, method="POST")
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            net_ok, net_detail = True, "接口可达（HTTP %s）" % r.status
    except urllib.error.HTTPError as e:
        net_ok, net_detail = True, "接口可达（HTTP %s，无凭证属预期）" % e.code
    except Exception as e:
        net_ok, net_detail = False, "不可达: %s" % e
    check("网络/接口", net_ok, net_detail, "" if net_ok else "检查网络或稍后重试")

    # 6. 定时任务入口（跨平台候选：Linux 沙箱 root 目录 / macOS 用户目录 / CodeBuddy 旧路径）
    # 这一项只是"可选的独立入口"，用 WorkBuddy 自动化直接调技能目录脚本时本就不需要，
    # 因此固定为 warn_only，不参与健康判定，也不该因为平台差异判红。
    entry_candidates = [
        Path("/root/.codebuddy/checkin/daily-checkin.sh"),
        Path.home() / ".workbuddy/checkin/daily-checkin.sh",
        Path.home() / ".codebuddy/checkin/daily-checkin.sh",
    ]
    entry = next((p for p in entry_candidates if p.exists()), None)
    check("定时任务入口", entry is not None,
          str(entry) if entry else "无独立入口（用自动化直接调技能目录脚本即可，非必需）",
          "" if entry else "可选：cp scripts/daily-checkin.sh %s/"
          % (Path.home() / ".workbuddy/checkin"),
          warn_only=True)

    # 7. 旧版副本（v1.3.0 新增）：同名旧技能会让会话读到 PC 专用旧逻辑
    others, old = scan_other_copies()
    if others is None:
        check("旧版副本", True, "扫描失败（不影响签到）: %s" % old, "", warn_only=True)
    elif not others:
        check("旧版副本", True, "无其他副本，当前技能独占")
    else:
        ver_list = ", ".join("%s@%s" % (r["name"], r["version"]) for r in others)
        check("旧版副本", False, "%d 个其他副本: %s" % (len(others), ver_list),
              "python3 scripts/skill_guard.py 查看并清理；清理后新开一个对话")

    # 8. 旅行模块（v1.4.0 新增）：travel.py 存在且能 import wbcommon 旅行常量
    travel_ok = (HERE / "travel.py").exists() and hasattr(wb, "TRAVEL_STATUS_API")
    check("旅行模块", travel_ok,
          "travel.py 就绪（Buddy 派猫猫状态机）" if travel_ok
          else "travel.py 或 wbcommon 旅行常量缺失",
          "" if travel_ok else "从技能仓库重新解包", warn_only=True)

    # 9. 桌面辅助通道（v1.4.0 新增）：reward-helper 在 + 有效明文备份 token
    try:
        import desktop_bridge
        rh = desktop_bridge.find_reward_helper()
        backups = desktop_bridge.scan_backup_tokens(
            cfg.get("uid") or "", cfg.get("domain") or wb.DEFAULT_DOMAIN)
        if rh and backups:
            check("桌面辅助通道", True,
                  "reward-helper 在 + %d 份有效备份 token（最新 %s）"
                  % (len(backups), backups[0]["expires_desc"]),
                  "", warn_only=True)
        elif rh:
            check("桌面辅助通道", False, "reward-helper 在，但无有效明文备份 token",
                  "桌面端重新登录后再检；不影响移动通道", warn_only=True)
        else:
            check("桌面辅助通道", False, "reward-helper 技能缺失（不影响移动通道）",
                  "如需桌面回退：恢复 workbuddy-reward-helper 技能", warn_only=True)
    except Exception as e:
        check("桌面辅助通道", False, "检测失败: %s" % e, "", warn_only=True)

    # 10. 统一入口（v1.4.0 新增）：all-in-one.py 签到+旅行一条命令
    aio_ok = (HERE / "all-in-one.py").exists()
    check("统一入口", aio_ok,
          "all-in-one.py 就绪（签到+旅行双通道）" if aio_ok
          else "all-in-one.py 缺失",
          "" if aio_ok else "从技能仓库重新解包", warn_only=True)

    healthy = (not missing) and has_at and has_uid and net_ok
    print()
    if healthy:
        print("结论: ✅ 环境健康，可直接签到：python3 scripts/checkin.py --no-notify")
    elif not has_at and not has_rt:
        print("结论: ⚠️ 凭证未注入（分发态）。走短信登录：")
        print("         python3 scripts/sms-login.py send --phone <手机号>")
        print("         python3 scripts/sms-login.py verify --phone <手机号> --code <验证码>")
    elif has_rt and not has_at:
        print("结论: ⚠️ 仅有 refresh_token，跑一次 checkin.py 会自动轮换出 access_token")
    else:
        print("结论: ⚠️ 环境异常，请按上面的修复项逐条处理。")

    if as_json:
        print(json.dumps({"healthy": healthy, "checks": results}, ensure_ascii=False, indent=2))
    return 0 if healthy else (1 if not (has_at or has_rt) else 2)


if __name__ == "__main__":
    sys.exit(main())
