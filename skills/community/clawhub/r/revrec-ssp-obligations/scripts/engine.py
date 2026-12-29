#!/usr/bin/env python3
"""按相对单独售价分摊交易对价，并按截止日核对累计收入。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "履约义务分摊与收入确认"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，须由专业人员复核，不构成最终审计结论。"
CENT = D("0.01")
ZERO = D("0.00")
ONE = D("1")
MAX_DETAILS = 100_000


def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def amount(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制金额")
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,2})?", str(value)):
        raise ValueError(f"{key} 最多24位整数、2位小数，禁用指数")
    n = D(value)
    if n < ZERO or (key == "ssp" and not n):
        raise ValueError("单独售价须为正，其余金额不得为负")
    return money(n.copy_abs())


def numeric_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁用指数")
    return amount(token, "金额")


def reject_constant(token):
    raise ValueError("禁用非有限数")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def read_input(path):
    raw = sys.stdin.buffer.read() if path == "-" else Path(path).read_bytes()
    return parse_json(raw.decode("utf-8-sig"))


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def obligation(row):
    fields(row, "id ssp method", "delivery_date start end booked_revenue")
    ident = row["id"]
    if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", ident):
        raise ValueError("义务 ID 无效")
    method = row["method"]
    if method == "delivery":
        fields(row, "id ssp method delivery_date", "booked_revenue")
        timing = dict(delivery_date=None if row["delivery_date"] is None
                      else day(row["delivery_date"]))
    elif method == "service":
        fields(row, "id ssp method start end", "booked_revenue")
        start, end = day(row["start"]), day(row["end"])
        if end < start:
            raise ValueError("服务结束日早于开始日")
        timing = dict(start=start, end=end, total_days=int(D((end - start).days) + ONE))
    else:
        raise ValueError("method 限 delivery 或 service")
    booked = amount(row["booked_revenue"], "booked_revenue") if "booked_revenue" in row else None
    return dict(id=ident, method=method, ssp=amount(row["ssp"], "ssp"),
                booked_revenue=booked, **timing)


def allocate(rows, price):
    total = sum((r["ssp"] for r in rows), ZERO)
    errors = {}
    for r in rows:
        numerator = price * r["ssp"]
        r["allocated"] = money(numerator / total)
        r["adjustment"] = ZERO
        # 同分母下直接比较未除的误差，避免舍入改变排序。
        errors[r["id"]] = numerator - r["allocated"] * total
    residual = price - sum((r["allocated"] for r in rows), ZERO)
    if residual:
        direction = ONE if residual > ZERO else -ONE
        ranked = sorted(rows, key=lambda r: (-direction * errors[r["id"]], r["id"]))
        for r in ranked[:int(abs(residual) / CENT)]:
            r["adjustment"] = direction * CENT
            r["allocated"] += r["adjustment"]
    return total


def recognize(row, cutoff):
    if row["method"] == "delivery":
        event = row["delivery_date"]
        return (row["allocated"] if event and event <= cutoff else ZERO), None
    elapsed = min(row["total_days"], max(ZERO, D((cutoff - row["start"]).days) + ONE))
    return money(row["allocated"] * elapsed / row["total_days"]), int(elapsed)


def schedule(rows, dates, price):
    allocated = sum((r["allocated"] for r in rows), ZERO)
    previous = dict.fromkeys((r["id"] for r in rows), ZERO)
    periods = []
    for cutoff in dates:
        details = []
        for r in rows:
            key = r["id"]
            cumulative, elapsed = recognize(r, cutoff)
            details.append(dict(id=key, elapsed_days=elapsed,
                                revenue=cumulative - previous[key], cumulative=cumulative,
                                unrecognized=r["allocated"] - cumulative))
            previous[key] = cumulative
        totals = {k: sum((item[k] for item in details), ZERO)
                  for k in ("revenue", "cumulative", "unrecognized")}
        if allocated != price or totals["cumulative"] + totals["unrecognized"] != allocated:
            raise ValueError("分摊或累计勾稽失败")
        periods.append(dict(cutoff=cutoff, details=details, **totals))
    return allocated, periods


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 90
        ctx.rounding = ROUND_HALF_UP
        fields(data, "consideration cutoffs obligations")
        price = amount(data["consideration"], "consideration")
        for key in ("cutoffs", "obligations"):
            if not isinstance(data[key], list) or not data[key]:
                raise ValueError(f"{key} 须为非空数组")
        if len(data["obligations"]) * len(data["cutoffs"]) > MAX_DETAILS:
            raise ValueError(f"义务数 × 截止日数不得超过 {MAX_DETAILS} 条明细")
        dates = [day(v) for v in data["cutoffs"]]
        if any(a >= b for a, b in zip(dates, dates[1:])):
            raise ValueError("截止日须严格递增")
        rows = sorted(map(obligation, data["obligations"]), key=lambda r: r["id"])
        if len({r["id"] for r in rows}) != len(rows):
            raise ValueError("义务 ID 重复")
        total = allocate(rows, price)
        allocated, periods = schedule(rows, dates, price)
        alerts = []
        for r, final in zip(rows, periods[-1]["details"]):
            if r["method"] == "delivery" and r["delivery_date"] is None:
                alerts.append(dict(id=r["id"], level="WARN", code="DELIVERY_PENDING",
                                   message="交付日期待核实，暂不确认。"))
            booked = r["booked_revenue"]
            r["variance"] = None if booked is None else booked - final["cumulative"]
            if r["variance"]:
                alerts.append(dict(id=r["id"], level="CRITICAL", code="BOOKED_CONFLICT",
                                   message=f"末期账面累计收入与测算相差 {r['variance']} 元。"))
        return dict(policy=POLICY, disclaimer=NOTICE, consideration=price, total_ssp=total,
                    allocated=allocated, obligations=rows, periods=periods, alerts=alerts)


def markdown_id(ident):
    # ID 校验已排除反引号、竖线和换行，可直接用行内代码保留下划线。
    return f"`{ident}`"


def markdown_lines(report):
    yield from (f"# {TITLE}", "", NOTICE, "", f"分摊、确认及差异规则均为{POLICY}。金额单位为元。",
                "", f"交易对价 {report['consideration']}，单独售价合计 {report['total_ssp']}，"
                f"分摊合计 {report['allocated']}。", "", "## 风险提示", "")
    for a in report["alerts"]:
        yield f"- **{a['level']}** {a['code']} {markdown_id(a['id'])}　{a['message']}"
    if not report["alerts"]:
        yield "无预警。"
    yield from ("", "## 分摊与末期核对", "", "|义务|交付日或服务期|单独售价|尾差调整|分摊额|账面累计|账面减测算|",
                "|---|---|---:|---:|---:|---:|---:|")
    for r in report["obligations"]:
        timing = (r["delivery_date"] or "待核实") if r["method"] == "delivery" else (
            f"{r['start']} 至 {r['end']}（{r['total_days']} 天）")
        booked = "—|—" if r["booked_revenue"] is None else f"{r['booked_revenue']}|{r['variance']}"
        yield f"|{markdown_id(r['id'])}|{timing}|{r['ssp']}|{r['adjustment']}|{r['allocated']}|{booked}|"
    yield from ("", "## 收入确认计划", "", "|截止日|义务|已服务天数|本期收入|累计收入|未确认对价|",
                "|---|---|---:|---:|---:|---:|")
    for p in report["periods"]:
        for item in p["details"]:
            days = item["elapsed_days"]
            yield (f"|{p['cutoff']}|{markdown_id(item['id'])}|{days if days is not None else '—'}|"
                   f"{item['revenue']}|{item['cumulative']}|{item['unrecognized']}|")
        yield f"|{p['cutoff']}|**合计**|—|{p['revenue']}|{p['cumulative']}|{p['unrecognized']}|"


def render_markdown(report):
    return "\n".join(markdown_lines(report))


def build_demo_data():
    return dict(consideration="9000", cutoffs=["2026-04-15", "2026-04-30"], obligations=[
        dict(id="设备", method="delivery", ssp="6000", delivery_date="2026-04-10", booked_revenue="5400"),
        dict(id="维保", method="service", ssp="3000", start="2026-04-01", end="2026-04-30",
             booked_revenue="2800"),
        dict(id="配件", method="delivery", ssp="1000", delivery_date=None)])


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
        report = calculate(build_demo_data() if args.demo else read_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    if args.format == "json":
        json.dump(report, sys.stdout, default=str, ensure_ascii=False, indent=2)
        print()
    else:
        for line in markdown_lines(report):
            print(line)
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
