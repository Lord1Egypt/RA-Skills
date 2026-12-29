#!/usr/bin/env python3
"""银团贷款转让利息切分。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "银团贷款转让利息切分"
ZERO = D("0")
ONE = D("1")
BASIS = D("360")
CENT = D("0.01")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("须提供普通十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -36 <= value.as_tuple().exponent <= 0:
            raise ValueError("数值无效")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,36}(?:[.][0-9]{1,36})?", token):
        raise ValueError("仅接受十进制定点数，整数和小数部分各最多 36 位")
    return D(token) or ZERO


def parse_token(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=parse_token, parse_int=parse_token,
                      parse_constant=parse_token, object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,64}", value):
        raise ValueError("标识符格式错误")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期格式须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def plain(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded or ZERO, ".2f")


def read_rows(data):
    fields(data, "lenders transfers daily")
    for key, rows in data.items():
        if not isinstance(rows, list) or (not rows and key != "transfers"):
            raise ValueError("lenders、daily 须为非空数组，transfers 须为数组")
    shares = {}
    for row in data["lenders"]:
        fields(row, "id share")
        key = identifier(row["id"])
        if key in shares:
            raise ValueError("贷款人 ID 重复")
        shares[key] = number(row["share"])

    days = {}
    previous = None
    for row in data["daily"]:
        fields(row, "date principal annual_rate")
        when = day(row["date"])
        if previous and (when - previous).days != 1:
            raise ValueError("计息日须逐日连续递增")
        previous = when
        principal, rate = number(row["principal"]), number(row["annual_rate"])
        if min(principal, rate) < ZERO:
            raise ValueError("本金及年利率不得为负")
        days[when] = (principal, rate)

    events = {}
    seen = set()
    previous = None
    for row in data["transfers"]:
        fields(row, "id date from to share")
        key = identifier(row["id"])
        if key in seen:
            raise ValueError("转让 ID 重复")
        seen.add(key)
        when = day(row["date"])
        if when not in days or (previous and when < previous):
            raise ValueError("转让须在计息期内且按日期升序")
        previous = when
        src, dst = identifier(row["from"]), identifier(row["to"])
        if src == dst or src not in shares or dst not in shares:
            raise ValueError("转让双方须为不同的已登记贷款人")
        amount = number(row["share"])
        if not ZERO < amount <= ONE:
            raise ValueError("转让份额须大于 0 且不超过 1")
        events.setdefault(when, []).append((key, src, dst, amount))
    return shares, days, events


def calculate(data):
    with localcontext() as ctx:
        # 三个定点因子各最多 72 位，另留累计、除法和舍入空间。
        ctx.prec = 300
        ctx.rounding = ROUND_HALF_UP
        return accrue(*read_rows(data))


def accrue(shares, days, events):
    alerts, daily = [], []

    def check(key, stage):
        if shares[key] < ZERO:
            alerts.append(dict(level="CRITICAL", code="NEGATIVE_SHARE",
                               message=f"{stage} 贷款人 {key} 份额为 {plain(shares[key])}"))

    # 转让等额借贷，份额合计在整个期间保持不变。
    total = sum(shares.values(), ZERO)
    if total != ONE:
        alerts.append(dict(level="CRITICAL", code="NONUNIT_TOTAL",
                           message=f"初始份额合计 {plain(total)}，应为 1"))
    for key in shares:
        check(key, "期初")
    numerators = dict.fromkeys(shares, ZERO)
    facility = ZERO
    for when, (principal, rate) in days.items():
        applied = []
        for event, src, dst, amount in events.get(when, ()):
            shares[src] -= amount
            shares[dst] += amount
            check(src, f"{when} 转让 {event} 后")
            applied.append(event)
        base = principal * rate
        facility += base
        allocations = []
        for key, share in shares.items():
            part = base * share
            numerators[key] += part
            allocations.append(dict(id=key, share=plain(share), interest=money(part / BASIS)))
        daily.append(dict(date=when.isoformat(), principal=plain(principal),
                          annual_rate=plain(rate), transfer_ids=applied,
                          facility_interest=money(base / BASIS), allocations=allocations))

    lenders = [dict(id=k, closing_share=plain(shares[k]), interest=money(v / BASIS))
               for k, v in numerators.items()]
    interest = money(facility / BASIS)
    allocated = sum((D(row["interest"]) for row in lenders), ZERO)
    residual = D(interest) - allocated
    if residual and not alerts:
        alerts.append(dict(level="WARNING", code="ROUNDING_RESIDUAL",
                           message=f"舍入尾差 {money(residual)} 元，待人工处理"))
    return dict(title=TITLE, policy="拟议 / PENDING_POLICY_PARAM",
                disclaimer="仅作辅助测算，须人工复核，不构成最终审计意见。份额冲突时不可结算。",
                share_total=plain(total), daily=daily, lenders=lenders,
                facility_interest=interest, lender_total=money(allocated),
                residual=money(residual), alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], r["policy"], "",
             "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** `{a['code']}` `{a['message']}`" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 逐日计息（Actual/360，元）", "", "日金额仅展示，期末统一舍入。", "",
              "|日期|当日转让|本金|年利率|整笔利息|贷款人|生效份额|分得利息|",
              "|---|---|---:|---:|---:|---|---:|---:|"]
    for d in r["daily"]:
        events = d["transfer_ids"]
        transfers = " ".join([f"{len(events)} 笔"] + [f"`{key}`" for key in events])
        for a in d["allocations"]:
            lines.append(f"|{d['date']}|{transfers}|{d['principal']}|{d['annual_rate']}|"
                         f"{d['facility_interest']}|`{a['id']}`|{a['share']}|{a['interest']}|")
    lines += ["", "## 全期对账（元）", "", "|贷款人|期末份额|全期利息|", "|---|---:|---:|"]
    lines.extend(f"|`{a['id']}`|{a['closing_share']}|{a['interest']}|" for a in r["lenders"])
    lines += ["", f"份额合计 {r['share_total']}，整笔利息 {r['facility_interest']}，"
              f"贷款人合计 {r['lender_total']}，差额（整笔减合计）{r['residual']}。"]
    return "\n".join(lines)


def build_demo_data():
    return dict(lenders=[dict(id="A", share="0.6"), dict(id="B", share="0.4")],
                transfers=[{"id": key, "date": when, "from": "A", "to": "B", "share": amount}
                           for key, when, amount in [("T1", "2026-03-02", "0.2"),
                                                     ("T2", "2026-03-03", "0.45")]],
                daily=[dict(date=when, principal="9000100", annual_rate="0.045")
                       for when in ("2026-03-01", "2026-03-02", "2026-03-03")])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="份额冲突返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            if args.input == "-":
                if hasattr(sys.stdin, "buffer"):
                    raw = sys.stdin.buffer.read().decode("utf-8-sig")
                else:
                    raw = sys.stdin.read().removeprefix("\ufeff")
            else:
                raw = Path(args.input).read_text(encoding="utf-8-sig")
            data = load_json(raw)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
