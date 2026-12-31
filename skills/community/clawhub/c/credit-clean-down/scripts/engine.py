#!/usr/bin/env python3
"""授信连续清偿期核验。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "授信连续清偿期核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核验，不构成最终审计结论。"
ZERO = Decimal("0")
ONE = Decimal("1")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("须提供十进制数")
    if isinstance(value, Decimal):
        n = value
    else:
        token = str(value)
        if not re.fullmatch(r"-?[0-9]{1,60}(?:\.[0-9]{1,30})?", token):
            raise ValueError("须用普通十进制，整数最多60位，小数最多30位")
        n = Decimal(token)
    if not n.is_finite() or n < ZERO or n.adjusted() >= 60 or n.as_tuple().exponent < -30:
        raise ValueError("数值须非负且在精度范围内")
    return n if n else ZERO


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


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"对象字段必须恰为 {keys}")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def money(n):
    return format(n.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), "f")


def check_window(row, positions, daily):
    start, end = day(row["start"]), day(row["end"])
    if start > end or start not in positions or end not in positions:
        raise ValueError("窗口倒置或日历未完整覆盖窗口")
    required = number(row["required_days"])
    if (required < ONE or required != required.to_integral_value()
            or required > Decimal((end - start).days) + ONE):
        raise ValueError("要求天数须为窗口长度以内的正整数")

    run = longest = ZERO
    first = None
    for i in range(positions[start], positions[end] + 1):
        item = daily[i]
        if not item["within_ceiling"]:
            run = ZERO
            continue
        if run == ZERO:
            run_start = item["date"]
        run += ONE
        longest = max(longest, run)
        if first is None and run == required:
            first = dict(start=run_start, end=item["date"])
    return dict(id=row["id"], start=row["start"], end=row["end"],
                required_days=int(required), longest_days=int(longest), first_span=first,
                missing_days=int(max(ZERO, required - longest)),
                status="PASS" if first else "CRITICAL")


def calculate(data):
    fields(data, "ceiling daily windows")
    for key in ("daily", "windows"):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"{key} 须为非空数组")
    # 60 位整数和 30 位小数可精确相减，另留舍入进位空间。
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        ceiling = number(data["ceiling"])
        daily, positions = [], {}
        previous = None
        for row in data["daily"]:
            fields(row, "date draw excluded")
            current = day(row["date"])
            if previous is not None and (current - previous).days != 1:
                raise ValueError("日历须逐日递增，不得缺日、重复或倒序")
            previous = current
            draw, excluded = number(row["draw"]), number(row["excluded"])
            if excluded > draw:
                raise ValueError(f"{current} 排除额超过用信额")
            net = draw - excluded
            positions[current] = len(daily)
            daily.append(dict(date=row["date"], draw=money(draw), excluded=money(excluded),
                              net=money(net), within_ceiling=net <= ceiling))

        windows, ids = [], set()
        previous_start = None
        for row in data["windows"]:
            fields(row, "id start end required_days")
            label = row["id"]
            if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,64}", label):
                raise ValueError("窗口编号无效")
            if label in ids:
                raise ValueError("窗口编号重复")
            ids.add(label)
            result = check_window(row, positions, daily)
            if previous_start and result["start"] < previous_start:
                raise ValueError("窗口须按起日升序排列")
            previous_start = result["start"]
            windows.append(result)
        status = "CRITICAL" if any(w["status"] == "CRITICAL" for w in windows) else "PASS"
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, ceiling=money(ceiling),
                    status=status, windows=windows, daily=daily)


def build_demo_data():
    return dict(ceiling="100000", daily=[
        dict(date="2026-04-01", draw=120000, excluded=20000),
        dict(date="2026-04-02", draw=95000, excluded=0),
        dict(date="2026-04-03", draw=105000, excluded=0),
        dict(date="2026-04-04", draw=80000, excluded=0)],
        windows=[dict(id="A", start="2026-04-01", end="2026-04-03", required_days=2),
                 dict(id="B", start="2026-04-02", end="2026-04-04", required_days=2)])


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"总评 **{report['status']}**。净用信上限 {report['ceiling']}。"
             f"上限及各窗口要求均为{POLICY}。", "", "## 窗口核验", "",
             "|编号|起日|止日|要求天数|最长连续天数|首次达标区间|缺口天数|结果|",
             "|---|---|---|---:|---:|---|---:|---|"]
    for w in report["windows"]:
        span = w["first_span"]
        interval = f"{span['start']} 至 {span['end']}" if span else "未达标"
        lines.append(f"|`{w['id']}`|{w['start']}|{w['end']}|{w['required_days']}|"
                     f"{w['longest_days']}|{interval}|{w['missing_days']}|{w['status']}|")
    lines += ["", "## 逐日核对", "", "按未舍入金额比较，展示金额四舍五入至两位小数。", "",
              "|日期|用信额|可排除额|净用信额|不超过上限|", "|---|---:|---:|---:|---|"]
    for d in report["daily"]:
        lines.append(f"|{d['date']}|{d['draw']}|{d['excluded']}|{d['net']}|"
                     f"{'是' if d['within_ceiling'] else '否'}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="未达标时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
