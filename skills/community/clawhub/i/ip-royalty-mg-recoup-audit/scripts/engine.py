#!/usr/bin/env python3
"""IP 授权版税与季度保底对账。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "知识产权/版权/特许经营阶梯版税、最低保底金（MG）冲抵回本与分成对账审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助对账工具，不构成最终审计结论。所有费率、阈值及审计费用承担条件均须核对合同。"
ZERO, CENT, HUNDRED = D("0"), D("0.01"), D("100")
KINDS = ("returns", "vat", "distributor_fees")


def money(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP) if n else D("0.00")


def number(v, key, kind="money"):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if not isinstance(v, D) and not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,6})?", str(v)):
        raise ValueError(f"{key} 格式错误")
    n = D(v)
    limit = HUNDRED if kind == "pct" else D("999999999999999.99")
    places = 2 if kind == "money" else 6
    if not n.is_finite() or not ZERO <= n <= limit or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 越界或精度过高")
    if kind == "units" and n != n.to_integral_value():
        raise ValueError(f"{key} 须为整数")
    n = n.normalize() if n else ZERO
    return money(n) if kind == "money" else n


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required}，可选 {optional or '无'}")


def rows(obj, key):
    items = obj[key]
    if not isinstance(items, list) or not 1 <= len(items) <= 1000:
        raise ValueError(f"{key} 需要 1 至 1000 条记录")
    return items


def code(v):
    if not isinstance(v, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", v):
        raise ValueError("标识须为字母开头的短代码")
    return v


def terms(stream):
    fields(stream, "id pool territory channel basis tiers cap_pct allowed")
    basis = stream["basis"]
    allowed = stream["allowed"]
    if basis not in ("units", "revenue"):
        raise ValueError("basis 仅支持 units 或 revenue")
    if (not isinstance(allowed, list) or any(k not in KINDS for k in allowed)
            or len(set(allowed)) != len(allowed)):
        raise ValueError("allowed 须为不重复的许可扣项列表")
    tiers = rows(stream, "tiers")
    bands = []
    lower = ZERO
    for i, tier in enumerate(tiers):
        fields(tier, "up_to rate")
        upper = tier["up_to"]
        if (upper is None) != (i == len(tiers) - 1):
            raise ValueError("仅末档上限须为 null")
        if upper is not None:
            upper = number(upper, "up_to", "units" if basis == "units" else "money")
            if upper <= lower:
                raise ValueError("阶梯上限须严格递增")
        rate = number(tier["rate"], "rate", "unit_price" if basis == "units" else "pct")
        bands.append((lower, upper, rate))
        lower = upper
    return dict(pool=code(stream["pool"]), territory=code(stream["territory"]),
                channel=code(stream["channel"]), basis=basis, bands=bands,
                cap_pct=number(stream["cap_pct"], "cap_pct", "pct"), allowed=allowed)


def statement(row, rule, tolerance, alerts):
    gross = number(row["gross"], "gross")
    units = number(row["units"], "units", "units")
    if rule["basis"] == "units" and gross and not units:
        raise ValueError("计件销售有收入但件数为零")
    deductions = row["deductions"]
    fields(deductions, "", "returns vat distributor_fees other")
    eligible = disallowed = ZERO
    claimed = {}
    for key, value in deductions.items():
        amount = number(value, key)
        claimed[key] = amount
        if key in rule["allowed"]:
            eligible += amount
        else:
            disallowed += amount
    cap = money(gross * rule["cap_pct"] / HUNDRED)
    accepted = min(eligible, cap)
    net = gross - accepted
    excess = eligible - accepted
    for amount, reason in ((disallowed, "DISALLOWED_DEDUCTION"), (excess, "CAP_EXCEEDED")):
        if amount:
            alerts.append(dict(stream=row["stream"], level="CRITICAL", code=reason))

    by_unit = rule["basis"] == "units"
    base = units if by_unit else net
    exact = ZERO
    bands = []
    for lower, upper, rate in rule["bands"]:
        if base <= lower:
            break
        part = (base if upper is None else min(base, upper)) - lower
        fee = part * rate if by_unit else part * rate / HUNDRED
        bands.append(dict(base=part, rate=rate, exact_fee=fee))
        exact += fee
    earned = money(exact)
    reported = number(row["reported"], "reported")
    gap = earned - reported
    # Compare cents by cross multiplication before rounding the displayed percentage.
    if gap:
        critical = gap * HUNDRED > earned * tolerance
        reason = "AUDIT_COST_REVIEW" if critical else ("UNDER" if gap > ZERO else "OVER")
        alerts.append(dict(stream=row["stream"], level="CRITICAL" if critical else "WARNING",
                           code=reason))
    return dict(stream=row["stream"], pool=rule["pool"], territory=rule["territory"],
                channel=rule["channel"], basis=rule["basis"], units=units, gross=gross,
                deductions=claimed, cap_pct=rule["cap_pct"], cap=cap, accepted=money(accepted),
                disallowed=money(disallowed), excess=money(excess), net=net, bands=bands,
                earned=earned, reported=reported, gap=gap,
                gap_pct=money(gap * HUNDRED / earned) if earned else None)


def settle(pool, state, earned, tax_pct):
    advance, mg, floor, cumulative = state
    used_advance = min(advance, earned)
    used_mg = min(mg, earned - used_advance)
    residual = earned - used_advance - used_mg
    top_up = max(floor - earned, money(ZERO))
    due = residual + top_up
    tax = money(due * tax_pct / HUNDRED)
    state[:] = advance - used_advance, mg - used_mg + top_up, floor, cumulative + earned
    return dict(pool=pool, earned=earned, cumulative=state[3], quarterly_mg=floor,
                opening_advance=advance, opening_mg=mg, used_advance=used_advance,
                used_mg=used_mg, closing_advance=state[0], closing_mg=state[1],
                residual=residual, top_up=top_up, due=due, withholding=tax, payable=due - tax)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "pools streams quarters withholding_pct", "tolerance_pct")
    tax = number(data["withholding_pct"], "withholding_pct", "pct")
    tolerance = number(data.get("tolerance_pct", 5), "tolerance_pct", "pct")
    pools, streams = {}, {}
    for item in rows(data, "pools"):
        fields(item, "id advance mg quarterly_mg")
        pid = code(item["id"])
        if pid in pools:
            raise ValueError("pool 重复")
        pools[pid] = [number(item[k], k) for k in ("advance", "mg", "quarterly_mg")] + [ZERO]
    for item in rows(data, "streams"):
        rule = terms(item)
        sid = code(item["id"])
        if sid in streams or rule["pool"] not in pools:
            raise ValueError("stream 重复或 pool 未定义")
        streams[sid] = rule
    if {s["pool"] for s in streams.values()} != pools.keys():
        raise ValueError("存在未使用的 pool")

    results = []
    previous = None
    total = ZERO
    for period in rows(data, "quarters"):
        fields(period, "quarter statements")
        q = period["quarter"]
        if not isinstance(q, str) or not re.fullmatch(r"[1-9][0-9]{3}-Q[1-4]", q):
            raise ValueError("季度须为 YYYY-Q1 至 YYYY-Q4")
        index = D(q[:4]) * D(4) + D(q[-1])
        if previous is not None and index != previous + D(1):
            raise ValueError("季度须连续且递增")
        previous = index
        lines, alerts = {}, []
        earnings = dict.fromkeys(pools, ZERO)
        for row in rows(period, "statements"):
            fields(row, "stream gross units deductions reported")
            sid = code(row["stream"])
            if sid not in streams or sid in lines:
                raise ValueError("季度内 stream 重复或未定义")
            line = statement(row, streams[sid], tolerance, alerts)
            lines[sid] = line
            earnings[line["pool"]] += line["earned"]
        if lines.keys() != streams.keys():
            raise ValueError("每季必须覆盖全部 stream")
        balances = [settle(pid, state, earnings[pid], tax) for pid, state in pools.items()]
        total += sum((b["payable"] for b in balances), ZERO)
        results.append(dict(quarter=q, statements=list(lines.values()), pools=balances, alerts=alerts))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, tolerance_pct=tolerance,
                withholding_pct=tax, quarters=results, total_payable=total)


def demo():
    return dict(withholding_pct=10, pools=[dict(id="P", advance=60, mg=10, quarterly_mg=100)],
                streams=[dict(id="A", pool="P", territory="R", channel="Digital", basis="revenue",
                              allowed=["returns", "vat"], cap_pct=10,
                              tiers=[dict(up_to=1000, rate=10), dict(up_to=None, rate=15)])],
                quarters=[dict(quarter=q, statements=[dict(stream="A", units=10, gross=g,
                                                           deductions=d, reported=r)])
                          for q, g, d, r in [("2026-Q1", 500, {}, 50),
                                            ("2026-Q2", 2000, {"returns": 300, "other": 20}, 190)]])


def fixed(n):
    return format(n.copy_abs() if not n else n, "f")


def markdown(r):
    out = ["# " + TITLE, "", POLICY, "", NOTICE, "",
           f"少报容差 {r['tolerance_pct']}%，预扣税率 {r['withholding_pct']}%，合计实付 {r['total_payable']}。"]
    for q in r["quarters"]:
        out += ["", "## " + q["quarter"], "", "|流|区域|渠道|毛额|扣限|认可|禁扣|超限|净额|应计|申报|差额|",
                "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for s in q["statements"]:
            out.append("|" + "|".join(s[k] for k in
                       "stream territory channel gross cap accepted disallowed excess net earned reported gap".split()) + "|")
        out += ["", "|池|累计应计|本季应计|冲预付|冲保底|余预付|余保底|季保底|补足|税前|预扣|实付|",
                "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for p in q["pools"]:
            out.append("|" + "|".join(p[k] for k in
                       "pool cumulative earned used_advance used_mg closing_advance closing_mg quarterly_mg top_up due withholding payable".split()) + "|")
        out += ["", "### 风险提示", ""]
        for a in q["alerts"]:
            note = "，少报超容差，复核被许可方承担审计费条件" if a["code"] == "AUDIT_COST_REVIEW" else ""
            out.append(f"- **{a['level']}** {a['stream']} {a['code']}{note}")
        if not q["alerts"]:
            out.append("无预警。")
    return "\n".join(out)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def literal(token):
    if not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,6})?", token):
        raise ValueError("仅接受普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = (sys.stdin.buffer.read().decode("utf-8-sig") if args.input == Path("-")
                   else args.input.read_text(encoding="utf-8-sig"))
            data = json.loads(raw, object_pairs_hook=unique, parse_float=literal,
                              parse_int=literal, parse_constant=literal)
        report = calculate(data)
        output = json.dumps(report, ensure_ascii=False, default=fixed, indent=2)
        print(output if args.format == "json" else markdown(json.loads(output)))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    critical = any(a["level"] == "CRITICAL" for q in report["quarters"] for a in q["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
