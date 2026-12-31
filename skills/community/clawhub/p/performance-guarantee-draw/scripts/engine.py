#!/usr/bin/env python3
"""单份履约保函的分次减额、索付预留与付款复核。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "履约保函分次减额与索付复核"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助工具，不构成最终审计结论或付款指令。"
ZERO = D("0")
KINDS = {"release": "减额", "demand": "索付", "payment": "付款"}


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值须为普通十进制数字或数字串")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError("十进制数无效")
        raw = format(value, "f")
    else:
        raw = str(value)
    if "e" in raw or "E" in raw or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,39})(?:\.[0-9]{1,12})?", raw):
        raise ValueError("仅接受普通十进制，整数至多40位，小数至多12位")
    n = D(raw)
    if n < ZERO:
        raise ValueError("数值不能为负")
    return n if n else ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_float=number, parse_int=number, parse_constant=number,
                      object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"字段须恰为 {names}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", value):
        raise ValueError("编号须为1至64位汉字、英文字母、数字、下划线或短横线")
    return value


def validate(row):
    common = "id date seq type amount"
    extra = {"release": "effective", "demand": "valid", "payment": "demand_id"}
    if not isinstance(row, dict) or row.get("type") not in tuple(KINDS):
        raise ValueError("type 须为 release、demand 或 payment")
    key = extra[row["type"]]
    fields(row, f"{common} {key}")
    identifier(row["id"])
    if key == "demand_id":
        identifier(row[key])
    elif type(row[key]) is not bool:
        raise ValueError(f"{key} 必须是布尔值")
    day = row["date"]
    if not isinstance(day, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
        raise ValueError("日期格式须为 YYYY-MM-DD")
    date.fromisoformat(day)
    seq = number(row["seq"])
    if seq != seq.to_integral_value():
        raise ValueError("seq 须为非负整数")
    amount = number(row["amount"])
    if not amount:
        raise ValueError("事件金额须大于零")
    return (day, int(seq)), amount


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        # All balances are bounded by opening_limit (40 + 12 digits).
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return ledger(data)


def ledger(data):
    fields(data, "opening_limit events")
    opening = free = number(data["opening_limit"])
    if not isinstance(data["events"], list):
        raise ValueError("events 须为数组")
    released = reserved = drawn = ZERO
    holds = {}
    seen = set()
    previous = None
    rows, alerts = [], []

    def balances():
        return dict(released=money(released), reserved=money(reserved),
                    drawn=money(drawn), free=money(free))

    for index, row in enumerate(data["events"], 1):
        try:
            order, amount = validate(row)
        except ValueError as exc:
            raise ValueError(f"第{index}笔 {exc}") from exc
        eid, kind = row["id"], row["type"]
        if eid in seen:
            raise ValueError(f"第{index}笔编号重复")
        if previous is not None and order <= previous:
            raise ValueError(f"第{index}笔日期与同日序号须严格递增")
        seen.add(eid)
        previous = order
        applied = ZERO
        issue = None
        if kind == "release":
            if not row["effective"]:
                issue = ("WARNING", "INEFFECTIVE_RELEASE", "减额未生效")
            elif amount > free:
                issue = ("CRITICAL", "OVER_RELEASE", "减额超过可用余额，整笔暂不入账")
            else:
                applied = amount
                released += applied
                free -= applied
        elif kind == "demand":
            if not row["valid"]:
                issue = ("WARNING", "INVALID_DEMAND", "索付未确认有效，不予预留")
            else:
                applied = min(amount, free)
                if applied < amount:
                    issue = ("WARNING", "SHORTFALL", "可用余额不足，按余额预留")
                reserved += applied
                free -= applied
            holds[eid] = applied
        else:
            link = row["demand_id"]
            if link not in holds:
                raise ValueError(f"第{index}笔须关联此前的索付")
            if amount > holds[link]:
                issue = ("CRITICAL", "OVER_PAYMENT", "付款超过本笔索付剩余预留，整笔暂不入账")
            else:
                applied = amount
                holds[link] -= applied
                reserved -= applied
                drawn += applied
        if issue:
            level, code, message = issue
            alerts.append(dict(id=eid, level=level, code=code, message=message))
        if min(free, reserved, drawn, released) < ZERO or free + reserved + drawn + released != opening:
            raise ValueError("额度勾稽失败")
        rows.append(dict(row, seq=order[1], amount=money(amount), applied=money(applied),
                         unapplied=money(amount - applied), **balances()))
    if sum(holds.values(), ZERO) != reserved:
        raise ValueError("预留明细勾稽失败")
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, opening_limit=money(opening),
                closing=balances(), reservations={k: money(v) for k, v in holds.items()},
                ledger=rows, alerts=alerts)


def build_demo_data():
    return dict(opening_limit="500000", events=[
        dict(id="R1", date="2026-01-05", seq=1, type="release", amount=100000, effective=True),
        dict(id="D1", date="2026-02-10", seq=1, type="demand", amount=250000, valid=True),
        dict(id="P1", date="2026-02-10", seq=2, type="payment", amount=80000, demand_id="D1"),
        dict(id="R2", date="2026-02-11", seq=1, type="release", amount=160000, effective=True),
        dict(id="D2", date="2026-02-11", seq=2, type="demand", amount=200000, valid=True),
        dict(id="P2", date="2026-02-12", seq=1, type="payment", amount=180000, demand_id="D1"),
    ])


def render_markdown(r):
    b = r["closing"]
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", "## 期末勾稽（元）", "",
             f"期初 {r['opening_limit']}，累计减额 {b['released']}，剩余预留 {b['reserved']}，"
             f"累计已付 {b['drawn']}，可用 {b['free']}。",
             "按原值复核，分项独立四舍五入至分，展示合计可能有尾差。", "",
             "## 逐笔台账", "",
             "|日期|序号|编号|事项|关联索付|申报|入账|未入账|累计减额|预留|已付|可用|",
             "|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for item in r["ledger"]:
        cells = [item["date"], str(item["seq"]), item["id"], KINDS[item["type"]],
                 item.get("demand_id", "—")]
        cells.extend(item[k] for k in ("amount", "applied", "unapplied", "released",
                                      "reserved", "drawn", "free"))
        lines.append("|" + "|".join(cells) + "|")
    lines += ["", "## 各索付剩余预留", ""]
    lines.extend(f"- {k}　{v}" for k, v in r["reservations"].items())
    if not r["reservations"]:
        lines.append("无索付。")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['id']}　{a['code']}　{a['message']}" for a in r["alerts"])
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
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = loads(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
