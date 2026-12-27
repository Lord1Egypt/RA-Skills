#!/usr/bin/env python3
"""政采报价、异常低价与评标价模拟。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

SKILL_ID = "06_gov_bid_abnormal_low_audit"
TITLE = "政采财库〔2026〕2号异常低价四重红线与政策性叠加价格扣除测算器"
ZERO, HUNDRED = D("0"), D("100")
RATES = {"micro": D("15"), "energy": ZERO, "environment": ZERO, "innovation": ZERO}
PLAN = [
    ("5", "确认触发项、通知时点及提交渠道，列出各项用量与单价"),
    ("12", "填写原材料成本，附采购报价、库存及折扣凭证"),
    ("18", "按工时和费率列人工成本，附工时表和薪酬依据"),
    ("24", "分摊制造费用，列明运输、税费、售后及利润，核对全包总价"),
    ("30", "说明质量保障和履约能力，复核附件索引、签章、提交并留存回执"),
]


def build_demo_data():
    return {
        "ceiling": "820000", "items": [{"limit": "500000"}, {"limit": "320000"}],
        "policy": {"mixed": True, "energy": "4", "innovation": "10", "cap": "45"},
        "bids": [
            {"total": "300000", "units": ["100000", "200000"]},
            {"total": "750000", "units": ["450000", "300000"],
             "claims": ["micro", "energy", "innovation", "domestic"], "component_pct": "80"},
            {"total": "800000", "units": ["490000", "310000"]},
            {"total": "830000", "units": ["510000", "320000"]},
        ],
    }


def check(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, allowed, path):
    check(isinstance(obj, dict), f"{path} 应为对象")
    check(not set(obj).difference(allowed), f"{path} 存在未知字段")


def number(raw, key, *, pct=False):
    check(type(raw) in (str, int, D), f"{key} 缺失或数值类型错误")
    if isinstance(raw, str):
        check(re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw), f"{key} 数值格式错误")
    try:
        value = D(raw)
    except DecimalException as exc:
        raise ValueError(f"{key} 数值格式错误") from exc
    check(value.is_finite() and ZERO <= value <= (HUNDRED if pct else D("1e15"))
          and (pct or value > ZERO) and value.as_tuple().exponent >= (-4 if pct else -2),
          f"{key} 超出范围或精度")
    # 在生成候选费率和组合率前统一零值，并将正指数展开为整数。
    if value.is_zero():
        return ZERO
    if value.as_tuple().exponent > 0:
        return value.quantize(ZERO, rounding=ROUND_HALF_UP)
    return value


def flag(obj, key):
    value = obj.get(key, False)
    check(type(value) is bool, f"{key} 必须为布尔值")
    return value


def fmt(value):
    return str(value.quantize(D("0.01"), rounding=ROUND_HALF_UP))


def run_audit(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return _audit(data)


def _audit(data):
    fields(data, {"ceiling", "budget", "items", "policy", "bids"}, "根节点")
    limits = [number(data[k], k) for k in ("ceiling", "budget") if k in data]
    check(limits, "须提供 ceiling 或 budget")
    ceiling = min(limits)
    policy = data.get("policy", {})
    fields(policy, {*RATES, "mixed", "stack", "cap", "second_pct", "unit_pct", "points"}, "policy")
    rates = {k: number(policy.get(k, v), k, pct=True) for k, v in RATES.items()}
    rates["domestic"] = D("20")
    mixed = flag(policy, "mixed")
    stack = policy.get("stack", "sum")
    check(stack in ("sum", "max"), "stack 仅支持 sum 或 max")
    cap, second_pct, unit_pct, points = [
        number(policy.get(k, v), k, pct=True) for k, v in
        (("cap", "50"), ("second_pct", "85"), ("unit_pct", "45"), ("points", "30"))]
    check(cap < HUNDRED and min(second_pct, unit_pct, points) > ZERO, "扣除上限须小于100，阈值和分值须为正")
    items = data.get("items", [])
    check(isinstance(items, list), "items 应为数组")
    specs = []
    for item in items:
        fields(item, {"limit", "qty"}, "items[]")
        specs.append((number(item.get("limit"), "limit"), number(item.get("qty", 1), "qty")))
    bids = data.get("bids")
    check(isinstance(bids, list) and bids, "bids 应为非空数组")
    rows, valid = [], []
    for i, bid in enumerate(bids, 1):
        fields(bid, {"total", "units", "claims", "component_pct", "expert"}, f"报价{i}")
        total = number(bid.get("total"), f"报价{i}.total")
        units = bid.get("units", [])
        check(isinstance(units, list) and len(units) == len(specs), f"报价{i} 分项数量不匹配")
        claims = bid.get("claims", [])
        check(isinstance(claims, list) and all(isinstance(k, str) and k in rates for k in claims)
              and len(set(claims)) == len(claims), f"报价{i} claims 未知或重复")
        ratio = number(bid.get("component_pct", "0"), "component_pct", pct=True)
        expert = flag(bid, "expert")
        errors, warnings, details = [], [], []
        if total > ceiling:
            errors.append("总价超限")
        subtotal = ZERO
        for j, (raw, (limit, qty)) in enumerate(zip(units, specs), 1):
            price = number(raw, "units[]")
            subtotal += price * qty
            threshold = limit * unit_pct / HUNDRED
            if price > limit:
                errors.append(f"分项{j}单价超限")
            if price < threshold:
                warnings.append(f"分项{j}低于拟议单价线")
            details.append(dict(unit=fmt(price), limit=fmt(limit), low_line=fmt(threshold)))
        if specs and fmt(subtotal) != fmt(total):
            errors.append("CONFLICT 分项合计与总价不一致")
        eligible = {k: v for k, v in rates.items() if k in claims}
        if "domestic" in eligible and (not mixed or ratio < D("80")):
            del eligible["domestic"]
            warnings.append("本国产品未扣除，需混合竞争且拟议二级组件境内成本占比≥80%")
        raw_pct = sum(eligible.values(), ZERO) if stack == "sum" else max(eligible.values(), default=ZERO)
        applied = min(raw_pct, cap)
        row = dict(index=i, total=fmt(total), items=details, subtotal=fmt(subtotal) if specs else None,
                   eligible=eligible, uncapped_pct=raw_pct, applied_pct=applied,
                   evaluated=None, score=None, critical=errors,
                   warnings=warnings, review=[])
        rows.append(row)
        if not errors:
            row["evaluated"] = fmt(total * (HUNDRED - applied) / HUNDRED)
            check(D(row["evaluated"]) > ZERO, "评标价舍入后为零，无法计分")
            valid.append((total, row, expert))

    prices = sorted(t for t, _, _ in valid)
    count = D(len(prices))
    price_sum = sum(prices, ZERO)
    second = prices[1] if len(prices) >= 2 else None
    base = min((D(r["evaluated"]) for _, r, _ in valid), default=None)
    ceiling_line = ceiling * D("0.45")
    for total, row, expert in valid:
        review = row["review"]
        # 交叉相乘避免均价循环小数及分位舍入影响严格不等式。
        if total * count < price_sum * D("0.50"):
            review.append("低于均价50%")
        if total < ceiling_line:
            review.append("低于限价45%")
        if second and total < second * D("0.50"):
            review.append("低于次低价50%")
        if expert:
            review.append("评委专业判断")
        if second and total < second * second_pct / HUNDRED:
            row["warnings"].append("低于拟议次低价线")
        row["score"] = fmt(points * base / D(row["evaluated"]))
    for row in rows:
        row["severity"] = ("CRITICAL" if row["critical"] else
                           "WARNING" if row["review"] or row["warnings"] else "OK")
    severity = max((r["severity"] for r in rows), key=("OK", "WARNING", "CRITICAL").index)
    return dict(skill_id=SKILL_ID, overall_severity=severity, valid_count=len(valid),
                policy=dict(status="PENDING_POLICY_PARAM", rates=rates, mixed=mixed, stack=stack,
                            cap=cap, second_pct=second_pct, unit_pct=unit_pct, points=points),
                references=dict(ceiling=fmt(ceiling), ceiling_line=fmt(ceiling_line),
                                average_line=fmt(price_sum / count / D("2")) if count else None,
                                second=fmt(second) if second else None,
                                second_line=fmt(second / D("2")) if second else None,
                                proposed_line=fmt(second * second_pct / HUNDRED) if second else None,
                                base=fmt(base) if base else None),
                bids=rows, checklist=[dict(by_minute=D(m), task=t) for m, t in PLAN])


def render_markdown(report):
    p, ref = report["policy"], report["references"]
    lines = [f"# {TITLE}", "", f"**{report['overall_severity']}** ｜有效样本 {report['valid_count']} 家",
             "", "## 原报价审查（元）", "",
             f"限额 {ref['ceiling']}，45% 线 {ref['ceiling_line']}，均价半数 {ref['average_line'] or '—'}，"
             f"次低价 {ref['second'] or '—'}，次低价半数 {ref['second_line'] or '—'}。另核评委专业判断。",
             "按未舍入值严格比较。触发审查须举证，评分暂按可合理说明模拟。",
             "", "## 拟议参数与评分（PENDING_POLICY_PARAM）", "",
             f"次低价 {p['second_pct']}% 线 {ref['proposed_line'] or '—'}，分项限价 {p['unit_pct']}% 线仅供预警。",
             f"扣除方式 {p['stack']}，封顶 {p['cap']}%，混合竞争{'是' if p['mixed'] else '否'}，"
             f"基准价 {ref['base'] or '—'}，满分 {p['points']} 分。", "",
             "|序号|原价|符合扣除条件（%）|实扣率|评标价|分数|状态|原因|",
             "|---|---:|---|---:|---:|---:|---|---|"]
    names = dict(micro="小微", domestic="本国", energy="节能", environment="环保", innovation="创新")
    for r in report["bids"]:
        reasons = r["critical"] + r["review"] + r["warnings"]
        offers = applied = "—"
        if not r["critical"]:
            offers = "、".join(f"{names[k]}{v}" for k, v in r["eligible"].items()) or "—"
            applied = f"{r['applied_pct']}%"
        lines.append(f"|{r['index']}|{r['total']}|{offers}|{applied}|"
                     f"{r['evaluated'] or '—'}|{r['score'] or '—'}|{r['severity']}|{'；'.join(reasons) or '—'}|")
    lines.extend(["", "## 30分钟书面成本举证清单（拟议进度）", "",
                  "现场合理时间一般不少于30分钟，以实际通知为准。"])
    for step in report["checklist"]:
        lines.append(f"- [ ] 第{step['by_minute']}分钟前，{step['task']}")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="使用脱敏演练数据")
    group.add_argument("--input", type=Path, help="输入 JSON 文件")
    parser.add_argument("--format", choices=["json", "md"], default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重违规或冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D, parse_int=D,
            object_pairs_hook=unique_object)
        report = run_audit(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入错误 {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["overall_severity"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
