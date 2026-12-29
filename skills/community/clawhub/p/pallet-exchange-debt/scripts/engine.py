#!/usr/bin/env python3
"""托盘互换欠盘账龄结算。"""

import argparse
from collections import deque
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys

TITLE = "托盘互换欠盘账龄结算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作对账辅助工具，不构成最终审计或结算依据。"
ZERO = D("0")
CENT = D("0.01")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def token(raw):
    if "e" in raw or "E" in raw or len(raw) > 80:
        raise ValueError("禁止指数或过长数值")
    value = D(raw)
    if not value.is_finite():
        raise ValueError("禁止非有限值")
    return value


def decode(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    raw = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", raw):
        raise ValueError(f"{key} 格式无效或超出精度")
    n = D(raw)
    if n < ZERO or (key != "daily_hire" and n != n.to_integral_value()):
        raise ValueError(f"{key} 不得为负，数量和宽限天数须为整数")
    if key == "count" and not n:
        raise ValueError("数量必须为正")
    return n.normalize() if n else ZERO


def plain(n):
    return format(n, "f")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", value):
        raise ValueError("编号或盘型无效")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"对象字段须恰为 {names}")


def validate(data):
    fields(data, "cutoff policies issues returns")
    cutoff = day(data["cutoff"])
    for key in ("policies", "issues", "returns"):
        if not isinstance(data[key], list):
            raise ValueError(f"{key} 须为数组")
    if not data["policies"] or not (data["issues"] or data["returns"]):
        raise ValueError("至少需要一种盘型和一条流水")
    rates = {}
    for row in data["policies"]:
        fields(row, "type grace_days daily_hire")
        kind = identifier(row["type"])
        if kind in rates:
            raise ValueError("盘型策略重复")
        rates[kind] = number(row["grace_days"], "grace_days"), number(row["daily_hire"], "daily_hire")
    ids = set()
    events = []
    for source in ("issues", "returns"):
        last = date.min
        for row in data[source]:
            fields(row, "id type date count")
            rid, kind = identifier(row["id"]), identifier(row["type"])
            when = day(row["date"])
            if rid in ids or kind not in rates or when < last:
                raise ValueError(f"{source} 编号重复、盘型未配置或日期逆序")
            ids.add(rid)
            last = when
            events.append((when, source, rid, kind, number(row["count"], "count")))
    # 稳定排序保留同日先发后还及各数组原顺序。
    events.sort(key=lambda event: event[0])
    return cutoff, rates, events


def calculate(data):
    with localcontext() as ctx:
        # 数量与日租各至多 30 位整数，日期差至多 7 位，另留小数与汇总空间。
        ctx.prec = 110
        ctx.rounding = ROUND_HALF_UP
        cutoff, rates, events = validate(data)
        return settle(cutoff, rates, events)


def settle(cutoff, rates, events):
    queues = {kind: deque() for kind in rates}
    alerts, segments = [], []
    total = opened = matched = ZERO

    def bill(kind, issue_id, start, return_id, end, qty):
        nonlocal total, opened, matched
        grace, hire = rates[kind]
        age = D((end - start).days)
        days = max(ZERO, age - grace)
        fee = (qty * days * hire).quantize(CENT, rounding=ROUND_HALF_UP)
        total += fee
        if return_id is None:
            opened += qty
        else:
            matched += qty
        segments.append(dict(type=kind, issue_id=issue_id, issue_date=start.isoformat(),
                             return_id=return_id, end_date=end.isoformat(), count=plain(qty),
                             age_days=plain(age), billable_days=plain(days), fee=plain(fee)))

    for when, source, rid, kind, qty in events:
        queue = queues[kind]
        if when > cutoff:
            alerts.append(dict(level="WARNING", code="FUTURE_ROW", source=source,
                               id=rid, type=kind, date=when.isoformat(), count=plain(qty)))
        elif source == "issues":
            queue.append((rid, when, qty))
        else:
            while qty and queue:
                issue_id, start, balance = queue.popleft()
                used = min(qty, balance)
                bill(kind, issue_id, start, rid, when, used)
                qty -= used
                if balance > used:
                    queue.appendleft((issue_id, start, balance - used))
            if qty:
                alerts.append(dict(level="CRITICAL", code="UNMATCHED_RETURN", source=source,
                                   id=rid, type=kind, date=when.isoformat(), count=plain(qty)))
    for kind, queue in queues.items():
        for issue_id, start, balance in queue:
            bill(kind, issue_id, start, None, cutoff, balance)
    return dict(policy=POLICY, disclaimer=NOTICE, cutoff=cutoff.isoformat(),
                policies=[dict(type=k, grace_days=plain(g), daily_hire=plain(h))
                          for k, (g, h) in rates.items()],
                segments=segments, matched_count=plain(matched), open_count=plain(opened),
                total_fee=plain(total.quantize(CENT, rounding=ROUND_HALF_UP)), alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"截至 {r['cutoff']}，已核销 {r['matched_count']} 盘，欠盘 {r['open_count']} 盘，"
             f"分段计费合计 **{r['total_fee']} 元**。", "", "## 异常流水", ""]
    if not r["alerts"]:
        lines.append("无异常。")
    for a in r["alerts"]:
        label = "截止日后，已排除" if a["code"] == "FUTURE_ROW" else "归还余量无对应发出"
        lines.append(f"- **{a['level']}** {a['code']} {a['date']} {a['source']} "
                     f"`{a['id']}` 盘型 `{a['type']}`，{a['count']} 盘，{label}。")
    lines += ["", f"## 计费参数（{r['policy']}）", ""]
    for p in r["policies"]:
        lines.append(f"- `{p['type']}` 宽限 {p['grace_days']} 天，日租 {p['daily_hire']} 元/盘。")
    lines += ["", "## 核销与欠盘明细", "", "|盘型|发出单|发出日|归还单|止日|盘数|账龄天|计费天|费用（元）|",
              "|---|---|---|---|---|---:|---:|---:|---:|"]
    for s in r["segments"]:
        ret = f"`{s['return_id']}`" if s["return_id"] else "未还"
        lines.append(f"|`{s['type']}`|`{s['issue_id']}`|{s['issue_date']}|{ret}|{s['end_date']}|"
                     f"{s['count']}|{s['age_days']}|{s['billable_days']}|{s['fee']}|")
    return "\n".join(lines)


def demo():
    return dict(cutoff="2026-04-08",
                policies=[dict(type="A", grace_days=2, daily_hire="0.125"),
                          dict(type="B", grace_days=1, daily_hire="0.2")],
                issues=[dict(id="I1", type="A", date="2026-04-01", count=8),
                        dict(id="I2", type="B", date="2026-04-02", count=2),
                        dict(id="I3", type="A", date="2026-04-09", count=1)],
                returns=[dict(id="R1", type="A", date="2026-04-04", count=3),
                         dict(id="R2", type="B", date="2026-04-05", count=3)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
