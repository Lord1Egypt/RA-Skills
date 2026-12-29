#!/usr/bin/env python3
"""概率预测校准与布里尔分解。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, MAX_EMAX, MIN_EMIN, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "概率预测校准与布里尔分解"
NOTICE = "仅作辅助分析，不构成最终审计结论。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO, ONE = D(0), D(1)
UNIT = D("0.000000000001")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 存在重复字段")
    return obj


def raw_number(token):
    if "e" in token or "E" in token:
        raise ValueError("不支持科学计数法")
    # Preserve the token until field validation, including nonfinite constants.
    return token


def parse_json(text):
    return json.loads(text, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 应为十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?[0-9]+(?:[.][0-9]+)?", token):
        raise ValueError(f"{key} 格式无效")
    result = D(token)
    if key in ("n", "h"):
        if result != result.to_integral_value():
            raise ValueError(f"{key} 必须是整数")
        result = result.to_integral_value()
    elif not ZERO <= result <= ONE:
        raise ValueError(f"{key} 必须在 [0,1] 内")
    return result or ZERO


def validate(data):
    if not isinstance(data, dict) or set(data) - {"groups", "max_brier"}:
        raise ValueError("需要包含 groups 的对象，不允许未知字段")
    groups = data.get("groups")
    if not isinstance(groups, list) or not groups:
        raise ValueError("groups 必须为非空数组")
    limit = number(data["max_brier"], "max_brier") if "max_brier" in data else None
    rows, seen = [], set()
    for i, row in enumerate(groups, 1):
        if not isinstance(row, dict) or set(row) != {"p", "n", "h"}:
            raise ValueError(f"第 {i} 组只能且必须包含 p、n、h")
        p, n, h = (number(row[k], k) for k in ("p", "n", "h"))
        if n <= ZERO or not ZERO <= h <= n:
            raise ValueError(f"第 {i} 组要求 n > 0 且 0 ≤ h ≤ n")
        if p in seen:
            raise ValueError(f"第 {i} 组概率重复")
        seen.add(p)
        rows.append((p, n, h))
    return rows, limit


def plain(value):
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def rounded(top, bottom):
    return plain((top / bottom).quantize(UNIT, rounding=ROUND_HALF_UP))


def combine(terms):
    """两两通分，保留两项平方和的精确分子，共用分母。"""
    while len(terms) > 1:
        merged = []
        for i in range(1, len(terms), 2):
            a, b, c = terms[i - 1]
            x, y, z = terms[i]
            merged.append((a * z + x * c, b * z + y * c, c * z))
        if len(terms) % 2:
            merged.append(terms[-1])
        terms = merged
    return terms[0]


def calculate(data):
    rows, limit = validate(data)
    # Bound digits of product(n), N, and the squared probabilities. Extra
    # guard digits separate even near-half ratios from 12-place rounding ties.
    digits = [n.adjusted() + 1 for _, n, _ in rows]
    width = max(digits) + len(str(len(rows)))
    scale = max(-p.as_tuple().exponent for p, _, _ in rows)
    if limit is not None:
        scale = max(scale, -limit.as_tuple().exponent)
    with localcontext() as ctx:
        ctx.prec = sum(digits) + 4 * width + 2 * scale + 48
        # Precision alone does not cover the exponent of product(n) * N³.
        ctx.Emax, ctx.Emin = MAX_EMAX, MIN_EMIN
        ctx.rounding = ROUND_HALF_UP
        total = sum((n for _, n, _ in rows), ZERO)
        hits = sum((h for _, _, h in rows), ZERO)
        groups, terms = [], []
        loss = ZERO
        for p, n, h in rows:
            groups.append(dict(p=plain(p), n=plain(n), h=plain(h), f=rounded(h, n)))
            gap = n * p - h
            spread = h * total - n * hits
            terms.append((gap * gap, spread * spread, n))
            loss += h * (ONE - p) * (ONE - p) + (n - h) * p * p

        # R = sum(gap²/n)/N, S = sum(spread²/n)/N³.
        r, s, product = combine(terms)
        base = product * total
        denominator = base * total * total
        uncertainty = hits * (total - hits)
        split = r * total * total - s + uncertainty * base
        matched = split == loss * base * total
        alerts = []
        if not matched:
            alerts.append(dict(level="CRITICAL", code="RECONCILIATION_CONFLICT",
                               message="分解值与逐结果均方误差不一致"))
        if limit is not None and loss > limit * total:
            alerts.append(dict(level="CRITICAL", code="BRIER_LIMIT_EXCEEDED",
                               message="未舍入的布里尔分数超过拟议上限"))
        return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY,
                    max_brier=plain(limit) if limit is not None else None,
                    groups=groups, total_n=plain(total), total_h=plain(hits),
                    g=rounded(hits, total), reliability=rounded(r, base),
                    resolution=rounded(s, denominator),
                    uncertainty=rounded(uncertainty, total * total),
                    decomposed=rounded(split, denominator), brier=rounded(loss, total),
                    reconciled=matched, alerts=alerts)


def build_demo_data():
    return dict(groups=[dict(p="0.2", n=10, h=2), dict(p="0.8", n=20, h=10)],
                max_brier="0.25")


def render_markdown(r):
    limit = r["max_brier"] if r["max_brier"] is not None else "未设置"
    lines = [f"# {TITLE}", "", NOTICE, "", f"分数上限（{POLICY}）为 {limit}。", "",
             "## 分组校准", "", "|预测概率 p|样本数 n|命中数 h|观察频率 f|",
             "|---:|---:|---:|---:|"]
    lines.extend("|{p}|{n}|{h}|{f}|".format(**row) for row in r["groups"])
    status = "一致" if r["reconciled"] else "冲突"
    lines += ["", "## 布里尔分解", "",
              f"共 {r['total_n']} 次预测，命中 {r['total_h']} 次，全局频率 g 为 {r['g']}。",
              "", f"- 可靠性误差 R 为 {r['reliability']}",
              f"- 分辨率 S 为 {r['resolution']}",
              f"- 不确定性 U 为 {r['uncertainty']}",
              f"- R − S + U 为 {r['decomposed']}，直接计算的布里尔分数为 {r['brier']}",
              f"- 舍入前核对结果为{status}", "", "## 风险提示", ""]
    lines.extend("- **{level}** {code}　{message}".format(**a) for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        elif args.input == "-":
            data = parse_json(sys.stdin.buffer.read().decode("utf-8-sig"))
        else:
            data = parse_json(Path(args.input).read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException, OverflowError):
        print("[ERROR] 无法读取输入或数据超出处理范围", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
