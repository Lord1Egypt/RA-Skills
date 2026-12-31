#!/usr/bin/env python3
"""亏损回购批次计税基础调整。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "亏损回购批次计税基础调整"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或税务意见。"
ZERO = D("0")


def token(raw):
    if "e" in raw.lower() or not re.fullmatch(r"-?[0-9]{1,60}(?:\.[0-9]{1,60})?", raw):
        raise ValueError("仅接受普通十进制数，整数和小数部分各最多 60 位")
    return D(raw)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = token(str(value)) if not isinstance(value, D) else value
    if (not n.is_finite() or n.adjusted() >= 60 or n.as_tuple().exponent < -60
            or n < ZERO or (key == "shares" and not n)):
        raise ValueError(f"{key} 超出允许范围，股数须为正，其余数值须非负")
    return n or ZERO


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"对象字段须为 {keys}")


def lots(rows, key, seen):
    if not isinstance(rows, list):
        raise ValueError("批次须为数组")
    result = []
    for row in rows:
        fields(row, "id date shares " + key)
        label = row["id"]
        if (not isinstance(label, str) or not label or label.strip() != label
                or not label.isprintable() or label in seen):
            raise ValueError("批次 ID 无效或重复")
        seen.add(label)
        day = row["date"]
        if not isinstance(day, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
            raise ValueError("日期须为 YYYY-MM-DD")
        result.append((date.fromisoformat(day), label, number(row["shares"], "shares"),
                       number(row[key], key)))
    return sorted(result)


def count(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    fields(data, "window_days sales replacements")
    window = number(data["window_days"], "window_days")
    if window != window.to_integral_value():
        raise ValueError("窗口天数须为整数")
    seen = set()
    sales = lots(data["sales"], "unit_loss", seen)
    buys = lots(data["replacements"], "cost", seen)
    if not sales:
        raise ValueError("至少需要一个卖出批次")
    with localcontext() as ctx:
        # Two 120-digit operands plus room for accumulation across all list entries.
        ctx.prec = 270
        ctx.rounding = ROUND_HALF_UP
        return allocate(sales, buys, window)


def allocate(sales, buys, window):
    remaining = [b[2] for b in buys]
    additions = [ZERO] * len(buys)
    matches, sold, adjusted, alerts = [], [], [], []
    matched = unmatched = ZERO
    cursor = 0
    for day, sid, shares, loss in sales:
        left = shares
        # Both window endpoints advance monotonically with sorted sale dates.
        while left and loss and cursor < len(buys):
            bought, bid, _, _ = buys[cursor]
            gap = D((bought - day).days)
            if gap < -window:
                cursor += 1
                continue
            if gap > window:
                break
            used = min(left, remaining[cursor])
            amount = used * loss
            remaining[cursor] -= used
            left -= used
            additions[cursor] += amount
            matches.append(dict(sale_id=sid, replacement_id=bid, shares=count(used),
                                loss=money(amount)))
            if not remaining[cursor]:
                cursor += 1
        increase = (shares - left) * loss
        matched += increase
        unmatched += left * loss
        sold.append(dict(id=sid, date=day.isoformat(), shares=count(shares),
                         matched_shares=count(shares - left), unmatched_shares=count(left),
                         matched_loss=money(increase), unmatched_loss=money(left * loss)))
        if increase:
            alerts.append(dict(level="CRITICAL", sale_id=sid, message="匹配亏损为正，请复核基础调整。"))
    for (day, bid, shares, cost), unused, extra in zip(buys, remaining, additions):
        adjusted.append(dict(id=bid, date=day.isoformat(), shares=count(shares),
                             unused_shares=count(unused), cost=money(cost),
                             basis_increase=money(extra), adjusted_basis=money(cost + extra)))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, window_days=count(window),
                sales=sold, replacements=adjusted, matches=matches, alerts=alerts,
                matched_loss=money(matched), unmatched_loss=money(unmatched))


def build_demo_data():
    return dict(window_days=30, sales=[
        dict(id="S2", date="2026-06-12", shares=50, unit_loss="1.25"),
        dict(id="S1", date="2026-06-10", shares=80, unit_loss="2.50")],
        replacements=[dict(id="R1", date="2026-06-15", shares=100, cost=3200),
                      dict(id="R2", date="2026-08-01", shares=40, cost=1280)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"前后各 {r['window_days']} 天（含端点），窗口与复核规则均为{POLICY}。",
             f"匹配亏损 {r['matched_loss']}，未匹配亏损 {r['unmatched_loss']}。", "", "## 复核提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **CRITICAL** {escape(a['sale_id'])} {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")

    def table(title, key, headers, columns):
        lines.extend(["", "## " + title, "", "|" + headers + "|",
                      "|" + "---|" * len(columns.split())])
        for row in r[key]:
            lines.append("|" + "|".join(escape(row[c]) for c in columns.split()) + "|")

    table("卖出批次", "sales", "编号|日期|股数|匹配股数|未匹配股数|匹配亏损|未匹配亏损",
          "id date shares matched_shares unmatched_shares matched_loss unmatched_loss")
    table("匹配明细", "matches", "卖出|回购|股数|亏损", "sale_id replacement_id shares loss")
    table("回购基础", "replacements", "编号|日期|股数|未用股数|原总成本|调增|调整后总基础",
          "id date shares unused_shares cost basis_increase adjusted_basis")
    return "\n".join(lines)


def escape(value):
    return re.sub(r"([\\|&<>_*~\[\]\x60])", r"\\\1", value)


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
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
