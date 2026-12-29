#!/usr/bin/env python3
"""工业危废与固废转移联单辅助核对。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "工业危废/固废转移联单重量平衡核对、贮存超期红线与处置费合规审计器"
NOTICE = "仅供 EHS 辅助预检，不是主管部门申报或最终审计结论。阈值与许可依据须人工核实。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO = D("0")
HUNDRED = D("100")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段不符，必填 {required}，可选 {optional or '无'}")


def number(value, key, places=6, positive=False):
    require(not isinstance(value, bool) and isinstance(value, (str, int, D)),
            f"{key} 须为十进制数")
    if isinstance(value, str):
        require(re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", value), f"{key} 格式错误")
    n = D(value)
    require(n.is_finite() and ZERO <= n < D("1000000000000")
            and (not positive or n > ZERO)
            and n.as_tuple().exponent >= -places, f"{key} 越界或精度错误")
    return n if n else ZERO


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def day(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
            "日期应为 YYYY-MM-DD")
    return date.fromisoformat(value)


def token(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Z][A-Z0-9_-]{0,31}", value)
            and value not in ("NAN", "INFINITY"), "编号或类别格式无效")
    return value


def rows(data, key, required, optional="", identity="id"):
    items = data[key]
    require(isinstance(items, list) and len(items) <= 10000, f"{key} 数组无效")
    seen = set()
    for item in items:
        fields(item, required, optional)
        ident = token(item[identity])
        require(ident not in seen, f"{key} 编号重复")
        seen.add(ident)
        yield ident, item


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "start as_of capacity_t ledger batches permits manifests", "max_days tolerance_pct")
    start, end = day(data["start"]), day(data["as_of"])
    require(start <= end, "核对期间倒置")
    capacity = number(data["capacity_t"], "capacity_t", positive=True)
    limit = number(data.get("max_days", 365), "max_days", 0, True)
    tolerance = number(data.get("tolerance_pct", 1), "tolerance_pct")
    require(tolerance < HUNDRED, "容差须小于 100%")
    alerts = []
    result = dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, start=data["start"],
                  as_of=data["as_of"], capacity_t=plain(capacity), max_days=plain(limit),
                  tolerance_pct=plain(tolerance), ledger=[], batches=[], manifests=[], alerts=alerts)

    def flag(ref, code, message, level="CRITICAL"):
        alerts.append(dict(level=level, ref=ref, code=code, message=message))

    totals = {}
    for code, row in rows(data, "ledger", "code opening_t generated_t out_t closing_t", identity="code"):
        opening, generated, out, closing = (
            number(row[k], k) for k in ("opening_t", "generated_t", "out_t", "closing_t"))
        expected = opening + generated - out
        if expected != closing:
            flag(code, "BALANCE", "期初加产生减转出与期末不符")
        result["ledger"].append(dict(code=code, opening_t=plain(opening), generated_t=plain(generated),
                                     out_t=plain(out), closing_t=plain(closing),
                                     expected_t=plain(expected), delta_t=plain(closing - expected)))
        totals[code] = dict(out=out, closing=closing, shipped=ZERO, stock=ZERO)
    require(totals, "台账不能为空")

    for ident, row in rows(data, "batches", "id code generated_on weight_t", "extension_until"):
        code = token(row["code"])
        require(code in totals, "批次类别无对应台账")
        generated = day(row["generated_on"])
        require(generated <= end, "批次产生日晚于截止日")
        age = D((end - generated).days)
        weight = number(row["weight_t"], "weight_t", positive=True)
        totals[code]["stock"] += weight
        extension = None
        if "extension_until" in row:
            extension = day(row["extension_until"])
            require(D((extension - generated).days) > limit, "延期截止日须超过原期限")
        if age > limit:
            if extension and extension >= end:
                flag(ident, "EXTENDED", "已超过原期限，请复核延期许可", "WARNING")
            else:
                flag(ident, "OVERDUE", "贮存超期且无有效延期记录")
        result["batches"].append(dict(row, weight_t=plain(weight), age_days=plain(age)))

    permits = {}
    for ident, row in rows(data, "permits", "id role codes valid_from expires"):
        require(row["role"] in ("carrier", "disposer"), "许可角色错误")
        codes = row["codes"]
        require(isinstance(codes, list) and len(codes) <= 10000, "许可范围格式错误")
        scope = set(map(token, codes))
        require(len(scope) == len(codes), "许可类别重复")
        first, last = day(row["valid_from"]), day(row["expires"])
        require(first <= last, "许可有效期倒置")
        permits[ident] = (row["role"], scope, first, last)

    invoices = set()
    keys = "id code transferred_on shipped_t received_t carrier disposer rate invoice_id invoice_amount"
    for ident, row in rows(data, "manifests", keys):
        code = token(row["code"])
        require(code in totals, "联单类别无对应台账")
        when = day(row["transferred_on"])
        require(start <= when <= end, "转移日不在核对期间")
        shipped = number(row["shipped_t"], "shipped_t", positive=True)
        received = number(row["received_t"], "received_t")
        totals[code]["shipped"] += shipped
        gap = abs(received - shipped)
        if gap * HUNDRED > shipped * tolerance:
            flag(ident, "WEIGHT_GAP", "收发偏差超限，请排查偷倒、泄漏或称量异常")
        for role, label in (("carrier", "运输"), ("disposer", "处置")):
            permit = permits.get(token(row[role]))
            if not permit or permit[0] != role:
                flag(ident, "NO_PERMIT", label + "方缺少对应角色许可")
                continue
            _, scope, first, last = permit
            if code not in scope:
                flag(ident, "SCOPE", label + "许可未涵盖该类别")
            if not first <= when <= last:
                flag(ident, "VALIDITY", label + "许可在转移日已过期或未生效")
        invoice = token(row["invoice_id"])
        require(invoice not in invoices, "发票编号重复")
        invoices.add(invoice)
        rate = number(row["rate"], "rate", 2)
        amount = number(row["invoice_amount"], "invoice_amount", 2)
        due = (received * rate).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        if due != amount:
            flag(ident, "FEE", "发票金额与实收重量计费不符")
        result["manifests"].append(dict(row, shipped_t=plain(shipped), received_t=plain(received),
                                       gap_t=plain(gap), gap_pct=plain((gap * HUNDRED / shipped)
                                                                     .quantize(D("0.000000000000000001"))),
                                       rate=plain(rate), invoice_amount=plain(amount),
                                       due=plain(due), fee_delta=plain(amount - due)))

    for row in result["ledger"]:
        code = row["code"]
        t = totals[code]
        row.update(manifest_t=plain(t["shipped"]), batch_t=plain(t["stock"]))
        if t["out"] != t["shipped"]:
            flag(code, "OUT_TOTAL", "联单发出合计与台账转出不符")
        if t["closing"] != t["stock"]:
            flag(code, "STOCK_TOTAL", "在库批次合计与台账期末不符")
    closing = sum((t["closing"] for t in totals.values()), ZERO)
    stock = sum((t["stock"] for t in totals.values()), ZERO)
    result.update(closing_t=plain(closing), batch_t=plain(stock))
    if max(closing, stock) > capacity:
        flag("WAREHOUSE", "CAPACITY", "期末台账或批次总重超过仓库容量")
    return result


def build_demo_data():
    return dict(start="2025-01-01", as_of="2025-12-31", capacity_t=4,
                ledger=[dict(code="HW01", opening_t=5, generated_t=12, out_t=12, closing_t=5)],
                batches=[dict(id="B1", code="HW01", generated_on="2024-12-01", weight_t=3),
                         dict(id="B2", code="HW01", generated_on="2024-11-01", weight_t=2,
                              extension_until="2026-01-01")],
                permits=[dict(id=key, role=role, codes=["HW01"], valid_from="2025-01-01",
                              expires="2025-12-31") for key, role in (("C", "carrier"), ("D", "disposer"))],
                manifests=[dict(id="M1", code="HW01", transferred_on="2025-02-01", shipped_t=10,
                                received_t="9.9", carrier="C", disposer="D", rate=200,
                                invoice_id="I1", invoice_amount=1980),
                           dict(id="M2", code="HW01", transferred_on="2025-10-01", shipped_t=2,
                                received_t="1.9", carrier="C", disposer="D", rate=200,
                                invoice_id="I2", invoice_amount=400)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"{r['start']} 至 {r['as_of']}，重量单位吨，金额单位元。",
             f"参数均为{POLICY}。容差 {r['tolerance_pct']}%，贮存上限 {r['max_days']} 天，"
             f"容量 {r['capacity_t']} 吨。期末账面 {r['closing_t']} 吨，批次 {r['batch_t']} 吨。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} [`{a['ref']}`] {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")

    def cell(row, column):
        if column in ("id", "code", "carrier", "disposer", "invoice_id"):
            return f"`{row[column]}`"
        return row.get(column, "—")

    def table(key, heading, labels, columns):
        columns = columns.split()
        lines.extend(["", "## " + heading, "", "|" + labels + "|", "|" + "---|" * len(columns)])
        for row in r[key]:
            lines.append("|" + "|".join(cell(row, k) for k in columns) + "|")

    table("ledger", "分类台账", "类别|期初|产生|转出|联单发出|应存|期末|账差|批次",
          "code opening_t generated_t out_t manifest_t expected_t closing_t delta_t batch_t")
    table("batches", "期末在库", "批次|类别|产生日期|重量|天数|延期至",
          "id code generated_on weight_t age_days extension_until")
    table("manifests", "联单与处置费", "联单|类别|转移日|运输|处置|发出|实收|绝对差|偏差%|元/吨|发票|票额|应付|票差",
          "id code transferred_on carrier disposer shipped_t received_t gap_t gap_pct rate invoice_id invoice_amount due fee_delta")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 含重复字段")
    return obj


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
        if args.demo:
            data = build_demo_data()
        else:
            # Check before Path normalizes an explicit ./- to the stdin sentinel.
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_float=D, parse_int=D,
                              parse_constant=D, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
