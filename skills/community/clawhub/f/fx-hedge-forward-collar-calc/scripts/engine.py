#!/usr/bin/env python3
"""外汇敞口及到期套保情景测算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "跨境外贸外汇套期保值（远期锁汇/期权领口 Collar）盈亏平衡与敞口汇兑敏感性测算器"
NOTICE = "仅供企业资金风险辅助测算，不构成投资或衍生品建议，不能替代最终审计。"
TAG = "拟议 / PENDING_POLICY_PARAM"
ZERO, HUNDRED = D("0"), D("100")
DAYS = (30, 60, 90, 180, 365)
MESSAGES = {
    "UNDER_HEDGED": "覆盖率低于下限",
    "OVER_HEDGED": "覆盖率超过上限或无敞口仍有头寸",
    "WRONG_SIDE": "套保方向加大敞口",
    "MARGIN_EROSION": "未套保贸易毛利在即期或压力情景下触零或亏损",
}


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(v, key, positive=False):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(v, str) and not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,8})?", v):
        raise ValueError(f"{key} 十进制格式无效")
    n = D(v)
    if (not n.is_finite() or n.as_tuple().exponent < -8
            or (not n.is_zero() and n.adjusted() > 14)
            or n < ZERO or (positive and not n)):
        raise ValueError(f"{key} 数值越界")
    return n or ZERO


def fmt(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def ratio(a, b):
    return fmt((a / b).quantize(D("1e-24"), rounding=ROUND_HALF_UP))


def currency(v):
    if not isinstance(v, str) or not re.fullmatch("[A-Z]{3}", v):
        raise ValueError("币种须为三位大写字母")
    return v


def records(obj, key):
    rows = obj[key]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError(f"{key} 需要 1 至 1000 条")
    return rows


def bucket(row, low, high, ids, spots):
    fields(row, "currency days spot forward floor cap side hedge flows")
    c, days = currency(row["currency"]), row["days"]
    if type(days) is not int or days not in DAYS:
        raise ValueError("days 仅支持 30/60/90/180/365 整数")
    spot, forward, floor, cap = (number(row[k], k, True)
                                 for k in ("spot", "forward", "floor", "cap"))
    if spots.setdefault(c, spot) != spot or floor >= cap:
        raise ValueError("同币种即期不一致或领口上下限无效")
    side = row["side"]
    if side not in ("SELL", "BUY"):
        raise ValueError("side 须为 SELL 或 BUY")
    hedge = number(row["hedge"], "hedge")
    alerts, margins = [], []
    totals = dict.fromkeys(("AR", "AP", "DEBT"), ZERO)

    def alert(code, flow_id=None):
        alerts.append(dict(level="CRITICAL", code=code, flow_id=flow_id, message=MESSAGES[code]))

    for flow in records(row, "flows"):
        debt = isinstance(flow, dict) and flow.get("kind") == "DEBT"
        fields(flow, "id kind amount" if debt else "id kind amount local")
        fid, kind = flow["id"], flow["kind"]
        if (not isinstance(fid, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,31}", fid)
                or fid in ids):
            raise ValueError("流水 id 无效或重复")
        ids.add(fid)
        if kind not in tuple(totals):
            raise ValueError("kind 须为 AR/AP/DEBT")
        amount = number(flow["amount"], "amount", True)
        totals[kind] += amount
        if debt:
            continue
        local = number(flow["local"], "local", True)
        direction = D("1") if kind == "AR" else D("-1")
        gross = direction * (amount * spot - local)
        worst = gross - amount * spot / D("10")
        margins.append(dict(id=fid, kind=kind, amount=fmt(amount), local=fmt(local),
                            break_even=ratio(local, amount), spot_margin=fmt(gross),
                            worst_margin=fmt(worst)))
        if worst <= ZERO:
            alert("MARGIN_EROSION", fid)

    incoming = totals["AR"]
    outgoing = totals["AP"] + totals["DEBT"]
    net = incoming - outgoing
    size = abs(net)
    signed = hedge if side == "SELL" else -hedge
    if signed * net < ZERO:
        alert("WRONG_SIDE")
    elif hedge * HUNDRED > high * size:
        alert("OVER_HEDGED")
    elif hedge * HUNDRED < low * size:
        alert("UNDER_HEDGED")

    points = forward - spot
    sign = D("1") if side == "SELL" else D("-1")
    grid = []
    for step in range(-10, 11):
        rate = spot * (HUNDRED + D(step)) / HUNDRED
        base = net * rate
        locked = base + signed * (forward - rate)
        collar = base + signed * (min(cap, max(floor, rate)) - rate)
        grid.append(dict(shock_pct=step, rate=fmt(rate), unhedged=fmt(base),
                         forward=fmt(locked), collar=fmt(collar)))
    return dict(currency=c, days=days, spot=fmt(spot), forward=fmt(forward),
                floor=fmt(floor), cap=fmt(cap), side=side, hedge=fmt(hedge),
                ar=fmt(incoming), ap=fmt(totals["AP"]), debt=fmt(totals["DEBT"]),
                natural_pct=ratio(min(incoming, outgoing) * HUNDRED, max(incoming, outgoing)),
                net=fmt(net), residual=fmt(net - signed),
                coverage_pct=ratio(hedge * HUNDRED, size) if size else None,
                points=fmt(points), carry=fmt(signed * points),
                annual_carry_pct=ratio(sign * points * D("365") * HUNDRED, spot * D(days)),
                margins=margins, grid=grid, alerts=alerts)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 90
        ctx.rounding = ROUND_HALF_UP
        fields(data, "base buckets", "policy")
        base = currency(data["base"])
        policy = data.get("policy", dict(min_pct=50, max_pct=80))
        fields(policy, "min_pct max_pct")
        low, high = (number(policy[k], k) for k in ("min_pct", "max_pct"))
        if not low <= high <= HUNDRED:
            raise ValueError("覆盖区间须满足 0 ≤ 下限 ≤ 上限 ≤ 100")
        ids, spots, groups = set(), {}, {}
        for row in records(data, "buckets"):
            result = bucket(row, low, high, ids, spots)
            key = result["currency"], result["days"]
            if key in groups or key[0] == base:
                raise ValueError("币种期限重复或外币等于本币")
            groups[key] = result
        return dict(base=base, policy=dict(tag=TAG, min_pct=fmt(low), max_pct=fmt(high)),
                    disclaimer=NOTICE, buckets=[groups[k] for k in sorted(groups)],
                    critical_count=sum(len(b["alerts"]) for b in groups.values()))


def build_demo_data():
    return dict(base="CNY", buckets=[
        dict(currency="USD", days=90, spot="7", forward="7.03", floor="6.8", cap="7.3",
             hedge=48000, side="SELL", flows=[
                 dict(id="R1", kind="AR", amount=100000, local=600000),
                 dict(id="P1", kind="AP", amount=15000, local=120000),
                 dict(id="D1", kind="DEBT", amount=5000)]),
        dict(currency="EUR", days=60, spot="8", forward="7.96", floor="7.6", cap="8.4",
             hedge=10000, side="BUY", flows=[
                 dict(id="P2", kind="AP", amount=40000, local=344000)])])


def render_markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"本币 {r['base']}，汇率为每单位外币折合本币。覆盖区间 {p['min_pct']}% 至 "
             f"{p['max_pct']}%（{p['tag']}）。严重预警 {r['critical_count']} 条。"]
    for b in r["buckets"]:
        coverage = "不适用" if b["coverage_pct"] is None else b["coverage_pct"] + "%"
        lines += ["", f"## {b['currency']} · {b['days']} 天", "",
                  f"应收 {b['ar']}，应付 {b['ap']}，债务 {b['debt']}，自然对冲 {b['natural_pct']}%。",
                  "", f"净敞口 {b['net']}，{b['side']} {b['hedge']}，覆盖率 {coverage}，远期后剩余 {b['residual']}。",
                  "", f"即期 {b['spot']}，远期 {b['forward']}，领口 [{b['floor']}, {b['cap']}]。"
                  f"远期点差 {b['points']}，本币损益 {b['carry']}，单利年化 {b['annual_carry_pct']}%。", ""]
        for a in b["alerts"]:
            flow = f" `{a['flow_id']}`" if a["flow_id"] is not None else ""
            lines.append(f"- **CRITICAL** {a['code']}{flow} {a['message']}")
        if b["margins"]:
            lines += ["", "|流水|类型|外币|本币基准|归零汇率|即期毛利|最差毛利|", "|---|---|---:|---:|---:|---:|---:|"]
            for m in b["margins"]:
                lines.append(f"|`{m['id']}`|{m['kind']}|{m['amount']}|{m['local']}|"
                             f"{m['break_even']}|{m['spot_margin']}|{m['worst_margin']}|")
        lines += ["", "到期本币净流入（负值为净支出，领口假设净权利金为零）", "",
                  "|冲击|汇率|未套保|远期锁汇|领口|", "|---:|---:|---:|---:|---:|"]
        for g in b["grid"]:
            lines.append(f"|{g['shock_pct']}%|{g['rate']}|{g['unhedged']}|{g['forward']}|{g['collar']}|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def invalid_constant(_):
    raise ValueError("非有限数字")


def read_input(source):
    # Check the literal argument before Path can normalize ./- to -.
    if source == "-":
        return sys.stdin.buffer.read().decode("utf-8-sig")
    if any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f for c in source):
        raise ValueError("输入路径含控制字符")
    return Path(source).read_text(encoding="utf-8-sig")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            read_input(args.input), parse_float=D,
            parse_constant=invalid_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["critical_count"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
