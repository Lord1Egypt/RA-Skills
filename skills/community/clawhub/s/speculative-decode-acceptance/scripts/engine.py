#!/usr/bin/env python3
"""推测解码接受率与加速比测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from functools import cmp_to_key
from pathlib import Path

TITLE = "推测解码接受率与加速比测算"
NOTICE = "仅作辅助测算，不代表实测性能或最终审计结论。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
FIELDS = {"conditional_acceptance", "draft_ms", "baseline_ms", "verify_ms_by_depth"}
MAX_DEPTH = 256
DIGITS = 36


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    if isinstance(value, D):
        n = value
    else:
        token = str(value)
        if "e" in token or "E" in token:
            raise ValueError("禁止科学计数法")
        if not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", token):
            raise ValueError("十进制格式无效")
        n = D(token)
    if not n.is_finite() or n.adjusted() >= DIGITS or n.as_tuple().exponent < -DIGITS:
        raise ValueError("仅支持有限数，整数和小数部分各最多 36 位")
    return n if n else D(0)


def positive(value, key):
    n = number(value)
    if n <= 0:
        raise ValueError(f"{key} 必须为正")
    return n


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段或深度编号重复")
    return obj


def parse_input(raw):
    return json.loads(raw, parse_int=number, parse_float=number,
                      parse_constant=number, object_pairs_hook=unique_object)


def plain(n):
    text = format(n, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def compare(left, right):
    # 分母均为正，交叉相乘避免近似商改变顺序。稳定排序保留浅层优先。
    a = left["expected_tokens"] * right["cycle_ms"]
    b = right["expected_tokens"] * left["cycle_ms"]
    return (b > a) - (b < a)


def calculate(data):
    if not isinstance(data, dict) or set(data) != FIELDS:
        raise ValueError("顶层字段缺失或多余")
    rates = data["conditional_acceptance"]
    if not isinstance(rates, list) or not 1 <= len(rates) <= MAX_DEPTH:
        raise ValueError("conditional_acceptance 需含 1 至 256 项")
    verify = data["verify_ms_by_depth"]
    depths = range(1, len(rates) + 1)
    if not isinstance(verify, dict) or set(verify) != {str(d) for d in depths}:
        raise ValueError("验证耗时须按深度从 1 连续编号，与接受率一一对应")
    draft = positive(data["draft_ms"], "draft_ms")
    baseline = positive(data["baseline_ms"], "baseline_ms")

    with localcontext() as ctx:
        # 前缀最多每层增加 36 位小数，另留耗时乘积和除法舍入保护位。
        ctx.prec = len(rates) * DIGITS + 4 * DIGITS + 34
        ctx.rounding = ROUND_HALF_UP
        prefix = expected = D(1)
        rows = []
        for depth in depths:
            rate = number(rates[depth - 1])
            if not 0 <= rate <= 1:
                raise ValueError(f"位置 {depth} 的条件接受率须在 [0,1]")
            duration = positive(verify[str(depth)], f"深度 {depth} 验证耗时")
            prefix *= rate
            expected += prefix
            cycle = D(depth) * draft + duration
            equivalent = expected * baseline
            level = "CRITICAL" if equivalent < cycle else "WARN" if equivalent == cycle else "OK"
            speed = equivalent / cycle
            unit = D(1).scaleb(speed.adjusted() - 11)
            rows.append(dict(depth=depth, conditional_acceptance=rate,
                             prefix_probability=prefix, expected_tokens=expected,
                             verify_ms=duration, cycle_ms=cycle,
                             speedup=speed.quantize(unit, rounding=ROUND_HALF_UP), level=level))
        rows.sort(key=cmp_to_key(compare))
        ranking = [{k: plain(v) if isinstance(v, D) else v for k, v in row.items()}
                   for row in rows]
        return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, threshold_speedup="1",
                    draft_ms=plain(draft), baseline_ms=plain(baseline),
                    best_depth=ranking[0]["depth"], ranking=ranking)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"草稿耗时 {report['draft_ms']} ms/token，基线耗时 {report['baseline_ms']} ms/token。",
             f"加速比阈值 {report['threshold_speedup']} 倍（{POLICY}）。"
             "低于为 CRITICAL，持平为 WARN，高于为 OK。按舍入前的值判定。",
             "", f"## 加速比排名（最优深度 {report['best_depth']}）", "",
             "|深度|条件接受率|前缀接受率|期望 token 数|验证 ms|单轮 ms|加速比|等级|",
             "|---:|---:|---:|---:|---:|---:|---:|---|"]
    for row in report["ranking"]:
        lines.append("|" + "|".join(map(str, row.values())) + "|")
    return "\n".join(lines)


def demo():
    return dict(conditional_acceptance=["0.9", "0.8", "0.5"],
                draft_ms=2, baseline_ms=10,
                verify_ms_by_depth={"1": 10, "2": "22.2", "3": 28})


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏模拟数据")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="任一深度 CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse_input(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(row["level"] == "CRITICAL" for row in report["ranking"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
