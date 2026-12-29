#!/usr/bin/env python3
"""可转债强赎窗口复核。"""
import argparse
import json
import re
import sys
from collections import deque
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "可转债强赎窗口复核"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助复核，非最终审计结论，不构成强赎决定或投资建议。"
ZERO = D(0)
ONE = D(1)


def number(value, key, allow_zero=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:[.][0-9]{1,18})?", token):
        raise ValueError(f"{key} 须为普通十进制，整数最多30位，小数最多18位")
    n = D(token)
    if n < ZERO or (not allow_zero and not n):
        raise ValueError(f"{key} 超出允许范围")
    return n or ZERO


def count(value, key):
    n = number(value, key)
    if n != n.to_integral_value():
        raise ValueError(f"{key} 须为正整数")
    return n


def raw_number(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token, "JSON 数值", allow_zero=True)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(text):
    return json.loads(text, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象必须且只能包含 {keys}")


def days(records, key=None):
    if not isinstance(records, list) or len(records) > 100000 or (not records and key != "close"):
        raise ValueError("数组最多十万项，仅 sessions 可为空")
    previous = ""
    for row in records:
        if key:
            fields(row, "date " + key)
        day = row["date"] if key else row
        if not isinstance(day, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
            raise ValueError("日期须为 YYYY-MM-DD")
        date.fromisoformat(day)
        if day <= previous:
            raise ValueError("日期重复或未严格递增")
        previous = day
        yield day


def display(n):
    return format(n.quantize(D("0.0001"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        # Each factor has at most 48 digits, so comparisons use the exact product.
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        return review(data)


def review(data):
    fields(data, "calendar sessions resets multiplier window required_hits")
    calendar = list(days(data["calendar"]))
    sessions = data["sessions"]
    session_dates = list(days(sessions, "close"))
    closes = dict(zip(session_dates, sessions, strict=True))
    if not closes.keys() <= set(calendar):
        raise ValueError("sessions 须为交易日历内的记录数组")
    resets = data["resets"]
    effective = list(days(resets, "price"))
    if effective[0] > calendar[0] or effective[-1] > calendar[-1]:
        raise ValueError("首日须有有效转股价，调整日期不得晚于日历末日")
    prices = [number(row["price"], "price") for row in resets]
    multiplier = number(data["multiplier"], "multiplier")
    window = count(data["window"], "window")
    required = count(data["required_hits"], "required_hits")
    alerts, rows = [], []
    if required > window:
        alerts.append(dict(level="CRITICAL", code="HITS_ABOVE_WINDOW", message="要求命中次数超过窗口长度"))

    first = None
    queue = deque()
    hits = ZERO
    index = 0
    has_full = False
    for day in calendar:
        while index + 1 < len(prices) and effective[index + 1] <= day:
            index += 1
        price = prices[index]
        threshold = price * multiplier
        row = dict(date=day, effective_date=effective[index], conversion_price=display(price),
                   threshold=display(threshold), close=None, hit=None, rolling_hits=None,
                   full=False, qualifies=False)
        rows.append(row)
        if day not in closes or closes[day]["close"] is None:
            alerts.append(dict(level="CRITICAL", code="MISSING_SESSION", message=f"{day} 缺少收盘价，窗口中断"))
            queue.clear()
            hits = ZERO
            continue

        close = number(closes[day]["close"], "close", allow_zero=True)
        hit = close >= threshold
        queue.append((day, hit))
        if hit:
            hits += ONE
        if len(queue) > window:
            _, expired = queue.popleft()
            if expired:
                hits -= ONE
        full = len(queue) == window
        has_full |= full
        qualifies = full and hits >= required
        row.update(close=display(close), hit=hit, rolling_hits=int(hits), full=full, qualifies=qualifies)
        if qualifies and first is None:
            first = dict(start=queue[0][0], end=day, hits=int(hits))

    if not has_full:
        alerts.append(dict(level="WARNING", code="NO_FULL_WINDOW", message="尚无数据完整的窗口"))
    return dict(skill_id="423_convertible_soft_call", policy=POLICY, disclaimer=NOTICE,
                multiplier=format(multiplier, "f"), window=int(window), required_hits=int(required),
                first_qualifying_window=first, rows=rows, alerts=alerts)


def build_demo_data():
    calendar = ["2025-03-03", "2025-03-04", "2025-03-05", "2025-03-06", "2025-03-07"]
    return dict(calendar=calendar, multiplier="1.3", window=3, required_hits=2,
                resets=[dict(date=calendar[0], price="10"), dict(date=calendar[2], price="9")],
                sessions=[dict(date=d, close=c) for d, c in zip(calendar, ["12", "13", "11.7", None, "12"])])


def render_markdown(r):
    first = r["first_qualifying_window"]
    summary = (f"{first['start']} 至 {first['end']}，命中 {first['hits']} 次" if first else "未发现")
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"参数（{r['policy']}）：倍数 {r['multiplier']}，窗口 {r['window']} 个交易日，至少命中 {r['required_hits']} 次。",
             "", f"首个可验证的达标完整窗口：{summary}。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 逐日复核", "", "价格展示四位小数，按未舍入值比较。", "",
              "|交易日|转股价生效日|转股价|门槛|收盘价|命中|滚动次数|完整|达标|", "|---|---|---:|---:|---:|---|---:|---|---|"]
    def cell(value):
        if value is None:
            return "—"
        if isinstance(value, bool):
            return "是" if value else "否"
        return str(value)

    for row in r["rows"]:
        lines.append("|" + "|".join(cell(v) for v in row.values()) + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == Path("-") else args.input.read_bytes()
            data = loads(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
