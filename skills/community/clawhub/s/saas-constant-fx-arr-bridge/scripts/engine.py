#!/usr/bin/env python3
"""固定汇率 ARR 桥，按订阅组核对本币与报表币。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "多币种跨国 SaaS 固定汇率（Constant Currency）ARR 还原与汇兑影响拆解桥核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作内部测算辅助工具，不构成最终审计结论。"
CURRENCIES = ("USD", "EUR", "GBP", "JPY", "CNY", "AUD")
FLOWS = ("new", "expansion", "contraction", "churn")
TOTALS = ("begin_spot", "begin_cc", *FLOWS, "fx_revaluation", "end_cc", "end_spot",
          "booked_expansion", "booked_churn", "guidance_spot")
ZERO, CENT, HUNDRED = D("0"), D("0.01"), D("100")
SHIFT = D("5")


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("检查必填或多余字段，必填 " + ", ".join(required))


def number(v, key, places=2):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 需为十进制数")
    if isinstance(v, D):
        n = v
    else:
        if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", str(v)):
            raise ValueError(f"{key} 数字格式无效")
        n = D(v)
    if (not n.is_finite() or n < ZERO or n.adjusted() >= 24
            or n.as_tuple().exponent < -places):
        raise ValueError(f"{key} 须非负，整数最多24位，小数最多{places}位")
    return n or ZERO


def token(raw):
    if "e" in raw.lower():
        raise ValueError("禁止科学计数法")
    # Preserve the original scale until the field's precision is known.
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("JSON 数字格式或长度无效")
    return D(raw)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=token,
                      parse_int=token, parse_constant=token, object_pairs_hook=unique)


def money(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP) or D("0.00")


def pct(delta, start):
    return money(delta * HUNDRED / start) if start else None


def summarize(row):
    start, end = row["begin_spot"], row["end_spot"]
    fx = row["end_spot"] - row["end_cc"]
    gap = (start + row["new"] + row["expansion"] - row["contraction"]
           - row["churn"] + row["fx_revaluation"] - end)
    row.update(translation=fx, direction="顺风" if fx > ZERO else "逆风" if fx < ZERO else "中性",
               organic_pct=pct(row["end_cc"] - row["begin_cc"], row["begin_cc"]),
               reported_pct=pct(end - start, start), bridge_gap=gap,
               booked_gap=gap + row["booked_expansion"] - row["expansion"]
               - row["booked_churn"] + row["churn"])
    return row


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return reconcile(data)


def reconcile(data):
    fields(data, ("base", "rates", "cohorts", "board_plan"), ("mix_warning_pct",))
    base, rates, cohorts = data["base"], data["rates"], data["cohorts"]
    plan = number(data["board_plan"], "board_plan")
    limit = number(data.get("mix_warning_pct", "60"), "mix_warning_pct")
    if base not in CURRENCIES or not ZERO < limit <= HUNDRED:
        raise ValueError("base 或集中度阈值无效")
    if not isinstance(cohorts, list) or not cohorts or not isinstance(rates, dict):
        raise ValueError("须提供非空订阅组数组和汇率对象")
    fx = {}
    for code, item in rates.items():
        keys = ("begin", "locked", "end")
        fields(item, keys)
        triple = tuple(number(item[k], k, 12) for k in keys)
        if code not in CURRENCIES or not all(triple) or (code == base and set(triple) != {D("1")}):
            raise ValueError("币种不支持、汇率非正或本位币汇率不为1")
        fx[code] = triple

    rows, alerts, seen = [], [], set()
    mix = {}
    exposures = []
    for item in cohorts:
        amounts = ("begin", *FLOWS, "end", "guidance")
        fields(item, ("id", "currency", *amounts), ("booked_expansion", "booked_churn"))
        label, code = item["id"], item["currency"]
        if (not isinstance(label, str) or not re.fullmatch(r"[\w-]{1,64}", label)
                or label in seen):
            raise ValueError("订阅组 id 无效或重复")
        seen.add(label)
        if code not in CURRENCIES or code not in fx:
            raise ValueError("订阅组币种或汇率缺失")
        opening, locked, closing = fx[code]
        a = {k: number(item[k], k) for k in amounts}
        balance = a["begin"]
        row = dict(id=label, currency=code, begin_spot=money(balance * opening),
                   begin_cc=money(balance * locked), end_cc=money(a["end"] * locked),
                   end_spot=money(a["end"] * closing), guidance_spot=money(a["guidance"] * closing))
        # Allocate cents by differences of rounded running balances.
        for k in FLOWS:
            before = money(balance * locked)
            positive = k in ("new", "expansion")
            balance += a[k] if positive else -a[k]
            if balance < ZERO:
                raise ValueError("缩减及流失超过可用 ARR")
            after = money(balance * locked)
            row[k] = after - before if positive else before - after
        row["local_gap"] = money(balance - a["end"])
        row["fx_revaluation"] = (row["end_spot"] - row["end_cc"]
                                 - (row["begin_spot"] - row["begin_cc"]))
        for k in ("expansion", "churn"):
            book = "booked_" + k
            row[book] = money(number(item[book], book)) if book in item else row[k]
            if row[book] != row[k]:
                alerts.append(dict(level="CRITICAL", code=book.upper() + "_CONFLICT",
                                   scope=label, message="入账与锁汇金额不符，复核汇兑误记"))
        rows.append(summarize(row))
        if row["local_gap"] or row["bridge_gap"] or row["booked_gap"]:
            alerts.append(dict(level="CRITICAL", code="BRIDGE_MISMATCH", scope=label,
                               message="本币、锁汇桥或入账桥存在差额"))
        mix[code] = mix.get(code, ZERO) + row["end_spot"]
        if code != base:
            exposures.append(a["guidance"] * closing)

    if fx.keys() != mix.keys():
        raise ValueError("汇率表必须恰好覆盖计费币种")
    total = summarize({k: sum((r[k] for r in rows), ZERO) for k in TOTALS})
    currencies = []
    for code, amount in sorted(mix.items()):
        end = total["end_spot"]
        currencies.append(dict(currency=code, end_spot=amount, mix_pct=pct(amount, end)))
        if end and amount * HUNDRED >= end * limit:
            alerts.append(dict(level="WARNING", code="CONCENTRATION", scope=code,
                               message="期末 ARR 占比达到集中度阈值"))
    scenarios = []
    for shift in (-SHIFT, ZERO, SHIFT):
        change = sum((money(x * HUNDRED / (HUNDRED + shift)) - money(x)
                      for x in exposures), D("0.00"))
        value = total["guidance_spot"] + change
        scenarios.append(dict(base_shift_pct=shift, guidance=value, impact=change,
                              plan_gap=value - plan, plan_gap_pct=pct(value - plan, plan)))
    return dict(title=TITLE, base=base, policy=POLICY, disclaimer=NOTICE,
                mix_warning_pct=money(limit), board_plan=money(plan), total=total,
                cohorts=rows, currencies=currencies, scenarios=scenarios, alerts=alerts)


def build_demo_data():
    return dict(base="USD", board_plan=250000,
                rates={"USD": dict(begin=1, locked=1, end=1),
                       "EUR": dict(begin="1.10", locked="1.10", end="1.15")},
                cohorts=[dict(id="A", currency="USD", begin=60000, new=5000, expansion=3000,
                              contraction=1000, churn=2000, end=65000, guidance=70000),
                         dict(id="B", currency="EUR", begin=120000, new=20000, expansion=10000,
                              contraction=3000, churn=7000, end=140000, guidance=150000,
                              booked_expansion=18000)])


def markdown(r):
    def rate(n):
        return "—" if n is None else f"{n}%"

    t = r["total"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"报表币 {r['base']}。集中度阈值 {r['mix_warning_pct']}% 和本位币 ±{SHIFT}% 情景均为{POLICY}。",
             "", "## 核对提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} · `{a['scope']}` · {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## ARR 变动桥", "",
              f"期初即期 {t['begin_spot']} + 新增 {t['new']} + 扩容 {t['expansion']} "
              f"− 缩减 {t['contraction']} − 流失 {t['churn']} + 汇率重估 {t['fx_revaluation']}，"
              f"期末即期 {t['end_spot']}，桥差 {t['bridge_gap']}，入账桥差 {t['booked_gap']}。",
              "", f"固定汇率 {t['begin_cc']} → {t['end_cc']}，有机增长 {rate(t['organic_pct'])}，"
              f"报表增长 {rate(t['reported_pct'])}，期末折算影响 {t['translation']}（{t['direction']}）。",
              "", "|组|币种|期末锁汇|期末即期|扩容锁汇/入账|流失锁汇/入账|本币差|桥差|入账桥差|",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for c in r["cohorts"]:
        lines.append(f"|`{c['id']}`|{c['currency']}|{c['end_cc']}|{c['end_spot']}|"
                     f"{c['expansion']}/{c['booked_expansion']}|{c['churn']}/{c['booked_churn']}|"
                     f"{c['local_gap']}|{c['bridge_gap']}|{c['booked_gap']}|")
    lines += ["", "## 期末 ARR 币种分布", ""]
    lines.extend(f"- {c['currency']}　{c['end_spot']}（{rate(c['mix_pct'])}）" for c in r["currencies"])
    lines += ["", f"## 年度指引与董事会计划 {r['board_plan']}", "",
              "|本位币变动|年度指引|汇率影响|较计划差额|较计划偏差|", "|---:|---:|---:|---:|---:|"]
    lines.extend(f"|{s['base_shift_pct']}%|{s['guidance']}|{s['impact']}|{s['plan_gap']}|"
                 f"{rate(s['plan_gap_pct'])}|" for s in r["scenarios"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        r = calculate(build_demo_data() if args.demo else read_data(args.input))
        print(markdown(r) if args.format == "md" else json.dumps(r, default=str, ensure_ascii=False, indent=2))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in r["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
