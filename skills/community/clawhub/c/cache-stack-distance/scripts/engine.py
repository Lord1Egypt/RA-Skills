#!/usr/bin/env python3
"""缓存复用距离命中曲线测算。"""

import argparse
import json
import re
import sys
from bisect import bisect_left
from decimal import MAX_EMAX, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "缓存复用距离命中曲线测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须人工复核，不构成最终审计结论。"
ZERO, ONE = D("0"), D("1")


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅接受普通十进制数")
    value = D(token)
    return value if value else ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def byte_count(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("字节数类型错误")
    n = parse_number(str(value))
    if n < ZERO or n != n.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError("字节数必须为非负整数")
    return n.to_integral_value(rounding=ROUND_HALF_UP) if n else ZERO


def identifier(value):
    if (not isinstance(value, str) or not value or value.strip() != value
            or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
                   or 0xd800 <= ord(c) <= 0xdfff for c in value)):
        raise ValueError("标识须为非空字符串，禁止首尾空白、控制字符、代理码及行段分隔符")
    return value


def array(value):
    if not isinstance(value, list) or not value:
        raise ValueError("场景、引用序列和容量均须为非空数组")
    return value


def trace(refs):
    # A Fenwick tree holds one marker per distinct ID at its latest index.
    # Only list indices use native integers.
    tree = [ZERO] * (len(refs) + 1)
    last = {}
    rows, distances = [], []
    cold = ZERO

    def update(i, delta):
        while i < len(tree):
            tree[i] += delta
            i += i & -i

    for i, ref in enumerate(refs, 1):
        identifier(ref)
        previous = last.get(ref)
        distance = None
        if previous is None:
            cold += ONE
        else:
            # Subtract the inclusive prefix to count distinct newer objects.
            distance = cold
            j = previous
            while j:
                distance -= tree[j]
                j -= j & -j
            distances.append(distance)
            update(previous, -ONE)
        last[ref] = i
        update(i, ONE)
        rows.append(dict(object_id=ref, cold=previous is None, distance=distance))
    return rows, cold, sorted(distances)


def scenario(case, seen, ctx):
    required = {"references", "object_bytes", "capacities"}
    if seen is not None:
        required.add("id")
    if not isinstance(case, dict) or case.keys() != required:
        raise ValueError("场景字段缺失或多余")
    key = "default" if seen is None else identifier(case["id"])
    if seen is not None:
        if key in seen:
            raise ValueError("场景 ID 重复")
        seen.add(key)
    refs = array(case["references"])
    size = byte_count(case["object_bytes"])
    caps = [byte_count(v) for v in array(case["capacities"])]
    if any(a >= b for a, b in zip(caps, caps[1:])):
        raise ValueError("容量须严格递增")
    total = D(len(refs))
    # Exact whole-slot division and products, even for very large byte counts.
    ctx.prec = max(50, max(size, caps[-1]).adjusted() + total.adjusted() + 8)
    rows, cold, distances = trace(refs)
    curve, alerts = [], []
    if not size:
        alerts.append(dict(level="CRITICAL", code="ZERO_OBJECT_BYTES",
                           message="对象大小为零，无法计算槽数与命中曲线。"))
    else:
        for capacity in caps:
            slots = capacity // size
            hits = D(bisect_left(distances, slots))
            pct = (hits * D("100") / total).quantize(D("0.01"), rounding=ROUND_HALF_UP)
            curve.append(dict(capacity_bytes=capacity, slots=slots, hits=hits,
                              misses=total - hits, hit_rate_pct=pct, avoided_bytes=hits * size))
    return dict(id=key, object_bytes=size, reference_count=total, cold_count=cold,
                trace=rows, curve=curve, alerts=alerts)


def calculate(data):
    with localcontext() as ctx:
        ctx.rounding = ROUND_HALF_UP
        # Precision alone cannot represent a quotient or product past exponent 999999.
        ctx.Emax = MAX_EMAX
        if isinstance(data, dict) and data.keys() == {"cases"}:
            seen = set()
            results = [scenario(c, seen, ctx) for c in array(data["cases"])]
        else:
            results = [scenario(data, None, ctx)]
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, cases=results)


def build_demo_data():
    return {"cases": [
        dict(id="正常", references=list("ABBACA"), object_bytes=4, capacities=[0, 4, 7, 8]),
        dict(id="异常", references=["X", "X"], object_bytes=0, capacities=[8]),
    ]}


def escape(value):
    return re.sub(r"([!-/:-@\[-`{-~])", lambda m: "\\" + m.group(), value)


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"容量参数为{POLICY}。{NOTICE}"]
    for case in report["cases"]:
        lines += ["", f"## 场景 {escape(case['id'])}", "",
                  f"每对象 {case['object_bytes']} 字节，共引用 {case['reference_count']} 次，"
                  f"冷访问 {case['cold_count']} 次。", ""]
        for alert in case["alerts"]:
            lines += [f"- **{alert['level']}** {alert['code']}　{alert['message']}", ""]
        if case["curve"]:
            lines += ["### 命中曲线", "", "|容量（字节）|整槽数|命中|未命中|命中率|避免读取字节|",
                      "|---:|---:|---:|---:|---:|---:|"]
            for r in case["curve"]:
                lines.append(f"|{r['capacity_bytes']}|{r['slots']}|{r['hits']}|{r['misses']}|"
                             f"{r['hit_rate_pct']}%|{r['avoided_bytes']}|")
        lines += ["", "### 按访问顺序复核", "", "|对象|复用距离|", "|---|---:|"]
        for row in case["trace"]:
            distance = "冷访问" if row["cold"] else row["distance"]
            lines.append(f"|{escape(row['object_id'])}|{distance}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=str, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for c in report["cases"] for a in c["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
