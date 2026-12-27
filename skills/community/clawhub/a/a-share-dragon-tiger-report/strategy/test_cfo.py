#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cfo_picks 自检：分组、精算、整手、止损/目标、换手告警、兜底空池、涨停阈值。"""
from __future__ import annotations

import sys
import pathlib

if __package__ in (None, ""):
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from strategy import calibers as C
from strategy import cfo_picks as CP


def _c(code, name, sector, close, pct, vr, turnover, lead=False, support=True,
       sig="macd_golden", low=None, high=None, emerging=False):
    return {"code": code, "name": name, "sector": sector, "close": close, "price": close,
            "pct": pct, "vr": vr, "turnover": turnover, "sector_lead": lead,
            "sector_support": support, "tech_signal": sig, "low": low, "high": high,
            "emerging_tech": emerging}


def main() -> int:
    n = 0
    def check(cond, msg):
        nonlocal n
        assert cond, f"FAIL {msg}"
        n += 1
        print(f"  PASS {msg}")

    # 涨停阈值
    check(CP.limit_threshold("sh600000") == C.LIMITUP_MAIN, "主板阈值 9.8")
    check(CP.limit_threshold("sz300001") == C.LIMITUP_CYB, "创业板阈值 19.8")
    check(CP.limit_threshold("sz301001") == C.LIMITUP_CYB, "301 阈值 19.8")
    check(CP.limit_threshold("sh688001") == C.LIMITUP_CYB, "科创板阈值 19.8")
    check(CP.limit_threshold("bj430001") == C.LIMITUP_BJ, "北交所阈值 29.8")

    # 分组：一只主板涨停 + 一只未涨停金叉支撑
    pool = [
        _c("sh600410", "华胜天成", "IT服务", 14.30, 10.00, 3.59, 16.32, lead=True, low=12.88),
        _c("sh603366", "日出东方", "白色家电", 13.90, 5.54, 5.52, 26.91, support=True, low=11.86, high=14.21),
        _c("sh600467", "好当家", "养殖业", 2.73, 10.08, 7.42, 18.69, lead=True, low=2.62),
        _c("sz002931", "锋龙股份", "汽车零部件", 58.10, 2.65, 4.33, 26.07, support=False),
    ]
    rep = CP.select_picks(pool)
    check(len(rep.picks) == 2, "两只伏击标的")
    lu = next(p for p in rep.picks if p.kind == "limit_up")
    bo = next(p for p in rep.picks if p.kind == "breakout")
    check(lu.code == "sh600410", "涨停组取健康放量的华胜天成（好当家爆量降权）")
    check(bo.code == "sh603366", "起涨点组取日出东方")

    # 精算
    check(abs(lu.target - round(14.30 * 1.15, 2)) < 0.011, "涨停目标价 ×1.15")
    check(abs(lu.stop - round(14.30 * 0.92, 2)) < 0.011, "涨停止损价 ×0.92")
    check(lu.shares % C.CFO_LOT_SIZE == 0, "涨停股数整手")
    check(abs(lu.notional - round(lu.shares * lu.close, 2)) < 0.011, "涨停名义=股数×收盘")
    check(abs(bo.target - round(13.90 * 1.15, 2)) < 0.011, "起涨目标价 ×1.15")
    check(abs(bo.stop - round(13.90 * 0.92, 2)) < 0.011, "起涨止损价 ×0.92")
    check(bo.shares % C.CFO_LOT_SIZE == 0, "起涨股数整手")
    check(abs(bo.notional - round(bo.shares * bo.close, 2)) < 0.011, "起涨名义=股数×收盘")

    # 入场下沿不低于止损
    check(lu.entry_low >= lu.stop, "涨停入场下沿不低于止损")
    check(bo.entry_low >= bo.stop, "起涨入场下沿不低于止损")

    # 换手告警
    check(any("18%" in w for w in bo.warnings), "日出东方换手爆量告警")
    check(not lu.warnings, "华胜天成换手健康无告警")

    # 仓位与目标
    check(rep.equity == C.CFO_EQUITY, "总资金 10 万（v4.0.3 实盘口径）")
    check(rep.per_name == C.CFO_PER_NAME, "每只 7,500（本期仓位上限平分）")
    check(abs(rep.target_total - round(C.CFO_EQUITY * C.CFO_TARGET_PCT, 2)) < 0.011, "本周目标 +15%")

    # 空池兜底
    empty = CP.select_picks([])
    check(empty.picks == [], "空池不强行配对")
    check(len(empty.notes) >= 2, "空池两组别均有提示")
    check("观望" in CP.render_summary(empty), "空池定性观望")

    # 创业板涨幅 10.89% 未达 19.8% → 归入起涨点而非涨停
    cyb = [_c("sz300058", "蓝色光标", "广告营销", 14.76, 10.89, 4.34, 22.51, support=True)]
    rep2 = CP.select_picks(cyb)
    check(rep2.picks[0].kind == "breakout", "创业板 +10.89% 未达涨停阈值归入起涨点")

    print("=" * 56)
    print(f"cfo_picks 自检：{n} 通过 / 0 失败")
    print("=" * 56)
    return 0


if __name__ == "__main__":
    sys.exit(main())
