#!/usr/bin/env python3
"""看板循环卡数与在途量测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "看板循环卡数与在途量测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，须人工复核，不构成最终审计结论。"
FIELDS = ("hourly_demand", "refill_hours", "return_hours", "buffer_fraction", "bin_size")
ZERO, ONE = D("0"), D("1")
DEMO = {"loops": [
    dict(id="A", hourly_demand="36", refill_hours="1.5", return_hours="0.5",
         buffer_fraction="0.15", bin_size="20"),
    dict(id="B", hourly_demand="12", refill_hours="1", return_hours="0",
         buffer_fraction="0.1", bin_size="0"),
    dict(id="C", hourly_demand="8", refill_hours="-1", return_hours="2",
         buffer_fraction="0", bin_size="4"),
]}


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值类型无效")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError("十进制精度无效")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,12})?", token):
        raise ValueError("须使用普通十进制数，整数最多30位，小数最多12位")
    return D(token) or ZERO


def numeric_token(token):
    if "e" in token.lower():
        raise ValueError("不接受科学计数法")
    return number(token)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("JSON 字段重复")
        obj[key] = value
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=numeric_token, parse_int=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def display(value):
    rounded = value.quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def measure(row, alerts):
    key = row["id"]
    demand, refill, back, buffer, size = (number(row[k]) for k in FIELDS)
    if demand < ZERO or buffer < ZERO or size < ZERO:
        raise ValueError("需求、缓冲比例和箱容量不得为负")
    blocked = False
    for field, value in (("bin_size", size), ("refill_hours", refill), ("return_hours", back)):
        if value < ZERO or (field == "bin_size" and not value):
            message = "箱容量必须大于零" if field == "bin_size" else "时长不得为负"
            alerts.append(dict(id=key, level="CRITICAL", field=field, message=message))
            blocked = True
    if blocked:
        return dict(id=key, status="CRITICAL")

    hours = refill + back
    transit = hours * demand
    target = transit * (ONE + buffer)
    lower = target // size
    candidates = []
    for count in (lower, lower + ONE):
        capacity = count * size
        candidates.append(dict(cards=format(count, "f"), capacity=display(capacity),
                               covers=capacity >= target))
    selected = next(item for item in candidates if item["covers"])
    surplus = D(selected["cards"]) * size - target
    return dict(id=key, status="OK", loop_hours=display(hours), in_transit=display(transit),
                buffered_demand=display(target), candidates=candidates,
                min_cards=selected["cards"], capacity=selected["capacity"], surplus=display(surplus))


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"loops"}:
        raise ValueError("顶层仅允许 loops")
    if not isinstance(data["loops"], list) or not data["loops"]:
        raise ValueError("loops 必须为非空数组")
    seen, results, alerts = set(), [], []
    with localcontext() as ctx:
        # 三个至多 42 位的因子及加法进位，另留整箱乘积和输出余量。
        ctx.prec = 180
        ctx.rounding = ROUND_HALF_UP
        for row in data["loops"]:
            if not isinstance(row, dict) or set(row) != {"id", *FIELDS}:
                raise ValueError("循环字段缺失或多余")
            key = row["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", key):
                raise ValueError("循环 ID 无效")
            if key in seen:
                raise ValueError("循环 ID 重复")
            seen.add(key)
            results.append(measure(row, alerts))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results, alerts=alerts)


def markdown(report):
    lines = [f"# {TITLE}", "", f"缓冲比例等参数为{POLICY}。{NOTICE}", "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** `{a['id']}` · `{a['field']}` {a['message']}，暂停该循环测算。")
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 循环测算", "", "|循环|闭环小时|在途量|含缓冲需求|最少卡数|覆盖量|余量|",
              "|---|---:|---:|---:|---:|---:|---:|"]
    checks = ["", "## 相邻卡数校验", "", "按未舍入需求判断覆盖，数量最多显示六位小数。", ""]
    for r in report["results"]:
        if r["status"] == "OK":
            lines.append(("|`{id}`|{loop_hours}|{in_transit}|{buffered_demand}|"
                          "{min_cards}|{capacity}|{surplus}|").format(**r))
            for c in r["candidates"]:
                verdict = "覆盖" if c["covers"] else "不足"
                checks.append(f"- `{r['id']}` {c['cards']} 卡，容量 {c['capacity']}，{verdict}")
    return "\n".join(lines + checks)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("命令行参数无效，请查看 --help")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    try:
        args = parser.parse_args(argv)
        data = DEMO if args.demo else load_json(args.input.read_text(encoding="utf-8"))
        report = calculate(data)
        print(markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        return 2 if args.strict_exit and report["alerts"] else 0
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError, DecimalException):
        print("输入错误：无法读取文件或 JSON 数据无效", file=sys.stderr)
    except ValueError as error:
        print(f"输入错误：{error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
