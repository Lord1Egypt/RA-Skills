#!/usr/bin/env python3
"""有限源维修排队停机测算。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "有限源维修排队停机测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作稳态测算辅助工具，不构成最终审计结论或用工决定。"
FIELDS = ("N", "c", "f", "r", "loss_per_hour", "tech_per_hour", "down_limit")
ZERO = D(0)
ONE = D(1)


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("须使用普通十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,8})?", token):
        raise ValueError("格式无效，整数最多18位，小数最多8位")
    value = D(token)
    if value < ZERO:
        raise ValueError("数值不能为负")
    return value or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique_object)


def moments(n, c, f, r):
    """Return waiting and down numerators with their shared normalizer."""
    weight = total = ONE
    waiting = down = ZERO
    # Multiply all weights by the product of service rates through i.
    # The new denominator cancels, previous sums gain one service factor.
    for index in range(1, int(n) + 1):
        i = D(index)
        death = min(i, c) * r
        weight *= (n - i + ONE) * f
        total = total * death + weight
        waiting = waiting * death + max(i - c, ZERO) * weight
        down = down * death + i * weight
    return waiting, down, total


def rounded(num, den=ONE, places=2):
    # Exact remainder prevents double rounding on either side of a tie.
    unit = ONE.scaleb(-places)
    whole, rem = divmod(abs(num).scaleb(places), den)
    if rem * D(2) >= den:
        whole += ONE
    value = (-whole if num < ZERO and whole else whole) * unit
    return format(value.quantize(unit, rounding=ROUND_HALF_UP), "f")


def scenario(row, seen):
    if not isinstance(row, dict) or row.keys() != {"id", *FIELDS}:
        raise ValueError("方案字段缺失或多余")
    key = row["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", key):
        raise ValueError("方案 ID 无效")
    if key in seen:
        raise ValueError("方案 ID 重复")
    seen.add(key)
    n, c, f, r, loss, tech, limit = (number(row[k]) for k in FIELDS)
    if not (ONE <= c <= n <= D(500) and n == n.to_integral_value()
            and c == c.to_integral_value()):
        raise ValueError("须为整数且 1 ≤ c ≤ N ≤ 500")
    if not r or limit > n:
        raise ValueError("r 须为正，down_limit 不能大于 N")

    waiting, down, total = moments(n, c, f, r)
    boundary = limit * total
    level = "CRITICAL" if down > boundary else "WARNING" if down == boundary else "OK"
    extra = None
    if c < n:
        _, after, norm = moments(n, c + ONE, f, r)
        saved = (down * norm - after * total) * loss
        base = total * norm
        extra = dict(expected_down=rounded(after, norm, 6),
                     avoided_loss=rounded(saved, base),
                     net_saving=rounded(saved - tech * base, base))
    return dict(id=key, N=int(n), c=int(c), down_limit=format(limit, "f"),
                expected_waiting=rounded(waiting, total, 6),
                expected_down=rounded(down, total, 6),
                hourly_loss=rounded(down * loss, total),
                tech_per_hour=rounded(tech), add_one=extra, level=level)


def calculate(data):
    if not isinstance(data, dict) or data.keys() != {"scenarios"}:
        raise ValueError("根对象仅允许 scenarios")
    rows = data["scenarios"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 20:
        raise ValueError("须提供 1 至 20 个方案")
    # At most 29 digits per scaled rate. Two 500-state products plus
    # moment sums, costs and output scaling fit within 30000 digits.
    with localcontext(Context(prec=30000, rounding=ROUND_HALF_UP)):
        seen = set()
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    results=[scenario(row, seen) for row in rows])


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"停机上限为{POLICY}。按未舍入值判定，"
             "低于为 OK，等于为 WARNING，超过为 CRITICAL。金额单位为元/小时。", "",
             "## 当前配置", "", "|方案|设备|维修员|平均等待台数|平均停机台数|停机上限|停机损失|等级|",
             "|---|---:|---:|---:|---:|---:|---:|---|"]
    for row in report["results"]:
        lines.append("|`{id}`|{N}|{c}|{expected_waiting}|{expected_down}|{down_limit}|"
                     "{hourly_loss}|{level}|".format(**row))
    lines += ["", "## 增配一名维修员", ""]
    for row in report["results"]:
        extra = row["add_one"]
        detail = ("平均停机 {expected_down} 台，减少损失 {avoided_loss}，"
                  "新增人工 {tech_per_hour}，净节省 {net_saving}。".format(
                      **extra, tech_per_hour=row["tech_per_hour"])
                  if extra else "已满配，无增员方案。")
        lines.append(f"- `{row['id']}`　{detail}")
    return "\n".join(lines)


def demo():
    base = dict(N=12, f="0.04", r="0.4", loss_per_hour=300, tech_per_hour=60, down_limit=2)
    return {"scenarios": [dict(base, id="A", c=1), dict(base, id="B", c=2),
                          dict(base, id="C", c=12, f="0.08")]}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="越限时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        elif args.input == Path("-"):
            data = decode(sys.stdin.buffer.read().decode("utf-8-sig"))
        else:
            data = decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(x["level"] == "CRITICAL" for x in report["results"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
