#!/usr/bin/env python3
"""示踪剂衰变交接活度复核。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "示踪剂衰变交接活度复核"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助工具，须人工复核，不构成最终审核或放行依据。"
MEASURES = ("initial_activity", "half_life_hours", "elapsed_hours", "receipt_reading")
ZERO = D("0")
TWO = D("2")
STEP = D("0.000000000001")
REASONS = {
    "OK": "偏差在容差内（含等值）",
    "NONPOSITIVE_HALF_LIFE": "半衰期非正，未计算",
    "DEVIATION_EXCEEDED": "绝对偏差超过容差",
}


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 精度或格式无效")
        raw = format(value, "f")
    else:
        raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,12})?", raw):
        raise ValueError(f"{key} 限普通十进制，整数最多 18 位，小数最多 12 位")
    n = D(raw)
    if n < ZERO and key != "half_life_hours":
        raise ValueError(f"{key} 不可为负")
    return n or ZERO


def parse_numeric(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    if token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止非有限数")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=parse_numeric,
                      parse_int=parse_numeric, parse_constant=parse_numeric,
                      object_pairs_hook=unique_object)


def fields(obj, required):
    if not isinstance(obj, dict) or set(obj) != set(required):
        raise ValueError("字段须为 " + ", ".join(required))


def display(n):
    rounded = n.quantize(STEP, rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def review(row, tolerance, seen):
    fields(row, ("id", *MEASURES))
    identifier = row["id"]
    if not isinstance(identifier, str) or not re.fullmatch(
            r"[A-Za-z0-9一-鿿][A-Za-z0-9一-鿿_.-]{0,63}", identifier):
        raise ValueError("记录 id 无效")
    if identifier in seen:
        raise ValueError("记录 id 重复")
    seen.add(identifier)
    values = {key: number(row[key], key) for key in MEASURES}
    initial, half, elapsed, reading = values.values()
    result = {"id": identifier, **{key: display(n) for key, n in values.items()}}
    if half <= ZERO:
        code = "NONPOSITIVE_HALF_LIFE"
        result.update(elapsed_half_lives=None, expected_activity=None, absolute_deviation=None)
    else:
        periods = elapsed / half
        if periods > D("200"):
            # Below 10^-42 for all supported inputs. Only a zero reading and
            # zero tolerance can turn the omitted positive tail into a tie.
            expected = ZERO
            exceeded = reading > tolerance or (initial > ZERO and reading == tolerance == ZERO)
        else:
            expected = initial * TWO ** (-periods)
            exceeded = abs(reading - expected) > tolerance
        code = "DEVIATION_EXCEEDED" if exceeded else "OK"
        result.update(elapsed_half_lives=display(periods), expected_activity=display(expected),
                      absolute_deviation=display(abs(reading - expected)))
    result.update(level="OK" if code == "OK" else "CRITICAL", code=code, message=REASONS[code])
    return result


def calculate(data):
    fields(data, ("tolerance", "records"))
    rows = data["records"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("records 需要 1 至 1000 条记录")
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        tolerance = number(data["tolerance"], "tolerance")
        seen = set()
        records = [review(row, tolerance, seen) for row in rows]
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, tolerance=display(tolerance),
                    critical_count=sum(r["level"] == "CRITICAL" for r in records), records=records)


def build_demo_data():
    return dict(tolerance="2", records=[
        dict(id="样本-A", initial_activity=100, half_life_hours=6, elapsed_hours=6, receipt_reading=52),
        dict(id="样本-B", initial_activity=100, half_life_hours=6, elapsed_hours=3, receipt_reading=68),
        dict(id="样本-C", initial_activity=80, half_life_hours=0, elapsed_hours=2, receipt_reading=70),
    ])


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"绝对容差 {report['tolerance']}（{POLICY}），严重异常 {report['critical_count']} 条。",
             "活度与容差须同单位。判定使用未按展示位数舍入的值。", "",
             "|编号|初始活度|半衰期（小时）|经过小时|半衰期数|预计活度|接收读数|绝对偏差|级别|说明|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    keys = ("initial_activity", "half_life_hours", "elapsed_hours", "elapsed_half_lives",
            "expected_activity", "receipt_reading", "absolute_deviation", "level", "message")
    for row in report["records"]:
        cells = [row[k] or "—" for k in keys]
        lines.append(f"|{row['id']}|" + "|".join(cells) + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重异常时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md"
          else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["critical_count"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
