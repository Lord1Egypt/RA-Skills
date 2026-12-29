#!/usr/bin/env python3
"""双向变动保证金追缴复核。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "双向变动保证金追缴复核"
NOTICE = "仅供辅助复核，不构成最终审计结论或划款指令。"
PENDING = "拟议 / PENDING_POLICY_PARAM"
ZERO = Decimal("0")
REQUIRED = {"set_id", "currency", "marks", "collateral", "receive_threshold",
            "post_threshold", "minimum", "lot_size"}


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,59})(?:\.[0-9]{1,60})?", str(value)):
        raise ValueError(f"{key} 格式无效，整数和小数部分各限 60 位")
    amount = Decimal(value)
    return amount if amount else ZERO


def numeric_token(token):
    if "e" in token or "E" in token:
        raise ValueError("不支持科学计数法")
    # 保留原始拼写，让字段校验区分 JSON 数字与文本标识。
    number(token, "JSON 数字")
    return NumericToken(token)


class NumericToken(str):
    """保留小数原文，避免极小值被自动转为指数形式。"""


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def plain(value):
    if not value:
        return "0"
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def nonempty_list(values, key):
    if not isinstance(values, list) or not values:
        raise ValueError(f"{key} 须为非空数组")
    return values


def calculate_set(row):
    marks = nonempty_list(row["marks"], "marks")
    exposure = sum((number(mark, "marks") for mark in marks), ZERO)
    collateral = number(row["collateral"], "collateral")
    receive = number(row["receive_threshold"], "receive_threshold")
    post = number(row["post_threshold"], "post_threshold")
    minimum = number(row["minimum"], "minimum")
    lot = number(row["lot_size"], "lot_size")
    if min(receive, post, minimum) < ZERO or lot <= ZERO:
        raise ValueError("双向阈值及 minimum 须非负，lot_size 须为正")
    confirmed = row.get("thresholds_confirmed", False)
    if type(confirmed) is not bool:
        raise ValueError("thresholds_confirmed 须为布尔值")

    target = max(exposure - receive, ZERO) - max(-exposure - post, ZERO)
    gap = target - collateral
    if abs(gap) < minimum:
        transfer = ZERO
    else:
        units = (gap / lot).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        transfer = units * lot
    direction = "RECEIVE" if transfer > ZERO else "POST" if transfer < ZERO else "NONE"
    level = "CRITICAL" if transfer else "OK" if confirmed else "WARNING"
    return dict(set_id=row["set_id"], exposure=plain(exposure), collateral=plain(collateral),
                receive_threshold=plain(receive), post_threshold=plain(post),
                minimum=plain(minimum), lot_size=plain(lot),
                policy="CONFIRMED" if confirmed else PENDING, target=plain(target),
                gap=plain(gap), transfer=plain(transfer), direction=direction, level=level)


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"sets"}:
        raise ValueError("根对象仅接受 sets")
    results = []
    seen = set()
    currency = None
    with localcontext() as ctx:
        # 每项最多 60+60 位，加总最多再增 19 位。商的整数部分至多
        # 140 位，非半手时与半手的距离至少为 1/(2*10**120)。
        ctx.prec = 300
        ctx.rounding = ROUND_HALF_UP
        for row in nonempty_list(data["sets"], "sets"):
            if not isinstance(row, dict) or not REQUIRED <= row.keys() <= REQUIRED | {"thresholds_confirmed"}:
                raise ValueError("净额集字段缺失或多余")
            key = row["set_id"]
            if type(key) is not str or not re.fullmatch(r"[\w.-]+", key):
                raise ValueError("set_id 仅接受字母、数字、下划线、点和短横线")
            if key in seen:
                raise ValueError("set_id 重复")
            seen.add(key)
            code = row["currency"]
            if type(code) is not str or not re.fullmatch("[A-Z]{3}", code):
                raise ValueError("currency 须为三个大写英文字母")
            if currency is not None and code != currency:
                raise ValueError("不支持混合币种")
            currency = code
            results.append(calculate_set(row))
    levels = {item["level"] for item in results}
    level = next(name for name in ("CRITICAL", "WARNING", "OK") if name in levels)
    return dict(title=TITLE, disclaimer=NOTICE, currency=currency, level=level, sets=results)


def build_demo_data():
    base = dict(currency="CNY", receive_threshold=10000, post_threshold=8000,
                minimum=1000, lot_size=500)
    return {"sets": [
        dict(base, set_id="A", marks=[32000, -5000], collateral=5250),
        dict(base, set_id="B", marks=[-20000], collateral=-6000, thresholds_confirmed=True),
        dict(base, set_id="C", marks=[9500], collateral=0, thresholds_confirmed=True),
        dict(base, set_id="D", marks=[10500], collateral=0),
    ]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"币种 {report['currency']}，综合等级 **{report['level']}**。正数为收取，负数为缴付。",
             "", "## 追缴复核", "",
             "|净额集|敞口|目标|已有担保品|原始缺口|调整金额|方向|等级|",
             "|---|---:|---:|---:|---:|---:|---|---|"]
    directions = {"RECEIVE": "收取", "POST": "缴付", "NONE": "无需调整"}
    for row in report["sets"]:
        lines.append("|{set_id}|{exposure}|{target}|{collateral}|{gap}|{transfer}|".format(**row)
                     + directions[row["direction"]] + "|" + row["level"] + "|")
    lines += ["", "## 参数复核", "", "|净额集|收取阈值|缴付阈值|最低划转额|手数单位金额|确认状态|",
              "|---|---:|---:|---:|---:|---|"]
    lines.extend("|{set_id}|{receive_threshold}|{post_threshold}|{minimum}|{lot_size}|{policy}|"
                 .format(**row) for row in report["sets"])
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
    parser.add_argument("--strict-exit", action="store_true", help="CRITICAL 时返回 2")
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
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
