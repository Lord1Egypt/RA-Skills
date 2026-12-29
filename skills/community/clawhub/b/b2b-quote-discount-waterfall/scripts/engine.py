#!/usr/bin/env python3
"""B2B 报价瀑布与审批审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "B2B 报价单阶梯折扣审批瀑布、返利堆叠防穿底与毛利泄漏（Margin Leakage）审计器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助报价复核，不构成最终审计结论或实际审批。"
ZERO, FULL = D("0"), D("100")
TIERS = ("Rep", "Manager", "Director", "VP", "CFO")
DEFAULTS = dict(cap_pct="30", gross_floor_pct="20", pocket_floor_pct="15",
                tier_limits_pct=["5", "10", "20", "30"])
RATES = ("volume_pct", "contract_pct", "promo_pct", "rebate_pct", "payment_pct")
LABELS = dict(list_amount="目录价", volume="量折", contract="合同折扣", promo="促销",
              invoice="开票价", rebate="返利", payment="付款折扣", free_goods="赠品成本",
              freight="运费", pocket="净袋价", cost="销售成本", gross_profit="开票毛利",
              pocket_profit="袋内毛利", target="目标净价", leakage="毛利泄漏",
              compound_invoice="复合开票价", additive_invoice="相加开票价")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required or '无'}，可选 {optional or '无'}")


def number(value, key, pct=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError(f"{key} 数字格式无效")
    n = D(value)
    if n < ZERO or (pct and n > FULL) or (not pct and n.as_tuple().exponent < -2):
        raise ValueError(f"{key} 非负金额最多两位小数，百分数范围 0 至 100")
    return abs(n)


def rounded(n, unit="0.01"):
    result = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return result if result else abs(result)


def policy(raw):
    fields(raw, "", " ".join(DEFAULTS))
    merged = {**DEFAULTS, **raw}
    limits = merged.pop("tier_limits_pct")
    if not isinstance(limits, list) or len(limits) != 4:
        raise ValueError("tier_limits_pct 须含四档上限")
    limits = [number(v, "tier_limits_pct", True) for v in limits]
    if any(a >= b for a, b in zip(limits, limits[1:] + [FULL])):
        raise ValueError("审批上限须严格递增且低于 100")
    return dict(tag=TAG, tier_limits_pct=limits,
                **{k: number(v, k, True) for k, v in merged.items()})


def waterfall(row):
    qty = number(row["qty"], "qty")
    price = number(row["list_unit"], "list_unit")
    if not qty or qty != qty.to_integral_value() or not price:
        raise ValueError("数量须为正整数，目录单价须为正")
    mode = row.get("mode", "compound")
    if mode not in ("compound", "additive"):
        raise ValueError("mode 须为 compound 或 additive")
    rates = {k: number(row.get(k, 0), k, True) for k in RATES}
    base = qty * price

    def invoice(method):
        balance = base
        cuts = {}
        for key in RATES[:3]:
            basis = base if method == "additive" else balance
            cut = rounded(basis * rates[key] / FULL)
            cuts[key.removesuffix("_pct")] = cut
            balance -= cut
        return dict(**cuts, invoice=balance)

    scenarios = {k: invoice(k) for k in ("compound", "additive")}
    selected = scenarios[mode]
    billed = selected["invoice"]
    rebate = rounded(max(ZERO, billed) * rates["rebate_pct"] / FULL)
    payment = rounded(max(ZERO, billed) * rates["payment_pct"] / FULL)
    gifts = number(row.get("free_goods", 0), "free_goods")
    freight = number(row.get("freight", 0), "freight")
    pocket = billed - rebate - payment - gifts - freight
    target = qty * number(row["target_unit"], "target_unit")
    cost = qty * number(row["cost_unit"], "cost_unit")
    amounts = dict(list_amount=base, **selected, rebate=rebate, payment=payment,
                   free_goods=gifts, freight=freight, pocket=pocket, cost=cost,
                   gross_profit=billed - cost, pocket_profit=pocket - cost,
                   target=target, leakage=max(ZERO, target - pocket),
                   compound_invoice=scenarios["compound"]["invoice"],
                   additive_invoice=scenarios["additive"]["invoice"])
    return dict(id=row["id"], qty=qty, mode=mode, rates=rates), amounts


def assess(amounts, rules, signed, minimum="Rep", conflict=False):
    if (not isinstance(signed, list) or any(t not in TIERS for t in signed)
            or len(set(signed)) != len(signed)):
        raise ValueError("approvals 须为不重复的有效职级数组")
    alerts = []

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    def ratio(top, bottom):
        return rounded(top * FULL / bottom, "0.000001") if bottom > ZERO else None

    base = amounts["list_amount"]
    discount = base - amounts["pocket"]
    tier = next((t for t, limit in zip(TIERS, rules["tier_limits_pct"])
                 if discount * FULL <= base * limit), "CFO")
    tier = max(tier, minimum, key=TIERS.index)
    if conflict:
        alert("STACK_CONFLICT", "同基数折扣率合计达到或超过 100%")
    if discount * FULL > base * rules["cap_pct"]:
        alert("CAP_EXCEEDED", "综合折扣超过上限")
    metrics = dict(blended_pct=ratio(discount, base))
    for key, label, revenue in (("gross", "开票", amounts["invoice"]),
                                ("pocket", "袋内", amounts["pocket"])):
        profit = amounts[key + "_profit"]
        metrics[key + "_pct"] = ratio(profit, revenue)
        if revenue <= ZERO:
            alert(key.upper() + "_NONPOSITIVE", label + "收入非正，毛利率不可计算")
        elif profit * FULL < revenue * rules[key + "_floor_pct"]:
            alert(key.upper() + "_FLOOR", label + "毛利率低于底线")
    if alerts:
        tier = "CFO"
    if not any(TIERS.index(t) >= TIERS.index(tier) for t in signed):
        alert("MISSING_APPROVAL", f"缺少 {tier} 或更高职级签批")
    if amounts["leakage"] > ZERO:
        alert("LEAKAGE", "净袋价低于目标，存在毛利泄漏", "WARNING")
    return dict(amounts={k: rounded(amounts[k]) for k in LABELS}, **metrics,
                required=tier, approvals=signed, alerts=alerts)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        fields(data, "lines", "policy approvals")
        rules = policy(data.get("policy", {}))
        if not isinstance(data["lines"], list) or not data["lines"]:
            raise ValueError("lines 须为非空数组")
        seen = set()
        lines = []
        totals = dict.fromkeys(LABELS, ZERO)
        for i, row in enumerate(data["lines"], 1):
            try:
                fields(row, "id qty list_unit cost_unit target_unit",
                       "mode free_goods freight approvals " + " ".join(RATES))
                key = row["id"]
                if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{0,31}", key):
                    raise ValueError("行标识无效")
                if key in seen:
                    raise ValueError("行标识重复")
                seen.add(key)
                line, amounts = waterfall(row)
                rates = line["rates"]
                conflict = (line["mode"] == "additive" and
                            sum((rates[k] for k in RATES[:3]), ZERO) >= FULL)
                conflict |= rates["rebate_pct"] + rates["payment_pct"] >= FULL
                line.update(assess(amounts, rules, row.get("approvals", []), conflict=conflict))
                lines.append(line)
                for k in totals:
                    totals[k] += amounts[k]
            except ValueError as exc:
                raise ValueError(f"第 {i} 行，{exc}") from exc
        highest = max((line["required"] for line in lines), key=TIERS.index)
        quote = assess(totals, rules, data.get("approvals", []), highest)
        levels = {a["level"] for item in lines + [quote] for a in item["alerts"]}
        status = next((s for s in ("CRITICAL", "WARNING") if s in levels), "OK")
        return dict(title=TITLE, disclaimer=NOTICE, policy=rules,
                    status=status, lines=lines, quote=quote)


def demo():
    return dict(approvals=["Manager"], lines=[
        dict(id="A", qty=20, list_unit=100, cost_unit=55, target_unit=95,
             volume_pct=5, approvals=["Rep"]),
        dict(id="B", qty=10, list_unit=200, cost_unit=145, target_unit=170,
             mode="additive", volume_pct=10, contract_pct=8, promo_pct=5,
             rebate_pct=6, payment_pct=2, free_goods=45, freight=30,
             approvals=["Director"])])


def fixed(n):
    return format(n, "f")


def markdown(report):
    p = report["policy"]
    limits = "，".join(f"{t} ≤ {fixed(v)}%" for t, v in zip(TIERS, p["tier_limits_pct"]))
    out = [f"# {TITLE}", "", NOTICE, "", f"**{report['status']}** · 金额单位为美元。",
           "", f"## 审批规则（{TAG}）", "",
           f"综合折扣上限 {fixed(p['cap_pct'])}%，开票及袋内毛利率底线分别为 "
           f"{fixed(p['gross_floor_pct'])}%、{fixed(p['pocket_floor_pct'])}%。",
           "", limits + "，超档或价格红线需 CFO。比率按舍入前数值判定。"]

    def pct(n):
        return "不可计算" if n is None else fixed(n) + "%"

    for row in [report["quote"], *report["lines"]]:
        out += ["", "## " + ("明细 " + row["id"] if "id" in row else "整单"), ""]
        if "mode" in row:
            out += [f"数量 {fixed(row['qty'])}，叠加方式 {row['mode']}。", ""]
        out += [f"综合折扣 {pct(row['blended_pct'])}，开票毛利率 {pct(row['gross_pct'])}，"
                f"袋内毛利率 {pct(row['pocket_pct'])}。",
                "", f"需 {row['required']} 签批，已签 {'、'.join(row['approvals']) or '无'}。", ""]
        out.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in row["alerts"])
        out += ["", "|瀑布项目|金额|", "|---|---:|"]
        out.extend(f"|{label}|{fixed(row['amounts'][k])}|" for k, label in LABELS.items())
    return "\n".join(out)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def literal(token):
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", token):
        raise ValueError("数字格式无效")
    return D(token)


def parse(text):
    return json.loads(text, object_pairs_hook=unique, parse_int=literal,
                      parse_float=literal, parse_constant=literal)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, default=fixed, indent=2))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
