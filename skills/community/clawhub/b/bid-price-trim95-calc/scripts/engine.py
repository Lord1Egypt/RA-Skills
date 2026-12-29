#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
国央企招投标异税率转不含税 + 去极值×95%精确6位小数算分 + 异常低价50%三法预警测算器
Derived from L3 blueprints BP-36321-01 / BP-36321-04 & L1 atoms D36321-C1-26/27 & D36321-C2-02/27.

纯 Python 标准库（decimal.Decimal + ROUND_HALF_UP），杜绝浮点精度漂移。
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, getcontext
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

SCHEMA_VERSION = "1.0.0"

# 提高中间运算精度，仅在最终展示/规则规定位处按 ROUND_HALF_UP 舍入
getcontext().prec = 28

Q6 = Decimal("0.000001")
Q4 = Decimal("0.0001")
Q2 = Decimal("0.01")


def _d(val: object, field_name: str = "value") -> Decimal:
    if isinstance(val, Decimal):
        return val
    try:
        return Decimal(str(val).strip())
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"字段 '{field_name}' 无法解析为精确十进制数: {val!r}") from exc


def r6(x: Decimal) -> Decimal:
    return x.quantize(Q6, rounding=ROUND_HALF_UP)


def r4(x: Decimal) -> Decimal:
    return x.quantize(Q4, rounding=ROUND_HALF_UP)


def r2(x: Decimal) -> Decimal:
    return x.quantize(Q2, rounding=ROUND_HALF_UP)


# ==============================================================================
# 1. 配置与输入模型
# ==============================================================================

@dataclass
class ScoringRule:
    factor: Decimal = Decimal("0.95")            # 评标基准价系数（默认 95%）
    base_score: Decimal = Decimal("35")          # 基准分（默认 35 分）
    up_deduct_per_pct: Decimal = Decimal("0.5")  # 高于基准价每 1% 扣分
    down_bonus_per_pct: Decimal = Decimal("0.5") # 低于基准价每 1% 加分（负数则为扣分）
    min_score: Decimal = Decimal("30")           # 最低得分下限
    max_score: Decimal = Decimal("40")           # 满分上限
    benchmark_decimals: int = 6                  # 基准价保留小数位（默认 6）
    score_decimals: int = 2                      # 得分保留小数位（默认 2）
    abnormal_low_ratio: Decimal = Decimal("0.50")            # 方法一/二异常低价比例（默认 50%）
    second_low_alert_ratio: Decimal = Decimal("0.80")        # 方法三对比次低价偏离提醒比例（默认 80%）
    second_low_hard_ratio: Decimal = Decimal("0.50")         # 方法三硬预警比例（低于次低价 50%）


@dataclass
class BidderQuote:
    bidder: str
    tax_inclusive: Decimal
    tax_rate: Decimal
    valid: bool = True
    ex_tax: Decimal = Decimal("0")
    vat_amount: Decimal = Decimal("0")


# ==============================================================================
# 2. 核心确定性算子
# ==============================================================================

def trim_count_for_n(n: int) -> int:
    """N>10 去 2 高 2 低；5<N<=10 去 1 高 1 低；N<=5 全部保留。"""
    if n > 10:
        return 2
    if n > 5:
        return 1
    return 0


def convert_to_ex_tax(tax_inclusive: Decimal, tax_rate: Decimal) -> Tuple[Decimal, Decimal]:
    """不含税 = 含税 / (1 + 税率)；返回高精度中间值 (ex_tax, vat_amount)。"""
    if tax_rate < 0:
        raise ValueError(f"税率不能为负数: {tax_rate}")
    denom = Decimal("1") + tax_rate
    ex_tax = tax_inclusive / denom
    vat = tax_inclusive - ex_tax
    return ex_tax, vat


def recalculate_vat_change(
    original_inclusive: object,
    old_tax_rate: object,
    new_tax_rate: object,
    *,
    locked_ex_tax: Optional[object] = None,
) -> Dict[str, str]:
    """
    增值税率调整结算重算（D36321-C2-02）：
    保持不含税金额不变，按新开票税率重算含税金额与税额差。
    """
    orig_inc = _d(original_inclusive, "original_inclusive")
    old_r = _d(old_tax_rate, "old_tax_rate")
    new_r = _d(new_tax_rate, "new_tax_rate")

    if locked_ex_tax is not None:
        base_ex = _d(locked_ex_tax, "locked_ex_tax")
    else:
        base_ex = r6(orig_inc / (Decimal("1") + old_r))

    old_vat = orig_inc - base_ex
    new_inc_exact = base_ex * (Decimal("1") + new_r)
    new_inc_2 = r2(new_inc_exact)
    new_vat_2 = r2(new_inc_2 - base_ex)
    delta_2 = r2(new_inc_2 - orig_inc)

    return {
        "original_inclusive": str(r2(orig_inc)),
        "old_tax_rate": str(old_r),
        "new_tax_rate": str(new_r),
        "locked_ex_tax_6d": str(r6(base_ex)),
        "locked_ex_tax_2d": str(r2(base_ex)),
        "old_vat_2d": str(r2(old_vat)),
        "new_inclusive_6d": str(r6(new_inc_exact)),
        "new_inclusive_2d": str(new_inc_2),
        "new_vat_2d": str(new_vat_2),
        "delta_inclusive_2d": str(delta_2),
        "rule": "保持不含税金额锁定不变，按开票时调整后增值税税率重算含税价款。",
    }


def scale_subitems_to_final_total(
    subitems: Sequence[Dict[str, object]],
    final_total: object,
) -> Dict[str, object]:
    """
    多轮谈判最终总价等比反算分项单价与金额（D36321-C2-27）：
    - ratio = final_total / initial_total
    - 分项金额按 ROUND_HALF_UP 保留 2 位小数
    - 尾差（分）自动归集到金额最大项，确保合计数严格等于 final_total
    """
    target = r2(_d(final_total, "final_total"))
    if not subitems:
        raise ValueError("subitems 不能为空")

    parsed = []
    initial_total = Decimal("0")
    for idx, it in enumerate(subitems):
        qty = _d(it.get("qty", 1), f"subitems[{idx}].qty")
        if "amount" in it and it["amount"] is not None:
            amt = r2(_d(it["amount"], f"subitems[{idx}].amount"))
            unit_p = _d(it["unit_price"], f"subitems[{idx}].unit_price") if "unit_price" in it else (amt / qty if qty != 0 else Decimal("0"))
        else:
            unit_p = _d(it["unit_price"], f"subitems[{idx}].unit_price")
            amt = r2(unit_p * qty)
        parsed.append({"name": str(it.get("name", f"分项{idx+1}")), "qty": qty, "orig_unit_price": unit_p, "orig_amount": amt})
        initial_total += amt

    if initial_total <= 0:
        raise ValueError(f"初始分项合计必须大于 0，当前为 {initial_total}")

    ratio = target / initial_total
    scaled = []
    running = Decimal("0")
    max_idx = 0
    max_amt = Decimal("-1")
    for idx, p in enumerate(parsed):
        new_amt = r2(p["orig_amount"] * ratio)
        if new_amt > max_amt:
            max_amt = new_amt
            max_idx = idx
        running += new_amt
        new_unit = r6(new_amt / p["qty"]) if p["qty"] != 0 else Decimal("0")
        scaled.append({
            "name": p["name"],
            "qty": str(p["qty"]),
            "orig_unit_price": str(r2(p["orig_unit_price"])),
            "orig_amount": str(p["orig_amount"]),
            "new_amount": new_amt,
            "new_unit_price_6d": str(new_unit),
            "rounding_adjusted": "0.00",
        })

    residue = r2(target - running)
    if residue != Decimal("0"):
        adj_item = scaled[max_idx]
        adj_item["new_amount"] = r2(adj_item["new_amount"] + residue)
        qty_d = parsed[max_idx]["qty"]
        adj_item["new_unit_price_6d"] = str(r6(adj_item["new_amount"] / qty_d)) if qty_d != 0 else "0"
        adj_item["rounding_adjusted"] = str(residue)

    out_items = []
    for s in scaled:
        out_items.append({**s, "new_amount": str(s["new_amount"])})

    return {
        "initial_total": str(r2(initial_total)),
        "final_total": str(target),
        "scale_ratio_6d": str(r6(ratio)),
        "rounding_residue": str(residue),
        "adjusted_item": scaled[max_idx]["name"] if residue != Decimal("0") else None,
        "items": out_items,
    }


def _score_for_deviation(dev_pct: Decimal, rule: ScoringRule) -> Decimal:
    """线性直接插入法算分（不截断中间小数，最终按 score_decimals ROUND_HALF_UP）。"""
    if dev_pct >= 0:
        raw = rule.base_score - dev_pct * rule.up_deduct_per_pct
    else:
        raw = rule.base_score + abs(dev_pct) * rule.down_bonus_per_pct
    if raw < rule.min_score:
        raw = rule.min_score
    if raw > rule.max_score:
        raw = rule.max_score
    q = Decimal("1").scaleb(-rule.score_decimals)
    return raw.quantize(q, rounding=ROUND_HALF_UP)


def evaluate_bid_quotes(
    quotes_raw: Sequence[Dict[str, object]],
    *,
    control_price: Optional[object] = None,
    control_price_is_ex_tax: bool = True,
    control_tax_rate: Optional[object] = None,
    rule: Optional[ScoringRule] = None,
    force_ex_tax: Optional[bool] = None,
) -> Dict[str, object]:
    """
    核心评标算分与异常低价三法测算。
    """
    cfg = rule or ScoringRule()
    if not quotes_raw:
        raise ValueError("quotes 不能为空")

    bidders: List[BidderQuote] = []
    for idx, row in enumerate(quotes_raw):
        name = str(row.get("bidder", f"供应商{idx+1}"))
        inc = _d(row["tax_inclusive"], f"quotes[{idx}].tax_inclusive")
        tr = _d(row.get("tax_rate", "0.06"), f"quotes[{idx}].tax_rate")
        valid = bool(row.get("valid", True))
        ex, vat = convert_to_ex_tax(inc, tr)
        bidders.append(BidderQuote(bidder=name, tax_inclusive=inc, tax_rate=tr, valid=valid, ex_tax=ex, vat_amount=vat))

    valid_bidders = [b for b in bidders if b.valid]
    if not valid_bidders:
        raise ValueError("有效投标人数量为 0，无法计算评标基准价")

    unique_rates = sorted({b.tax_rate for b in valid_bidders})
    mixed_tax = len(unique_rates) > 1
    use_ex_tax = mixed_tax if force_ex_tax is None else force_ex_tax

    eval_basis = "不含税评标价" if use_ex_tax else "含税评标价"
    basis_reason = (
        f"检测到异税率（{', '.join(str(r) for r in unique_rates)}），按规自动折算不含税价同口径比较。"
        if mixed_tax else
        f"所有有效投标人税率一致（{unique_rates[0]}），当前按{'不含税' if use_ex_tax else '含税'}口径评审（双方结果均已输出）。"
    )

    # 排序（按评标价升序，保留姓名用于追踪被剔除极值）
    paired = sorted(
        [(b.bidder, b.ex_tax if use_ex_tax else b.tax_inclusive) for b in valid_bidders],
        key=lambda x: (x[1], x[0]),
    )
    n_valid = len(paired)
    k = trim_count_for_n(n_valid)
    dropped_low = paired[:k] if k > 0 else []
    dropped_high = paired[-k:] if k > 0 else []
    kept = paired[k: n_valid - k] if k > 0 else paired

    q_bench = Decimal("1").scaleb(-cfg.benchmark_decimals)
    trimmed_mean_exact = sum((p for _, p in kept), Decimal("0")) / Decimal(len(kept))
    trimmed_mean_6 = trimmed_mean_exact.quantize(q_bench, rounding=ROUND_HALF_UP)

    # 基准价：trimmed_mean × factor（默认 0.95），精确至 6 位小数
    benchmark_exact = trimmed_mean_exact * cfg.factor
    benchmark_6 = benchmark_exact.quantize(q_bench, rounding=ROUND_HALF_UP)

    # 异常低价三法安全线
    m1_line_exact = trimmed_mean_exact * cfg.abnormal_low_ratio
    m1_line_6 = m1_line_exact.quantize(q_bench, rounding=ROUND_HALF_UP)

    m2_line_6: Optional[Decimal] = None
    ctrl_eval_6: Optional[Decimal] = None
    if control_price is not None:
        cp_d = _d(control_price, "control_price")
        if use_ex_tax and not control_price_is_ex_tax:
            ctr_r = _d(control_tax_rate, "control_tax_rate") if control_tax_rate is not None else unique_rates[0]
            cp_eval = cp_d / (Decimal("1") + ctr_r)
        elif (not use_ex_tax) and control_price_is_ex_tax and control_tax_rate is not None:
            cp_eval = cp_d * (Decimal("1") + _d(control_tax_rate, "control_tax_rate"))
        else:
            cp_eval = cp_d
        ctrl_eval_6 = cp_eval.quantize(q_bench, rounding=ROUND_HALF_UP)
        m2_line_6 = (cp_eval * cfg.abnormal_low_ratio).quantize(q_bench, rounding=ROUND_HALF_UP)

    # 方法三：次低价对比
    second_lowest: Optional[Tuple[str, Decimal]] = paired[1] if n_valid >= 2 else None
    m3_hard_line_6: Optional[Decimal] = (
        (second_lowest[1] * cfg.second_low_hard_ratio).quantize(q_bench, rounding=ROUND_HALF_UP)
        if second_lowest else None
    )
    m3_alert_line_6: Optional[Decimal] = (
        (second_lowest[1] * cfg.second_low_alert_ratio).quantize(q_bench, rounding=ROUND_HALF_UP)
        if second_lowest else None
    )

    # 最优报价区间（默认规则下低 10% 即得 40 分满分）
    if cfg.down_bonus_per_pct > 0:
        needed_drop_pct = (cfg.max_score - cfg.base_score) / cfg.down_bonus_per_pct
        optimal_price_6 = (benchmark_6 * (Decimal("1") - needed_drop_pct / Decimal("100"))).quantize(q_bench, rounding=ROUND_HALF_UP)
    else:
        needed_drop_pct = Decimal("0")
        optimal_price_6 = benchmark_6

    # 逐家算分与异常低价检查
    detail_rows = []
    abnormal_alerts = []
    for b in bidders:
        eval_p = b.ex_tax if use_ex_tax else b.tax_inclusive
        eval_p_6 = eval_p.quantize(q_bench, rounding=ROUND_HALF_UP)
        if not b.valid:
            detail_rows.append({
                "bidder": b.bidder,
                "valid": False,
                "tax_inclusive": str(r2(b.tax_inclusive)),
                "tax_rate": str(b.tax_rate),
                "ex_tax_6d": str(r6(b.ex_tax)),
                "vat_2d": str(r2(b.vat_amount)),
                "eval_price_6d": str(eval_p_6),
                "trim_status": "无效标",
                "deviation_pct": None,
                "score": None,
                "abnormal_flags": [],
            })
            continue

        # 精确采用 benchmark_6 参与偏差计算，与纸面/Excel 手算 6 位基准价口径完全一致
        dev_pct_exact = (eval_p - benchmark_6) / benchmark_6 * Decimal("100")
        dev_pct_4 = r4(dev_pct_exact)
        score = _score_for_deviation(dev_pct_exact, cfg)

        if any(name == b.bidder and val == eval_p for name, val in dropped_low):
            trim_status = "剔除(极低)"
        elif any(name == b.bidder and val == eval_p for name, val in dropped_high):
            trim_status = "剔除(极高)"
        else:
            trim_status = "计入均值"

        flags = []
        if eval_p < m1_line_6:
            flags.append(f"触发方法一(低于去极值均值50%线 {m1_line_6})")
        if m2_line_6 is not None and eval_p < m2_line_6:
            flags.append(f"触发方法二(低于最高限价50%线 {m2_line_6})")
        if second_lowest and b.bidder == paired[0][0]:
            if m3_hard_line_6 is not None and eval_p < m3_hard_line_6:
                flags.append(f"触发方法三硬预警(低于次低价50%线 {m3_hard_line_6})")
            elif m3_alert_line_6 is not None and eval_p < m3_alert_line_6:
                gap = r4((Decimal("1") - eval_p / second_lowest[1]) * Decimal("100"))
                flags.append(f"触发方法三提醒(较次低价 {second_lowest[0]} 低 {gap}%，需防谈判小组质询)")

        if flags:
            abnormal_alerts.append({
                "bidder": b.bidder,
                "eval_price_6d": str(eval_p_6),
                "triggers": flags,
                "action": "COST_PROOF_REQUIRED",
                "checklist": [
                    "研发/实施人员工时与薪酬社保成本明细",
                    "算力/硬件/第三方软件与检测工具采购凭证或报价单",
                    "差旅、资料、培训及质保运维兜底费用测算",
                    "增值税税负与合理利润说明（加盖公章）",
                ],
            })

        detail_rows.append({
            "bidder": b.bidder,
            "valid": True,
            "tax_inclusive": str(r2(b.tax_inclusive)),
            "tax_rate": str(b.tax_rate),
            "ex_tax_6d": str(r6(b.ex_tax)),
            "vat_2d": str(r2(b.vat_amount)),
            "eval_price_6d": str(eval_p_6),
            "trim_status": trim_status,
            "deviation_pct": str(dev_pct_4),
            "score": str(score),
            "abnormal_flags": flags,
        })

    # 按得分降序、评标价升序排名（仅有效标）
    valid_rows = sorted(
        [r for r in detail_rows if r["valid"]],
        key=lambda r: (-Decimal(r["score"]), Decimal(r["eval_price_6d"])),
    )
    rank_map = {r["bidder"]: i + 1 for i, r in enumerate(valid_rows)}
    for r in detail_rows:
        r["rank"] = rank_map.get(r["bidder"])

    return {
        "schema_version": SCHEMA_VERSION,
        "basis": {
            "eval_basis": eval_basis,
            "mixed_tax_rates": mixed_tax,
            "unique_tax_rates": [str(r) for r in unique_rates],
            "reason": basis_reason,
        },
        "trim_rule": {
            "valid_count": n_valid,
            "drop_each_side": k,
            "rule_text": "N>10 去2高2低" if k == 2 else ("5<N<=10 去1高1低" if k == 1 else "N<=5 全部保留"),
            "dropped_low": [{"bidder": n, "price_6d": str(p.quantize(q_bench, rounding=ROUND_HALF_UP))} for n, p in dropped_low],
            "dropped_high": [{"bidder": n, "price_6d": str(p.quantize(q_bench, rounding=ROUND_HALF_UP))} for n, p in dropped_high],
            "kept_count": len(kept),
        },
        "benchmark": {
            "trimmed_mean_6d": str(trimmed_mean_6),
            "factor": str(cfg.factor),
            "benchmark_price_6d": str(benchmark_6),
            "optimal_full_score_price_6d": str(optimal_price_6),
            "optimal_drop_pct": str(r2(needed_drop_pct)),
            "scoring_params": {
                "base_score": str(cfg.base_score),
                "up_deduct_per_pct": str(cfg.up_deduct_per_pct),
                "down_bonus_per_pct": str(cfg.down_bonus_per_pct),
                "min_score": str(cfg.min_score),
                "max_score": str(cfg.max_score),
            },
        },
        "abnormal_low_lines": {
            "method1_trimmed_mean_50pct_6d": str(m1_line_6),
            "method2_control_price_eval_6d": str(ctrl_eval_6) if ctrl_eval_6 is not None else None,
            "method2_control_50pct_6d": str(m2_line_6) if m2_line_6 is not None else None,
            "method3_second_lowest_bidder": second_lowest[0] if second_lowest else None,
            "method3_second_lowest_6d": str(second_lowest[1].quantize(q_bench, rounding=ROUND_HALF_UP)) if second_lowest else None,
            "method3_hard_50pct_6d": str(m3_hard_line_6) if m3_hard_line_6 is not None else None,
            "method3_alert_line_6d": str(m3_alert_line_6) if m3_alert_line_6 is not None else None,
            "alerts_count": len(abnormal_alerts),
            "alerts": abnormal_alerts,
        },
        "results": detail_rows,
    }


def load_payload_and_run(payload: Dict[str, object]) -> Dict[str, object]:
    sc_raw = payload.get("scoring_rule") or {}
    cfg = ScoringRule(
        factor=_d(sc_raw.get("factor", "0.95"), "factor"),
        base_score=_d(sc_raw.get("base_score", "35"), "base_score"),
        up_deduct_per_pct=_d(sc_raw.get("up_deduct_per_pct", "0.5"), "up_deduct_per_pct"),
        down_bonus_per_pct=_d(sc_raw.get("down_bonus_per_pct", "0.5"), "down_bonus_per_pct"),
        min_score=_d(sc_raw.get("min_score", "30"), "min_score"),
        max_score=_d(sc_raw.get("max_score", "40"), "max_score"),
        benchmark_decimals=int(sc_raw.get("benchmark_decimals", 6)),
        score_decimals=int(sc_raw.get("score_decimals", 2)),
        abnormal_low_ratio=_d(sc_raw.get("abnormal_low_ratio", "0.50"), "abnormal_low_ratio"),
        second_low_alert_ratio=_d(sc_raw.get("second_low_alert_ratio", "0.80"), "second_low_alert_ratio"),
        second_low_hard_ratio=_d(sc_raw.get("second_low_hard_ratio", "0.50"), "second_low_hard_ratio"),
    )
    res = evaluate_bid_quotes(
        payload["quotes"],
        control_price=payload.get("control_price"),
        control_price_is_ex_tax=bool(payload.get("control_price_is_ex_tax", True)),
        control_tax_rate=payload.get("control_tax_rate"),
        rule=cfg,
        force_ex_tax=payload.get("force_ex_tax"),
    )
    if "vat_change" in payload and payload["vat_change"]:
        vc = payload["vat_change"]
        res["vat_change"] = recalculate_vat_change(
            vc["original_inclusive"],
            vc["old_tax_rate"],
            vc["new_tax_rate"],
            locked_ex_tax=vc.get("locked_ex_tax"),
        )
    if "subitem_scaling" in payload and payload["subitem_scaling"]:
        ss = payload["subitem_scaling"]
        res["subitem_scaling"] = scale_subitems_to_final_total(ss["subitems"], ss["final_total"])
    return res


def demo_payload() -> Dict[str, object]:
    return {
        "control_price": "1200000",
        "control_price_is_ex_tax": False,
        "control_tax_rate": "0.06",
        "quotes": [
            {"bidder": "甲公司(6%专票)", "tax_inclusive": "1060000", "tax_rate": "0.06"},
            {"bidder": "乙公司(6%专票)", "tax_inclusive": "1007000", "tax_rate": "0.06"},
            {"bidder": "丙公司(3%小规模)", "tax_inclusive": "927000", "tax_rate": "0.03"},
            {"bidder": "丁公司(1%优惠税率)", "tax_inclusive": "959500", "tax_rate": "0.01"},
            {"bidder": "戊公司(6%专票)", "tax_inclusive": "1166000", "tax_rate": "0.06"},
            {"bidder": "己公司(超低价预警)", "tax_inclusive": "424000", "tax_rate": "0.06"},
        ],
        "vat_change": {
            "original_inclusive": "1060000",
            "old_tax_rate": "0.06",
            "new_tax_rate": "0.09",
        },
        "subitem_scaling": {
            "final_total": "950000",
            "subitems": [
                {"name": "算法研发服务", "qty": "1", "amount": "500000"},
                {"name": "安全知识库平台开发", "qty": "1", "amount": "350000"},
                {"name": "现场部署与培训运维", "qty": "1", "amount": "150000"},
            ],
        },
    }


def format_markdown(res: Dict[str, object]) -> str:
    b = res["basis"]
    t = res["trim_rule"]
    bm = res["benchmark"]
    ab = res["abnormal_low_lines"]

    lines = [
        "# 招投标异税率转不含税、去极值×95%算分与异常低价测算报告",
        "",
        f"- **评标口径**：`{b['eval_basis']}` ｜ {b['reason']}",
        f"- **去极值规则**：有效报价 **{t['valid_count']}** 家 → `{t['rule_text']}`（剔除极低 {len(t['dropped_low'])} 家 / 极高 {len(t['dropped_high'])} 家，参与均值 {t['kept_count']} 家）",
        f"- **去极值算术均值（6位）**：`{bm['trimmed_mean_6d']}`",
        f"- **评标基准价（×{bm['factor']}，精确6位）**：`{bm['benchmark_price_6d']}`",
        f"- **理论满分最优价（低 {bm['optimal_drop_pct']}%）**：`{bm['optimal_full_score_price_6d']}`",
        "",
        "## 一、逐家报价折算与算分排名",
        "",
        "| 排名 | 投标人 | 含税价 | 税率 | 不含税价(6位) | 评标价(6位) | 均值状态 | 偏差率(%) | 得分 | 异常提示 |",
        "|---:|---|---:|---:|---:|---:|---|---:|---:|---|",
    ]
    for r in res["results"]:
        rank = r["rank"] if r["rank"] is not None else "—"
        dev = r["deviation_pct"] if r["deviation_pct"] is not None else "—"
        sc = r["score"] if r["score"] is not None else "—"
        fl = "；".join(r["abnormal_flags"]) if r["abnormal_flags"] else "正常"
        lines.append(
            f"| {rank} | {r['bidder']} | {r['tax_inclusive']} | {r['tax_rate']} | {r['ex_tax_6d']} "
            f"| {r['eval_price_6d']} | {r['trim_status']} | {dev} | **{sc}** | {fl} |"
        )

    lines.extend([
        "",
        "## 二、异常低价 50% 三法安全线",
        "",
        f"- **方法一（默认：去极值均值 × 50%）**：`{ab['method1_trimmed_mean_50pct_6d']}`",
        f"- **方法二（最高限价 × 50%）**：`{ab['method2_control_50pct_6d'] or '未提供最高限价'}`",
        f"- **方法三（次低价参照）**：次低价=`{ab['method3_second_lowest_6d'] or '—'}`（{ab['method3_second_lowest_bidder'] or '—'}），50%硬线=`{ab['method3_hard_50pct_6d'] or '—'}`，80%提醒线=`{ab['method3_alert_line_6d'] or '—'}`",
    ])
    if ab["alerts"]:
        lines.append("")
        for a in ab["alerts"]:
            lines.append(f"- ⚠️ **{a['bidder']}**（`{a['eval_price_6d']}`）：{'；'.join(a['triggers'])} → 触发 `{a['action']}`（须附成本与单价构成澄清报告）。")
    else:
        lines.append("- ✅ 全部有效报价均未触发异常低价预警。")

    if "vat_change" in res:
        vc = res["vat_change"]
        lines.extend([
            "",
            "## 三、增值税税率调整重算（保持不含税价锁定不变）",
            "",
            f"- 原含税合同价：`{vc['original_inclusive']}`（原税率 `{vc['old_tax_rate']}`）→ 锁定不含税基数：`{vc['locked_ex_tax_6d']}`",
            f"- 调整后税率：`{vc['new_tax_rate']}` → 新含税结算价：**`{vc['new_inclusive_2d']}`**（6位：`{vc['new_inclusive_6d']}`，新税额 `{vc['new_vat_2d']}`，差额 `{vc['delta_inclusive_2d']}`）",
        ])

    if "subitem_scaling" in res:
        ss = res["subitem_scaling"]
        lines.extend([
            "",
            "## 四、多轮最终总价分项等比反算",
            "",
            f"- 初始合计：`{ss['initial_total']}` → 最终总价：`{ss['final_total']}`（缩放系数 `{ss['scale_ratio_6d']}`，尾差 `{ss['rounding_residue']}`，归集项 `{ss['adjusted_item'] or '无'}`）",
            "",
            "| 分项名称 | 数量 | 原金额 | 新金额 | 新折算单价(6位) | 尾差调整 |",
            "|---|---:|---:|---:|---:|---:|",
        ])
        for it in ss["items"]:
            lines.append(
                f"| {it['name']} | {it['qty']} | {it['orig_amount']} | **{it['new_amount']}** | {it['new_unit_price_6d']} | {it['rounding_adjusted']} |"
            )

    return "\n".join(lines)


def build_cli() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="国央企招投标异税率转不含税 + 去极值×95%精确6位小数算分 + 异常低价50%三法预警测算器")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--input", help="输入 JSON 文件路径")
    g.add_argument("--demo", action="store_true", help="使用内置异税率+异常低价+调税+分项折算示例运行")
    p.add_argument("--format", choices=("json", "md"), default="md", help="输出格式：json 或 md")
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_cli().parse_args(argv)
    if args.demo:
        payload = demo_payload()
    else:
        payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    res = load_payload_and_run(payload)
    if args.format == "json":
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
