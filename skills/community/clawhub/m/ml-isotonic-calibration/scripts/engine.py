#!/usr/bin/env python3
"""概率单调校准分块核算。"""

import argparse
import json
import re
import sys
from dataclasses import dataclass
from decimal import Decimal as D, DecimalException, localcontext, ROUND_HALF_UP
from pathlib import Path

TITLE = "概率单调校准分块核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论。"
ZERO = D(0)
UNIT = D("0.00000001")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,18})?", raw):
        raise ValueError("仅接受普通十进制数，整数最多30位，小数最多18位")
    return D(raw)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if (not value.is_finite() or value.adjusted() >= 30
                or not -18 <= value.as_tuple().exponent <= 0):
            raise ValueError(f"{key} 精度或范围无效")
        n = value
    else:
        n = token(str(value))
    return n if n else ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_float=token, parse_int=token,
                      parse_constant=token, object_pairs_hook=unique_object)


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded_ratio(n, d):
    # 整除和余数判半，避免循环小数在舍入边界发生二次舍入。
    q, rem = divmod(n / UNIT, d)
    if rem + rem >= d:
        q += D(1)
    return plain((q * UNIT).quantize(UNIT, rounding=ROUND_HALF_UP))


def sum_ratios(terms):
    # 平衡合并分数。每个分母最多33位整数和18位小数，分子最多54位小数。
    with localcontext() as ctx:
        ctx.prec = 52 * len(terms) + 128
        while len(terms) > 1:
            pairs = iter(terms)
            merged = [(a*d + b*c, b*d) for (a, b), (c, d) in zip(pairs, pairs)]
            if len(terms) % 2:
                merged.append(terms[-1])
            terms = merged
        return rounded_ratio(*terms[0])


@dataclass
class Block:
    start: int
    end: int
    exposure: D
    positive: D


def aggregate(data):
    if not isinstance(data, dict) or set(data) != {"buckets"}:
        raise ValueError("根对象仅允许 buckets")
    rows = data["buckets"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("buckets 须为 1 至 1000 条记录")
    seen = set()
    totals = {}
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != {"id", "score", "exposure", "positive"}:
            raise ValueError(f"第{i}条须且仅含 id、score、exposure、positive")
        key = row["id"]
        if (not isinstance(key, str) or not 1 <= len(key) <= 64
                or not key.isprintable() or key.strip() != key or key in seen):
            raise ValueError(f"第{i}条 id 无效或重复")
        seen.add(key)
        s, w, p = (number(row[k], k) for k in ("score", "exposure", "positive"))
        if not ZERO <= s <= D(1) or w <= ZERO or not ZERO <= p <= w:
            raise ValueError(f"第{i}条要求 0≤score≤1，exposure>0，0≤positive≤exposure")
        weight, hits = totals.get(s, (ZERO, ZERO))
        totals[s] = weight + w, hits + p
    return sorted(totals.items())


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 192
        ctx.rounding = ROUND_HALF_UP
        scores = aggregate(data)
        stack = []
        for i, (_, (w, p)) in enumerate(scores):
            stack.append(Block(i, i, w, p))
            while len(stack) > 1:
                left, right = stack[-2:]
                if left.positive * right.exposure <= right.positive * left.exposure:
                    break
                stack[-2:] = [Block(left.start, right.end, left.exposure + right.exposure,
                                    left.positive + right.positive)]

        alerts = []
        if len(stack) < len(scores):
            alerts.append(dict(level="CRITICAL", code="RATE_DECREASE",
                               message="同分汇总后正例率存在逆序，已合并相邻块。"))
        blocks, terms = [], []
        for block in stack:
            w, p = block.exposure, block.positive
            points = scores[block.start:block.end + 1]
            # Σ weight × (score - p/w)² = (w Σ weight × score² - 2p Σ weight × score + p²)/w
            first = sum((v*s for s, (v, _) in points), ZERO)
            second = sum((v*s*s for s, (v, _) in points), ZERO)
            numerator = w*second - D(2)*p*first + p*p
            terms.append((numerator, w))
            blocks.append(dict(scores=[plain(s) for s, _ in points], exposure=plain(w),
                               positive=plain(p), fitted_probability=rounded_ratio(p, w),
                               weighted_squared_change=rounded_ratio(numerator, w)))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, alerts=alerts,
                    blocks=blocks, weighted_squared_change=sum_ratios(terms))


def build_demo_data():
    return {"buckets": [
        dict(id="A", score="0.6", exposure=10, positive=2),
        dict(id="B", score="0.2", exposure=4, positive=4),
        dict(id="C", score="0.2", exposure=6, positive=4),
        dict(id="D", score="0.9", exposure=10, positive=9),
    ]}


def render_markdown(r):
    lines = [f"# {r['title']}", "", r["disclaimer"], "", f"逆序预警规则为{r['policy']}。",
             "", "## 预警", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 校准分块", "", "|原始分数|暴露权重|正例权重|拟合概率|加权平方变化量|",
              "|---|---:|---:|---:|---:|"]
    for b in r["blocks"]:
        lines.append(f"|{'、'.join(b['scores'])}|{b['exposure']}|{b['positive']}|"
                     f"{b['fitted_probability']}|{b['weighted_squared_change']}|")
    lines += ["", f"加权平方变化量合计（舍入前汇总）为 **{r['weighted_squared_change']}**。"]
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
    parser.add_argument("--strict-exit", action="store_true", help="存在严重预警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
