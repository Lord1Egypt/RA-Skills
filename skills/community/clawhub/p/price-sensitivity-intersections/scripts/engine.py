#!/usr/bin/env python3
"""价格敏感度曲线交点测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "价格敏感度曲线交点测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或定价建议。"
ZERO = Decimal("0")
UNIT = Decimal("0.000000000001")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("仅接受普通十进制数，整数最多24位，小数最多12位")
    return Decimal(raw)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, Decimal, str)):
        raise ValueError(f"{key} 必须为十进制数")
    n = token(str(value)) if not isinstance(value, Decimal) else value
    if not n.is_finite() or n < ZERO or n.adjusted() >= 24 or n.as_tuple().exponent < -12:
        raise ValueError(f"{key} 必须是范围内的非负有限数")
    return n if n else ZERO


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=token,
                      parse_float=token, parse_constant=token, object_pairs_hook=unique_object)


def collect(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("responses 必须是非空数组")
    seen = set()
    events = {}
    total = ZERO
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.keys() != {"id", "weight", "A", "B", "C", "D"}:
            raise ValueError(f"第{i}条须且仅含 id、weight、A、B、C、D")
        key = row["id"]
        if (not isinstance(key, str) or not key or key.strip() != key
                or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                       or 0xD800 <= ord(c) <= 0xDFFF for c in key)):
            raise ValueError(f"第{i}条 id 无效")
        if key in seen:
            raise ValueError(f"第{i}条 id 重复")
        seen.add(key)
        weight = number(row["weight"], "weight")
        if not weight:
            raise ValueError(f"第{i}条权重须为正")
        prices = [number(row[k], k) for k in "ABCD"]
        if prices != sorted(prices):
            raise ValueError(f"第{i}条须满足 A <= B <= C <= D")
        total += weight
        for j, p in enumerate(prices):
            events.setdefault(p, [ZERO] * 4)[j] += weight
    return total, events


def sweep(total, events):
    a = b = total
    c = d = ZERO
    for p in sorted(events):
        da, db, dc, dd = events[p]
        # 等价点同时计入两侧，先加 C、D，输出后再减 A、B。
        c += dc
        d += dd
        yield dict(price=p, A=a, B=b, C=c, D=d, A_D=a-d, B_C=b-c)
        a -= da
        b -= db


def intersection(curve, key):
    # 差值单调不增，零集只能是一个点或一段连续闭区间。
    first = last = None
    previous = None
    for row in curve:
        p, y = row["price"], row[key]
        if not y:
            if first is None:
                first = p
            last = p
        elif y < ZERO:
            if first is not None:
                break
            if previous is None or previous[key] <= ZERO:
                raise ValueError("交点未被价格节点包围")
            x, h = previous["price"], previous[key]
            root = (x + (p - x) * h / (h - y)).quantize(UNIT, rounding=ROUND_HALF_UP)
            return dict(kind="interpolated", low=plain(root), high=plain(root))
        previous = row
    if first is None:
        raise ValueError("未找到交点")
    return dict(kind="point" if first == last else "range", low=plain(first), high=plain(last))


def calculate(data):
    if (not isinstance(data, dict) or "responses" not in data
            or data.keys() - {"responses", "declared_total_weight"}):
        raise ValueError("须提供 responses，仅可另含 declared_total_weight")
    with localcontext() as ctx:
        # 容纳全精度权重和、插值乘积以及最终舍入的保护位。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        total, events = collect(data["responses"])
        alerts = []
        declared = None
        if "declared_total_weight" in data:
            declared = number(data["declared_total_weight"], "declared_total_weight")
            if not declared:
                raise ValueError("申报总权重须为正")
            if declared != total:
                alerts.append(dict(level="CRITICAL", code="WEIGHT_CONFLICT",
                                   message="申报总权重与明细合计不符，按明细试算，请复核。"))
        curve = list(sweep(total, events))
        roots = {k: intersection(curve, k) for k in ("A_D", "B_C")}
        for k, root in roots.items():
            if root["kind"] == "range":
                alerts.append(dict(level="WARNING", code="ZERO_RANGE",
                                   message=f"{k} 在闭区间内重合，无唯一交点。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, count=len(data["responses"]),
                    total_weight=plain(total),
                    declared_total_weight=None if declared is None else plain(declared),
                    intersections=roots, alerts=alerts,
                    curve=[{k: plain(v) for k, v in row.items()} for row in curve])


def build_demo_data():
    return dict(declared_total_weight=4, responses=[
        dict(id="R1", weight="1.5", A=10, B=12, C=18, D=22),
        dict(id="R2", weight="1.5", A=14, B=16, C=20, D=26)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, f"价格阈值状态为{POLICY}。", "",
             f"样本数 {r['count']}，总权重 {r['total_weight']}，"
             f"申报总权重 {r['declared_total_weight'] or '未提供'}。", "", "## 复核提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines.extend(["", "## 交点", ""])
    labels = {"point": "节点", "range": "闭区间", "interpolated": "线性插值"}
    for k, root in r["intersections"].items():
        result = root["low"] if root["kind"] != "range" else f"[{root['low']}, {root['high']}]"
        lines.append(f"- {k}（{labels[root['kind']]}） {result}")
    lines.extend(["", "## 价格节点与权重合计", "",
                  "|价格 p|A≥p|B≥p|C≤p|D≤p|A−D|B−C|", "|---:|---:|---:|---:|---:|---:|---:|"])
    lines.extend("|" + "|".join(row.values()) + "|" for row in r["curve"])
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
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_input(args.input))
    except (ValueError, DecimalException, OSError, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())

