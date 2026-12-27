#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""伍朝辉 v6.1 参数化量化器（只读 · 无打分权 · 无剔除权 · 不生成 BUY）

定位：v6.0 的 wzch_ext.py 只实现了「三态标签 + 仪表盘」粗粒度逻辑；
v6.1 增补稿新增的参数（力度阈值 / 斐波那契空间 / 震仓窗口 / 双必要条件）
在本模块中变成**可执行、可复算、可自检**的函数。它与 wzch_ext.py 并列，
不修改、不 import funnel / pipeline / calibers 任何评分路径，29/29 基线不动。

底稿：docs/wzch-v61-distill-addendum.md（每条参数带原文行号溯源）

═══════════════ 四条不可协商的边界 ═══════════════
1. READ_ONLY / NO_SCORE / NO_VETO / NO_BUY 恒为 True。
2. 所有函数返回「判定 + 逐条证据」，缺字段一律返回「待核验」，绝不插补。
3. 原书未给分界的参数（如大盘/中小盘市值切分、情绪周期阈值）由调用方显式
   传入或标注为「本模块自拟读数」，不得伪装成原书条款。
4. 自检 v61_self_check() 覆盖 20 项，必须 20/20。

作者：wdj-cfo-team（v6.1 升级） ｜ 2026-12-23
"""
from __future__ import annotations

import os as _os
from typing import Any, Mapping

V61_VERSION = "v6.1"
READ_ONLY = True
NO_SCORE = True
NO_VETO = True
NO_BUY = True

_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
DISTILL_DOC = _os.path.join(_ROOT, "docs", "wzch-v61-distill-addendum.md")

# ───────────────────── 一、起涨点力度强弱（§三） ─────────────────────
# [第七讲试盘 L17-21] 强力型：涨幅与振幅均≥5%，换手 大盘≥5% / 中小盘≥10%
#                     普通型：均≥3%，换手 大盘≈3% / 中小盘≈5%
FORCE_LEVELS: dict[str, dict[str, float]] = {
    "强力型": {"pct": 5.0, "turnover_big": 5.0, "turnover_small": 10.0},
    "普通型": {"pct": 3.0, "turnover_big": 3.0, "turnover_small": 5.0},
}
# 原书未给「大盘/中小盘」市值切分 → 调用方传入 cap_cut（亿元）；
# 未传时按保守（取中小盘高阈值）处理并在结果中标注。
CAP_BAND_SOURCE = "调用方假设（原书未给市值切分）"


def classify_force(pct: float | None, turnover: float | None,
                   cap: float | None = None, cap_cut: float | None = None) -> dict[str, Any]:
    """力度分类。返回 level / checks / 证据。缺值 → 待核验。"""
    if pct is None or turnover is None:
        return {"level": "待核验", "checks": [], "missing": [k for k, v in
                (("pct", pct), ("turnover", turnover)) if v is None],
                "note": "涨幅或换手缺失，不插补"}
    band, band_src = "保守(中小盘)", "默认保守"
    if cap is not None and cap_cut is not None:
        band = "大盘" if cap >= cap_cut else "中小盘"
        band_src = CAP_BAND_SOURCE
    key = "turnover_big" if band == "大盘" else "turnover_small"
    checks: list[dict[str, Any]] = []
    level = "未达普通型"
    for name in ("强力型", "普通型"):
        thr = FORCE_LEVELS[name]
        ok_pct = pct >= thr["pct"]
        ok_tv = turnover >= thr[key]
        checks.append({"level": name, "pct": pct, "pct_thr": thr["pct"], "pct_ok": ok_pct,
                       "turnover": turnover, "turnover_thr": thr[key], "turnover_ok": ok_tv})
        if ok_pct and ok_tv and level == "未达普通型":
            level = name
    return {"level": level, "cap_band": band, "band_source": band_src,
            "checks": checks, "missing": [],
            "note": "力度只定性不预测；普通型后期震荡盘升为主，不据此建议仓位"}


# ───────────────────── 二、起涨型态判定（§十六裁定） ─────────────────────
def rise_type(ma30: float | None, ma60: float | None,
              close: float | None = None) -> dict[str, Any]:
    """主升型 / 反弹型。第一判据=MA30×MA60 线关系；股价位置仅作辅助证据。"""
    if ma30 is None or ma60 is None:
        return {"type": "待核验", "basis": "MA30/MA60 缺失", "evidence": []}
    t = "主升型" if ma30 > ma60 else "反弹型"
    ev = [f"MA30={ma30:.2f} {'>' if ma30 > ma60 else '<='} MA60={ma60:.2f}"]
    if close is not None:
        pos = "双线之上" if close >= max(ma30, ma60) else ("双线之下" if close <= min(ma30, ma60) else "双线夹缝")
        ev.append(f"收盘{close:.2f} 位于{pos}（辅助判据，不作主判）")
    return {"type": t, "basis": "线关系优先（v6.1 §16.1 裁定）", "evidence": ev}


# ───────────────────── 三、斐波那契空间测算（§四） ─────────────────────
# [第一讲定义 L44-56] 基准价=起涨当天开盘价；目标价=基准×(1+倍数)
FIB_TABLE: dict[tuple[str, str], tuple[float, ...]] = {
    ("反弹型", "普通"): (0.382,),
    ("反弹型", "强势"): (0.5, 0.618),
    ("主升型", "普通"): (0.5,),
    ("主升型", "强势"): (0.618, 1.0),
}
# 波形→口径映射 [第二讲盘口 L9-23]，供调用方选 strength
WAVE_MAP: dict[str, tuple[str, str]] = {
    "冲击波": ("反弹型", "普通"),
    "攻击型冲击波": ("反弹型", "强势"),
    "冲击型攻击波": ("主升型", "普通"),
    "攻击波": ("主升型", "强势"),
}


def fib_targets(base: float | None, rtype: str, strength: str = "普通") -> dict[str, Any]:
    """空间档位。base=起涨当天开盘价（不是收盘价、不是最低价）。"""
    if base is None or base <= 0:
        return {"error": "基准价缺失或非正，待核验", "targets": []}
    if (rtype, strength) not in FIB_TABLE:
        return {"error": f"未知组合 rtype={rtype} strength={strength}", "targets": []}
    ratios = FIB_TABLE[(rtype, strength)]
    return {"base": round(base, 2), "type": rtype, "strength": strength,
            "targets": [{"ratio": r, "price": round(base * (1 + r), 2)} for r in ratios],
            "note": "测算为空间参照，非预测、非买卖点"}


# ───────────────────── 四、伏击圈窗口（§五） ─────────────────────
SHAKE_MIN, SHAKE_MAX = 5, 8


def shake_window_ok(days: float | None) -> bool:
    return days is not None and SHAKE_MIN <= days <= SHAKE_MAX


def ambush_check(close: float | None, ma30: float | None, ma60: float | None,
                 shake_days: float | None, vr: float | None,
                 pre_vol_up: bool | None, shrink: bool | None) -> dict[str, Any]:
    """伏击圈：前期放量上涨→横盘/楔形→量能萎缩→(待)温和放量；
    震仓 5~8 天且不破 MA30/MA60。温和放量未现 → 只给 AMBUSH_READY 观察。"""
    checks = {
        "pre_vol_up": pre_vol_up,
        "shake_5_8": shake_window_ok(shake_days),
        "hold_ma30": (close >= ma30) if (close is not None and ma30 is not None) else None,
        "hold_ma60": (close >= ma60) if (close is not None and ma60 is not None) else None,
        "vol_shrink": shrink if shrink is not None else (vr < 1 if vr is not None else None),
    }
    missing = [k for k, v in checks.items() if v is None]
    failed = [k for k, v in checks.items() if v is False]
    gentle = (vr is not None and 1.0 <= vr < 2.0)
    if missing:
        tag = "待核验"
    elif failed:
        tag = "不成立"
    else:
        tag = "AMBUSH_READY"
    return {"tag": tag, "checks": checks, "missing": missing, "failed": failed,
            "gentle_volume_seen": gentle, "shake_days": shake_days,
            "note": "AMBUSH_READY=前置态观察；温和放量未现时不升级为起涨点"}


# ───────────────────── 五、三态判定（v6.1 双必要条件） ─────────────────────
SOAR_TAIL_RISK_BOARDS = 4   # 本模块自拟：连板≥4 时叠加「高潮末段」提示，不改标签
UPPER_SHADOW_ALERT = 3.0    # 本模块自拟提示线：上影线占比≥3% → 提醒复核，不改标签


def _upper_shadow(high: float | None, close: float | None) -> float | None:
    if high is None or close is None or close <= 0:
        return None
    return round((high - close) / close * 100, 2)


def tri_state_v61(row: Mapping[str, Any]) -> dict[str, Any]:
    """row 需尽量提供：close, pct, vr, ma5, ma10, ma30, ma60,
    prior_high（前方区域重要压力位）, boards, shake_days, pre_vol_up, shrink。"""
    def g(k: str) -> float | None:
        v = row.get(k)
        try:
            return None if v is None else float(v)
        except (TypeError, ValueError):
            return None

    close, pct, vr = g("close"), g("pct"), g("vr")
    vol_x = g("vol_x")   # 今日成交量/昨日成交量：一字板/秒板时量比失真，以量比补正
    ma5, ma10, ma30, ma60 = g("ma5"), g("ma10"), g("ma30"), g("ma60")
    prior_high, boards = g("prior_high"), g("boards") or 0.0

    # ① 腾飞点（主升态）：化解前方压力 + 双金叉 + 加速放量，四条硬条件
    #   「加速放量」双口径：量比≥1.5（常态）或 量/昨量≥1.5（涨停封板时量比失真）
    soar_checks = {
        "化解前方压力": (close > prior_high) if (close is not None and prior_high is not None) else None,
        "攻击线上穿操盘线(MA5>MA10)": (ma5 > ma10) if (ma5 is not None and ma10 is not None) else None,
        "生命线金叉决策线向上(MA30>MA60)": (ma30 > ma60) if (ma30 is not None and ma60 is not None) else None,
        "加速放量(涨幅≥5%且[量比≥1.5或量/昨量≥1.5])":
            (pct >= 5.0 and ((vr >= 1.5) or (vol_x >= 1.5))) if (pct is not None and (vr is not None or vol_x is not None)) else None,
    }
    soar_missing = [k for k, v in soar_checks.items() if v is None]
    soar_failed = [k for k, v in soar_checks.items() if v is False]

    # ② 起涨点（启动态）：放大量 + 当天上涨≥3% + 站稳操盘线/生命线
    launch_checks = {
        "放大量(量比≥2或量/昨量≥2)": ((vr >= 2.0) or (vol_x >= 2.0)) if (vr is not None or vol_x is not None) else None,
        "当天上涨≥3%": (pct >= 3.0) if pct is not None else None,
        "站上操盘线MA10": (close >= ma10) if (close is not None and ma10 is not None) else None,
        "站上生命线MA30": (close >= ma30) if (close is not None and ma30 is not None) else None,
    }
    launch_missing = [k for k, v in launch_checks.items() if v is None]
    launch_failed = [k for k, v in launch_checks.items() if v is False]

    rt = rise_type(ma30, ma60, close)
    shadow = _upper_shadow(g("high"), close)
    shadow_alerts = ([f"上影线 {shadow:.1f}% ≥ {UPPER_SHADOW_ALERT}%（本模块自拟提示线）：按狙击纪律避免追高，复核后再定"]
                     if (shadow is not None and shadow >= UPPER_SHADOW_ALERT) else [])

    if soar_checks and not soar_failed and not soar_missing:
        alert = []
        if boards >= SOAR_TAIL_RISK_BOARDS:
            alert.append("连板≥4：高潮末段·头部涨停陷阱警戒")
        alert += shadow_alerts
        tail = fib_targets(g("base"), rt["type"], "强势") if g("base") else None
        return {"tag": "SOAR_PHASE", "sub": "腾飞点成立", "checks": soar_checks,
                "alerts": alert, "upper_shadow_pct": shadow, "rise_type": rt, "fib": tail,
                "note": "双必要条件齐全；是否仍可参与属风控范畴，本模块不输出"}
    if not launch_failed and not launch_missing:
        return {"tag": "LAUNCH_CONFIRMED", "sub": "起涨点成立(首日)",
                "checks": launch_checks, "alerts": shadow_alerts,
                "upper_shadow_pct": shadow, "rise_type": rt,
                "fib": fib_targets(g("base"), rt["type"], "普通") if g("base") else None,
                "note": "未达腾飞点必要条件，不升级为 SOAR_PHASE"}
    amb = ambush_check(close, ma30, ma60, g("shake_days"), vr,
                       row.get("pre_vol_up"), row.get("shrink"))
    if amb["tag"] == "AMBUSH_READY":
        return {"tag": "AMBUSH_READY", "sub": "伏击圈(前置态·观察)",
                "checks": amb["checks"], "gentle_volume_seen": amb["gentle_volume_seen"],
                "rise_type": rt, "note": "观察态；需等温和放量与放量启动"}
    detail = {"soar_failed": soar_failed, "soar_missing": soar_missing,
              "launch_failed": launch_failed, "launch_missing": launch_missing,
              "ambush": amb}
    tag = "待核验" if (soar_missing or launch_missing or amb["missing"]) else "不成立"
    return {"tag": tag, "sub": "三态均不成立" if tag == "不成立" else "证据不足·待核验",
            "checks": detail, "rise_type": rt, "note": "缺字段不插补，不编造"}


# ───────────────────── 六、情绪结构读数（本模块自拟，非原书条款） ─────────────────────
def emotion_read(limit_up: int, broken: int, max_board: int,
                 board_counts: Mapping[int, int] | None = None,
                 prev_limit_up: int | None = None,
                 prev_turnover_pct: float | None = None,
                 index_pct: float | None = None) -> dict[str, Any]:
    """情绪结构与贪婪/恐惧分侧读数。

    口径声明：**阈值与打分公式为本模块自拟（operationalized）**，原书只给
    「贪婪是失败的根源」类方法论语句与情绪五阶段仓位（30/60/70/20/0%），
    此处仅把涨停/炸板/连板/晋级/溢价转成可读数字，**不参与任何评分**。
    """
    sealed = limit_up + broken
    broken_rate = round(broken / sealed * 100, 1) if sealed else None
    ladder = dict(sorted((board_counts or {}).items(), reverse=True))
    promotion_rate = None
    if prev_limit_up and prev_limit_up > 0 and ladder:
        cont = sum(v for k, v in ladder.items() if k >= 2)
        promotion_rate = round(cont / prev_limit_up * 100, 1)
    gap = []
    if max_board and ladder:
        for b in range(2, max_board):
            if b not in ladder:
                gap.append(b)
    greed = 0
    fear = 0
    if broken_rate is not None:
        if broken_rate >= 40:
            fear += 35
        elif broken_rate >= 30:
            fear += 20
            greed += 5
        elif broken_rate <= 20:
            greed += 15
    if prev_turnover_pct is not None:
        if prev_turnover_pct >= 3:
            greed += 25
        elif prev_turnover_pct >= 1:
            greed += 10
        elif prev_turnover_pct <= -2:
            fear += 25
        elif prev_turnover_pct <= 0:
            fear += 10
    if index_pct is not None:
        if index_pct <= -1.5:
            fear += 30
        elif index_pct <= -0.5:
            fear += 15
        elif index_pct >= 1.5:
            greed += 25
    if max_board and max_board >= 6 and promotion_rate and promotion_rate >= 30:
        greed += 25
    if max_board and max_board <= 2:
        fear += 15
    if limit_up and limit_up >= 80:
        greed += 20
    if limit_up and limit_up < 20:
        fear += 20
    greed, fear = min(greed, 100), min(fear, 100)
    if greed - fear >= 20:
        state = "偏贪婪"
    elif fear - greed >= 20:
        state = "偏恐惧"
    else:
        state = "中性/分歧"
    if fear >= 60 and greed <= 30:
        phase = "退潮末段（恐慌释放期）" if broken_rate and broken_rate >= 40 else "冰点修复期"
    elif greed >= 60:
        phase = "高潮/加速段"
    elif greed >= 35:
        phase = "发酵期"
    else:
        phase = "修复初期（方向未定）"
    return {"limit_up": limit_up, "broken": broken, "broken_rate": broken_rate,
            "ladder": ladder, "max_board": max_board, "gap": gap,
            "promotion_rate": promotion_rate,
            "prev_limit_up": prev_limit_up, "prev_turnover_pct": prev_turnover_pct,
            "index_pct": index_pct,
            "greed_score": greed, "fear_score": fear, "state": state, "phase": phase,
            "caliber": "本模块自拟读数（非原书条款）；仅提示，不参与评分"}


# ───────────────────── 七、自检（18 项） ─────────────────────
def v61_self_check() -> list[tuple[str, bool, str]]:
    out: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, msg: str = "") -> None:
        out.append((name, bool(ok), msg))

    add("01 四条只读边界恒为 True", READ_ONLY and NO_SCORE and NO_VETO and NO_BUY)
    add("02 增补稿存在（底稿锚定）", _os.path.isfile(DISTILL_DOC), DISTILL_DOC)
    txt = ""
    if _os.path.isfile(DISTILL_DOC):
        with open(DISTILL_DOC, "r", encoding="utf-8") as f:
            txt = f.read()
    add("03 增补稿含 0.382 档", "0.382" in txt)
    add("04 增补稿含 1.00 档", "1.00" in txt or "1.0" in txt)
    add("05 增补稿含震仓 5~8 天", "5~8" in txt)
    add("06 增补稿含换手阈值 ≥10% 与 ≥5%", "≥10%" in txt and "≥5%" in txt)
    add("07 增补稿含三态双必要条件的『完全化解』", "完全化解" in txt)
    ratios = sorted({r for rs in FIB_TABLE.values() for r in rs})
    add("08 斐波那契档位覆盖 0.382/0.5/0.618/1.0", ratios == [0.382, 0.5, 0.618, 1.0], str(ratios))
    add("09 反弹型最高 0.618、主升型含 1.0",
        max(FIB_TABLE[("反弹型", "强势")]) == 0.618 and 1.0 in FIB_TABLE[("主升型", "强势")])
    add("10 强力型阈值严于普通型", FORCE_LEVELS["强力型"]["pct"] > FORCE_LEVELS["普通型"]["pct"]
        and FORCE_LEVELS["强力型"]["turnover_small"] > FORCE_LEVELS["普通型"]["turnover_small"])
    add("11 未传 cap_cut 时保守取中小盘阈值",
        classify_force(5.0, 7.0)["level"] == "普通型" and classify_force(6.0, 11.0)["level"] == "强力型")
    add("12 缺值不插补 → 力度待核验", classify_force(None, 5.0)["level"] == "待核验")
    add("13 震仓窗口 5~8 天闭区间", (not shake_window_ok(4)) and shake_window_ok(5)
        and shake_window_ok(8) and not shake_window_ok(9))
    add("14 MA30<MA60 即使大涨也不给腾飞点",
        tri_state_v61({"close": 36.0, "pct": 13.23, "vr": 7.5, "ma5": 33.0, "ma10": 32.5,
                       "ma30": 32.92, "ma60": 33.83, "prior_high": 37.04})["tag"] != "SOAR_PHASE")
    add("15 前方压力未化解不给腾飞点",
        tri_state_v61({"close": 6.7, "pct": 9.93, "vr": 3.0, "ma5": 5.6, "ma10": 4.9,
                       "ma30": 4.1, "ma60": 4.0, "prior_high": 6.9})["tag"] != "SOAR_PHASE")
    soar = tri_state_v61({"close": 6.75, "pct": 9.93, "vr": 3.0, "ma5": 5.63, "ma10": 4.86,
                          "ma30": 4.14, "ma60": 4.00, "prior_high": 4.72, "boards": 5,
                          "base": 4.30})
    add("16 四条件齐备 → SOAR_PHASE 且触发高潮警戒",
        soar["tag"] == "SOAR_PHASE" and any("高潮末段" in a for a in soar.get("alerts", [])))
    add("17 缺字段 → 待核验（不编造）",
        tri_state_v61({"close": 10.0, "pct": 9.0})["tag"] == "待核验")
    add("18 空间测算随基准线性且严格递增",
        [t["price"] for t in fib_targets(10.0, "主升型", "强势")["targets"]] == [16.18, 20.0])
    yh = tri_state_v61({"close": 6.75, "pct": 9.93, "vr": 1.33, "vol_x": 10.26, "ma5": 5.63,
                        "ma10": 4.86, "ma30": 4.14, "ma60": 4.00, "prior_high": 4.72,
                        "boards": 5, "base": 4.30})
    add("19 一字板量比失真时以量/昨量补正（粤宏远A 实盘）",
        yh["tag"] == "SOAR_PHASE" and any("高潮末段" in a for a in yh.get("alerts", [])))
    sd = tri_state_v61({"close": 4.07, "pct": 4.36, "vr": 2.67, "vol_x": 2.99, "ma5": 3.93,
                        "ma10": 3.90, "ma30": 3.78, "ma60": 3.74, "prior_high": 4.07,
                        "high": 4.29, "base": 3.87})
    add("20 上影线≥3% 只加提示不改标签（申达股份 实盘）",
        sd["tag"] == "LAUNCH_CONFIRMED" and any("上影线" in a for a in sd.get("alerts", [])))
    return out


if __name__ == "__main__":
    res = v61_self_check()
    ok = sum(1 for _, o, _ in res if o)
    for n, o, m in res:
        print(("PASS " if o else "FAIL ") + n + (" | " + m if m and not o else ""))
    print(f"\nWZCH v6.1 参数化引擎自检 {ok}/{len(res)} all_ok={ok == len(res)}")
