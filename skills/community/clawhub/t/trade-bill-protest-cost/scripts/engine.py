#!/usr/bin/env python3
"""票据追索链垫款核算。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "票据追索链垫款核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论或法律意见。"
ZERO = D("0")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class NumericToken(str):
    """Preserve lexical precision and distinguish numbers from quoted IDs."""


def plain_token(token):
    if "e" in token or "E" in token or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止指数及非有限数")
    return NumericToken(token)


def loads(raw):
    return json.loads(raw, parse_float=plain_token, parse_int=plain_token,
                      parse_constant=plain_token, object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象字段必须恰为 {keys}")


def identifier(value):
    if type(value) is not str or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", value):
        raise ValueError("标识须为 1 至 64 位汉字、英文字母、数字、下划线或短横线")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("日历日期无效") from None


def number(value, name):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{name} 须为十进制数")
    token = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{name} 须用普通十进制，整数最多 30 位，小数最多 12 位")
    n = D(token)
    if n < ZERO or (not n and name != "rate_pct"):
        raise ValueError(f"{name} 须为正数，年利率可为零")
    return n or ZERO


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        # Two 42-digit operands, calendar days and division by an integer basis.
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return ledger(data)


def ledger(data):
    fields(data, "unpaid_face dishonor_date basis settlements")
    principal = number(data["unpaid_face"], "unpaid_face")
    start = day(data["dishonor_date"])
    basis = number(data["basis"], "basis")
    if basis != basis.to_integral_value():
        raise ValueError("basis 须为正整数")
    settlements = data["settlements"]
    if not isinstance(settlements, list) or not settlements:
        raise ValueError("settlements 须为非空数组")
    rows, alerts = [], []
    ids, costs = set(), set()
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                  unpaid_face=money(principal), dishonor_date=start.isoformat(),
                  basis=int(basis), rows=rows, alerts=alerts)

    for item in settlements:
        fields(item, "id date rate_pct paid expenses")
        sid = identifier(item["id"])
        if sid in ids:
            raise ValueError("清偿 ID 重复")
        ids.add(sid)
        end = day(item["date"])
        rate = number(item["rate_pct"], "rate_pct")
        paid = number(item["paid"], "paid")
        if not isinstance(item["expenses"], list):
            raise ValueError("expenses 须为数组")

        def alert(level, code, message):
            alerts.append(dict(level=level, code=code, id=sid, message=message))

        if end < start:
            alert("CRITICAL", "REVERSED_DATE", f"清偿日 {end} 早于 {start}，跳过本笔")
        added, accepted = ZERO, []
        for cost in item["expenses"]:
            fields(cost, "id amount documented eligible")
            cid = identifier(cost["id"])
            amount = number(cost["amount"], "amount")
            if type(cost["documented"]) is not bool or type(cost["eligible"]) is not bool:
                raise ValueError("documented 与 eligible 须为布尔值")
            if cid in costs:
                alert("CRITICAL", "REUSED_COST", f"费用 {cid} 重复，未计入")
                continue
            if end < start:
                continue
            costs.add(cid)
            if not cost["documented"] or not cost["eligible"]:
                alert("WARNING", "EXCLUDED_COST", f"费用 {cid} 缺凭证或不合格，未计入")
                continue
            added += amount
            accepted.append(cid)
        if end < start:
            continue
        days = (end - start).days
        numerator = principal * rate * D(days)
        divisor = D("100") * basis
        interest = numerator / divisor
        claim = ((principal + added) * divisor + numerator) / divisor
        rows.append(dict(id=sid, start=start.isoformat(), date=end.isoformat(),
                         days=days, principal=money(principal),
                         rate_pct=format(rate.normalize(), "f"), interest=money(interest),
                         cost_ids=accepted, costs=money(added),
                         claim=money(claim), paid=money(paid)))
        principal, start = paid, end
    report["next_principal"] = money(principal)
    return report


def demo():
    cost = dict(id="凭证甲", amount="80", documented=True, eligible=True)
    return dict(unpaid_face="50000", dishonor_date="2026-01-01", basis=365,
                settlements=[
                    dict(id="甲", date="2026-01-11", rate_pct="3.65", paid=50130,
                         expenses=[cost]),
                    dict(id="乙", date="2026-01-21", rate_pct="3.65", paid=50180,
                         expenses=[cost, dict(cost, id="凭证乙", documented=False)]),
                    dict(id="丙", date="2026-01-20", rate_pct="3.65", paid=50180,
                         expenses=[])])


def markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"参数与规则均为{POLICY}。",
             f"拒付日 {r['dishonor_date']}，未付票面额 {r['unpaid_face']} 元，年基数 {r['basis']} 天。",
             "", "## 逐笔核算（元）", "",
             "|清偿编号|起日|清偿日|天数|本金|年利率%|单利|计入凭证|费用|追索额|实付|",
             "|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|"]
    for row in r["rows"]:
        cells = [row["id"], row["start"], row["date"], row["days"], row["principal"],
                 row["rate_pct"], row["interest"], "、".join(row["cost_ids"]) or "—",
                 row["costs"], row["claim"], row["paid"]]
        lines.append("|" + "|".join(map(str, cells)) + "|")
    lines.extend(["", f"下段本金 {r['next_principal']} 元。", "", "## 风险提示", ""])
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']}　{a['id']}　{a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = loads(raw.decode("utf-8-sig"))
        r = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(r, ensure_ascii=False, indent=2) if args.format == "json" else markdown(r))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in r["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
