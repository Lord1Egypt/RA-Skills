#!/usr/bin/env python3
"""首损分层损失分布测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "首损分层损失分布测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作独立违约假设下的辅助测算，不构成最终审计结论。"
ZERO, ONE = Decimal(0), Decimal(1)
STEP = Decimal("0.00000001")
MAX_BINS = 32768


def parse_number(token):
    if "e" in token or "E" in token or len(token) > 64:
        raise ValueError("数值超过 64 字符或使用科学计数法")
    if not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅接受普通十进制数")
    return Decimal(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_json(path):
    with path.open("rb") as stream:
        raw = stream.read(1048577)
    if len(raw) > 1048576:
        raise ValueError("文件超过 1 MiB")
    return json.loads(raw.decode("utf-8-sig"), parse_int=parse_number,
                      parse_float=parse_number, parse_constant=parse_number,
                      object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    n = parse_number(value) if isinstance(value, str) else Decimal(value)
    if not n.is_finite() or n < ZERO:
        raise ValueError(f"{key} 必须为非负有限数")
    if key == "p":
        if n > ONE or n.as_tuple().exponent < -24:
            raise ValueError("p 须在 [0,1] 内，最多 24 位小数")
        return n or ZERO
    if n.is_zero():
        return ZERO
    if n.adjusted() >= 40 or n != n.to_integral_value():
        raise ValueError(f"{key} 必须为不超过 40 位的非负整数")
    return n.quantize(ONE, rounding=ROUND_HALF_UP)


def validate(data):
    if not isinstance(data, dict) or set(data) != {"A", "D", "exposures"}:
        raise ValueError("根对象须且仅须包含 A、D、exposures")
    a, d = number(data["A"], "A"), number(data["D"], "D")
    if a >= d:
        raise ValueError("须满足 A < D")
    rows = data["exposures"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 128:
        raise ValueError("exposures 须为含 1 至 128 项的数组")
    seen = set()
    items = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"id", "p", "loss"}:
            raise ValueError("每项须且仅须包含 id、p、loss")
        key = row["id"]
        if (not isinstance(key, str) or not 1 <= len(key) <= 128 or key != key.strip()
                or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f
                       or c in "\u2028\u2029" or 0xd800 <= ord(c) <= 0xdfff for c in key)):
            raise ValueError("id 长度、空白或字符无效")
        if key in seen:
            raise ValueError("id 重复")
        seen.add(key)
        items.append((number(row["p"], "p"), number(row["loss"], "loss")))
    return a, d, items


def convolve(items):
    bins = {ZERO: ONE}
    for p, loss in items:
        if not p or not loss:
            continue
        following = {}
        survival = ONE - p
        for x, mass in bins.items():
            if survival:
                following[x] = following.get(x, ZERO) + mass * survival
            y = x + loss
            following[y] = following.get(y, ZERO) + mass * p
            if len(following) > MAX_BINS:
                raise ValueError("组合损失档数超过 32768")
        bins = following
    return bins


def rounded(n):
    return format(n.quantize(STEP, rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        a, d, items = validate(data)
        # 每次卷积最多增加 p 的小数位数，另留足组合损失整数位。
        ctx.prec += sum(-p.as_tuple().exponent for p, _ in items)
        bins = convolve(items)
        expected = exhausted = ZERO
        distribution = []
        for x, mass in sorted(bins.items()):
            tranche = min(max(x - a, ZERO), d - a)
            expected += mass * tranche
            if x >= d:
                exhausted += mass
            distribution.append(dict(loss=str(x), probability=rounded(mass),
                                     tranche_loss=str(tranche)))
        level = "CRITICAL" if exhausted == ONE else "WARN" if exhausted else "OK"
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, A=str(a), D=str(d),
                    distribution=distribution, expected_tranche_loss=rounded(expected),
                    exhaustion_probability=rounded(exhausted), level=level)


def render_markdown(r):
    lines = [f"# {r['title']}", "", r["disclaimer"], "",
             f"分层端点与预警规则均为{r['policy']}。", "",
             f"起损点 A = {r['A']}，耗尽点 D = {r['D']}。", "",
             f"- 预期分层损失（单位数）：{r['expected_tranche_loss']}",
             f"- 完全耗尽概率：{r['exhaustion_probability']}",
             f"- 预警等级：**{r['level']}**（按舍入前概率，0 为 OK，1 为 CRITICAL，其余为 WARN）",
             "", "## 组合损失分布", "", "|组合损失|概率|分层损失|", "|---:|---:|---:|"]
    for row in r["distribution"]:
        lines.append(f"|{row['loss']}|{row['probability']}|{row['tranche_loss']}|")
    return "\n".join(lines)


def demo():
    return {"A": 0, "D": 10, "exposures": [
        {"id": "已违约情景", "p": 1, "loss": 10},
        {"id": "正常情景", "p": 0, "loss": 5},
        {"id": "压力情景", "p": "0.25", "loss": 4},
    ]}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏压力演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="CRITICAL 返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(demo() if args.demo else read_json(args.input))
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
