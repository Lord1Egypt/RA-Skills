#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.4 CFO 伏击层：从过闸/兜底候选池挑两只（① 涨停/连板 ② 起涨点）。

口径（唯一来源 calibers.CFO_*）：
  * 总资金 CFO_EQUITY，每只 CFO_PER_NAME；目标 +CFO_TARGET_PCT，止损 -CFO_STOP_PCT；
  * 股数按 CFO_LOT_SIZE 整手取整；目标价 = 收盘 ×1.15，止损价 = 收盘 ×0.92。

分组与门槛：
  * ① limit_up：涨幅达涨停阈值（主板 9.8% / 双创 19.8% / 北交所 29.8%，留 0.2pp 容差）；
  * ② breakout：未涨停 + MACD 金叉（tech_signal == "macd_golden"）+ 板块支撑（sector_support）。
  * 组内排序：板块领涨优先 → 额比高优先 → 综合分高优先；分数全 0 取列表首只。

数据缺失纪律：中报同比/历史分位 CLI 缺采时，候选仍可进入「交易面观察」兜底池，
但 thesis/risk 必须显式标注「基本面待财报复核」，不得视为 L3 过闸结论。
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from . import calibers as C


# ------------------------------------------------------------------ 数据类
@dataclass
class Pick:
    kind: str                       # limit_up | breakout
    code: str
    name: str
    sector: str
    close: float
    pct: float
    entry_low: float
    entry_high: float
    target: float
    stop: float
    shares: int
    notional: float
    thesis: str = ""
    risk: str = ""
    warnings: list[str] = field(default_factory=list)
    amount: Any = None
    tech_signal: str = ""
    engine_status: str = ""
    engine_score: float | None = None


@dataclass
class CfoReport:
    equity: float
    per_name: float
    target_total: float
    picks: list[Pick] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


# ------------------------------------------------------------------ 工具
def _price(c: Mapping[str, Any]) -> float:
    for k in ("price", "close", "zxj"):
        if c.get(k) is not None:
            try:
                return float(c[k])
            except (TypeError, ValueError):
                pass
    return 0.0


def _pct(c: Mapping[str, Any]) -> float:
    for k in ("pct", "zdf"):
        if c.get(k) is not None:
            try:
                return float(c[k])
            except (TypeError, ValueError):
                pass
    return 0.0


def limit_threshold(code: str) -> float:
    """按代码前缀返回涨停阈值（%）。"""
    if code.startswith("bj"):
        return C.LIMITUP_BJ
    if code[2:5] in ("300", "301") or code[2:5] == "688":
        return C.LIMITUP_CYB
    return C.LIMITUP_MAIN


def _is_limit_up(code: str, pct: float) -> bool:
    return pct >= limit_threshold(code) - C.LIMITUP_TOLERANCE


def _warnings(c: Mapping[str, Any], close: float, high: float | None) -> list[str]:
    w: list[str] = []
    turnover = c.get("turnover")
    if turnover is not None:
        try:
            if float(turnover) > C.CFO_TURNOVER_ALERT:
                w.append(f"换手 {float(turnover):.2f}% >{C.CFO_TURNOVER_ALERT:.0f}% 爆量分歧，不追高")
        except (TypeError, ValueError):
            pass
    ded = c.get("deduct_nonrecurring")
    if ded is not None:
        try:
            if float(ded) < 0:
                w.append("扣非归母为负，利润含金量需复核")
        except (TypeError, ValueError):
            pass
    if high and close > 0 and (high - close) / high > 0.05:
        w.append(f"当日上影线较长（高 {high:.2f} 收 {close:.2f}）")
    return w


def _score(c: Mapping[str, Any]) -> float:
    v = c.get("score")
    try:
        return float(v) if v is not None else 0.0
    except (TypeError, ValueError):
        return 0.0


def _engine_alive(c: Mapping[str, Any]) -> int:
    """引擎旁路标签档：1=存活(noVeto 在观察榜)，0=无标签/未覆盖，-1=被 veto。

    无 engine_* 字段时返回 0，保持旧版纯交易面排序行为（向后兼容）。
    """
    if c.get("engine_veto") is True:
        return -1
    if c.get("engine_alive") is True:
        return 1
    return 0


def _engine_score(c: Mapping[str, Any]) -> float:
    v = c.get("engine_score")
    try:
        return float(v) if v is not None else 0.0
    except (TypeError, ValueError):
        return 0.0


def _turnover_healthy(c: Mapping[str, Any]) -> int:
    """换手 >18% 记爆量分歧，排序降权（仍可入选，仅在 warnings 标注）。"""
    t = c.get("turnover")
    if t is None:
        return 1
    try:
        return 0 if float(t) > C.CFO_TURNOVER_ALERT else 1
    except (TypeError, ValueError):
        return 1


def _sort_key(c: Mapping[str, Any]) -> tuple:
    lead = 1 if c.get("sector_lead") else 0
    vr = c.get("vr")
    vr = float(vr) if vr is not None else 0.0
    # 引擎存活档优先（1 存活 > 0 无标签）；存活档内引擎总分优先，再按板块领涨/换手健康/额比/综合分
    return (_engine_alive(c), _engine_score(c), lead, _turnover_healthy(c), vr, _score(c))


def _build_pick(kind: str, c: Mapping[str, Any], per_name: float) -> Pick:
    close = _price(c)
    pct = _pct(c)
    target = round(close * (1 + C.CFO_TARGET_PCT), 2)
    stop = round(close * (1 - C.CFO_STOP_PCT), 2)
    lot = C.CFO_LOT_SIZE
    shares = int(math.floor(per_name / close / lot)) * lot if close > 0 else 0
    notional = round(shares * close, 2)
    low = c.get("low")
    low_f = round(float(low), 2) if low is not None else round(close * (1 - C.CFO_STOP_PCT), 2)
    entry_low = max(low_f, stop)   # 入场下沿不低于止损价，避免区间与止损冲突
    entry_high = close
    high = c.get("high")
    high_f = float(high) if high is not None else None
    warnings = _warnings(c, close, high_f)

    thesis = str(c.get("thesis") or "").strip()
    risk = str(c.get("risk") or "").strip()
    if not thesis:
        sector = c.get("sector", "")
        vr = c.get("vr")
        turnover = c.get("turnover")
        sig = c.get("tech_signal", "")
        parts = [f"{sector}板块"] if sector else []
        if vr is not None:
            parts.append(f"额比 {float(vr):.2f}×")
        if turnover is not None:
            parts.append(f"换手 {float(turnover):.2f}%")
        if sig == "macd_golden":
            parts.append("MACD 金叉")
        thesis = "，".join(parts) + ("，属①涨停/连板伏击。" if kind == "limit_up" else "，属②起涨点伏击。")
    if not risk:
        risk = f"破 {stop:.2f} 止损价离场；单票亏损不超过 -{C.CFO_STOP_PCT:.0%}"
    extra = [w for w in warnings if w not in risk]
    if extra:
        risk = risk + "；" + "；".join(extra)

    return Pick(
        kind=kind, code=str(c.get("code", "")), name=str(c.get("name", "")),
        sector=str(c.get("sector", "")), close=close, pct=pct,
        entry_low=entry_low, entry_high=entry_high, target=target, stop=stop,
        shares=shares, notional=notional, thesis=thesis, risk=risk,
        warnings=warnings, amount=c.get("amount"), tech_signal=str(c.get("tech_signal", "")),
        engine_status=str(c.get("engine_status") or ""), engine_score=_engine_score(c) or None,
    )


def select_picks(
    candidates: Sequence[Mapping[str, Any]],
    equity: float = C.CFO_EQUITY,
    per_name: float = C.CFO_PER_NAME,
    alive_only: bool = False,
) -> CfoReport:
    """从候选池挑两只：① 涨停/连板 ② 起涨点。每组至多 1 只。

    引擎 veto 标的（engine_veto is True）不进入 CFO 配对；引擎存活标的排序优先。
    alive_only=True 时仅引擎存活（engine_alive is True）标的入选，无存活则该组留空，
    不强行配非存活观察仓（W1 环境交叉复核口径；默认 False 保持旧版兼容）。
    """
    cands = [c for c in candidates if c.get("engine_veto") is not True]
    if alive_only:
        cands = [c for c in cands if c.get("engine_alive") is True]

    def _kind(c: Mapping[str, Any]) -> str:
        return "limit_up" if _is_limit_up(str(c.get("code", "")), _pct(c)) else "breakout"

    picks: list[Pick] = []
    notes: list[str] = []

    if alive_only:
        # W1 交叉复核口径：存活标的混合排序，取前 MAX_PICKS；无存活组不强行配对。
        pool = sorted(cands, key=_sort_key, reverse=True)[: C.CFO_MAX_PICKS]
        for c in pool:
            picks.append(_build_pick(_kind(c), c, per_name))
        if not any(_kind(c) == "breakout" for c in pool):
            notes.append("引擎存活标的中无「未涨停 + MACD 金叉 + 板块支撑」的②起涨点伏击标的，该组留空。")
        if not pool:
            notes.append("今日无引擎存活且满足 CFO 条件的观察标的，不强行配对。")
    else:
        limit_up: list[Mapping[str, Any]] = []
        breakout: list[Mapping[str, Any]] = []
        for c in cands:
            if _kind(c) == "limit_up":
                limit_up.append(c)
            elif c.get("tech_signal") == "macd_golden" and c.get("sector_support"):
                breakout.append(c)
        limit_up.sort(key=_sort_key, reverse=True)
        breakout.sort(key=_sort_key, reverse=True)
        if limit_up:
            picks.append(_build_pick("limit_up", limit_up[0], per_name))
        else:
            notes.append("今日无满足「涨停 + 板块领涨 + 放量」的①涨停/连板伏击标的。")
        if breakout:
            picks.append(_build_pick("breakout", breakout[0], per_name))
        else:
            notes.append("今日无满足「未涨停 + MACD 金叉 + 板块支撑」的②起涨点伏击标的。")

    target_total = round(equity * C.CFO_TARGET_PCT, 2)
    if not any(c.get("interim_yoy") is not None for c in cands):
        notes.append("中报同比 CLI 缺采，L3 增速红线未核验；上述标的为交易面观察仓，基本面待财报复核。")

    return CfoReport(
        equity=float(equity), per_name=float(per_name),
        target_total=target_total, picks=picks, notes=notes,
    )


def render_summary(cfo: CfoReport) -> str:
    """封面 CFO 定性一句话（无 picks 时兜底）。"""
    if not cfo.picks:
        return "今日无满足 CFO 伏击条件的过闸标的，不强行配对；交易面整体观望。"
    names = "、".join(f"{p.name}（{'涨停/连板' if p.kind == 'limit_up' else '起涨点'}）" for p in cfo.picks)
    return f"CFO 锁定 {len(cfo.picks)} 只交易面伏击——{names}；基本面增速红线待财报复核。"


if __name__ == "__main__":
    demo = [
        {"code": "sh600001", "name": "示例涨停", "sector": "测试", "pct": 10.0, "close": 10.0,
         "vr": 2.0, "turnover": 9.0, "sector_lead": True, "sector_support": True,
         "tech_signal": "macd_golden", "low": 9.5, "high": 10.0},
        {"code": "sz300002", "name": "示例起涨", "sector": "科技", "pct": 5.0, "close": 20.0,
         "vr": 1.5, "turnover": 12.0, "sector_lead": False, "sector_support": True,
         "tech_signal": "macd_golden", "low": 19.0, "high": 20.5},
    ]
    rep = select_picks(demo)
    print(render_summary(rep))
    for p in rep.picks:
        print(p.kind, p.code, p.name, p.close, p.target, p.stop, p.shares, p.notional)
