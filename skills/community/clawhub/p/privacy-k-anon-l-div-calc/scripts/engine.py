#!/usr/bin/env python3
"""发布前表格隐私统计评估。"""
import argparse
import json
import re
import sys
from bisect import bisect_right
from collections import Counter
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "表格数据对外发布隐私保护 k-匿名性、l-多样性与重识别风险量化评估器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供发布前辅助评估，依赖列角色声明，不构成最终审计、法律认证或发布许可。"
ZERO = D(0)
ONE = D(1)


def fixed(value):
    rounded = value.quantize(D("0.00000001"), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else ZERO, "f")


def target(value, minimum):
    if isinstance(value, bool) or not isinstance(value, (int, D)):
        raise ValueError("目标须为数值")
    n = D(value)
    if not n.is_finite() or not minimum <= n <= D("1000000000") or n != n.to_integral_value():
        raise ValueError("目标须为范围内的整数")
    return D(int(n))


def label(value):
    if (not isinstance(value, str) or not value or value != value.strip()
            or not value.isprintable()):
        raise ValueError("分类值和行标识须为非空可打印文本，首尾不得有空格")
    return value


def validate(data):
    required = {"qi", "direct", "sensitive", "rows"}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"k_target", "l_target"}:
        raise ValueError("输入字段缺失或多余")
    for key in ("qi", "direct", "rows"):
        if not isinstance(data[key], list) or (key != "direct" and not data[key]):
            raise ValueError("列清单或记录数组无效")
    names = ["id", *data["qi"], *data["direct"], data["sensitive"]]
    if any(not isinstance(n, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,63}", n)
           for n in names):
        raise ValueError("列名无效")
    columns = set(names)
    if len(columns) != len(names):
        raise ValueError("列角色重复或冲突")
    return columns, target(data.get("k_target", 5), ONE), target(data.get("l_target", 2), D(2))


def xlogx(x):
    return x * x.ln() if x else ZERO


def entropy(counts, size):
    return size.ln() - sum((xlogx(c) for c in counts), ZERO) / size


def passes(h, floor, n, l, counts):
    if abs(h - floor) > D("1e-50"):
        return h > floor
    # Resolve near ties exactly by exponentiating n * (H - ln(l)).
    if min(counts) == max(counts):
        return D(len(counts)) >= l
    with localcontext() as ctx:
        ctx.prec = int(n) * (len(str(int(n))) + len(str(int(l)))) + 2
        ctx.Emax = max(ctx.Emax, ctx.prec)
        rhs = l ** n
        for c in counts:
            rhs *= c ** c
        return n ** n >= rhs


def max_retained(counts, size, k, l, floor):
    """For fixed retained size, the most even feasible histogram maximizes entropy."""
    counts = sorted(counts)
    prefix = [ZERO]
    weighted = [ZERO]
    for c in counts:
        prefix.append(prefix[-1] + c)
        weighted.append(weighted[-1] + xlogx(c))

    def feasible(cap, extra=ZERO):
        i = bisect_right(counts, cap)
        slots = D(len(counts)) - i
        n = prefix[i] + slots * cap + extra
        weight = weighted[i] + (slots - extra) * xlogx(cap) + extra * xlogx(cap + ONE)
        h = n.ln() - weight / n
        if abs(h - floor) > D("1e-50"):
            return h > floor
        balanced = counts[:i] + [cap] * int(slots - extra) + [cap + ONE] * int(extra)
        return passes(h, floor, n, l, balanced)

    # Up to distinct_l one can keep all values unique. Above that point
    # integer rounding can cause local entropy increases, so search by full
    # layers first, then scan the final partial layer from the right.
    low, high = ONE, counts[-1]
    def layer(cap):
        i = bisect_right(counts, cap)
        return prefix[i] + (D(len(counts)) - i) * cap

    while low < high:
        mid = (low + high + ONE) // 2
        if feasible(mid):
            low = mid
        else:
            high = mid - ONE
    base = layer(low)
    n = min(size, layer(low + ONE) - ONE)
    while n > base and n >= k:
        if feasible(low, n - base):
            return n
        n -= ONE
    return base if base >= k else ZERO


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    columns, k, l = validate(data)
    groups = {}
    seen = set()
    exposed = ZERO
    for row in data["rows"]:
        if not isinstance(row, dict) or row.keys() != columns:
            raise ValueError("记录列与声明不一致")
        rid = label(row["id"])
        if rid in seen:
            raise ValueError("行标识重复")
        seen.add(rid)
        for name in data["direct"]:
            value = row[name]
            if value is not None and label(value) != "***":
                exposed += ONE
        key = tuple(label(row[q]) for q in data["qi"])
        histogram = groups.setdefault(key, Counter())
        histogram[label(row[data["sensitive"]])] += ONE

    total = D(len(seen))
    num = D(len(groups))
    floor = l.ln()
    classes = []
    suppressed = ZERO
    for index, hist in enumerate(groups.values(), 1):
        counts = list(hist.values())
        size = sum(counts, ZERO)
        distinct = D(len(counts))
        h = distinct.ln() if min(counts) == max(counts) else entropy(sorted(counts), size)
        codes = []
        if size < k:
            codes.append("K_LOW")
        if distinct == ONE:
            codes.append("HOMOGENEITY")
        if distinct < l:
            codes.append("DISTINCT_LOW")
        if not passes(h, floor, size, l, counts):
            codes.append("ENTROPY_LOW")
        if size < k or distinct < l:
            keep = ZERO
        elif "ENTROPY_LOW" in codes:
            keep = max_retained(counts, size, k, l, floor)
        else:
            keep = size
        suppressed += size - keep
        classes.append(dict(class_id=index, size=int(size), distinct_l=int(distinct),
                            entropy=fixed(h), critical_codes=codes, suppress_rows=int(size - keep)))

    minimum = D(min(c["size"] for c in classes))
    fragmentation = []
    for i, name in enumerate(data["qi"]):
        reduced = {key[:i] + key[i+1:] for key in groups}
        fragmentation.append(dict(column=name, cardinality=len({key[i] for key in groups}),
                                  merged_classes=int(num - D(len(reduced)))))
    best = max(fragmentation, key=lambda f: (f["merged_classes"], f["cardinality"]))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, k_target=int(k), l_target=int(l),
                entropy_floor=fixed(floor), total_rows=int(total), num_classes=int(num),
                min_k=int(minimum), prosecutor_risk=fixed(ONE / minimum),
                marketer_risk=fixed(num / total), unmasked_cells=int(exposed),
                critical_codes=["DIRECT_IDENTIFIER"] if exposed else [],
                status="CRITICAL" if exposed or suppressed else "OK", classes=classes,
                suppression_rows=int(suppressed), suppression_pct=fixed(suppressed * D(100) / total),
                remaining_rows=int(total - suppressed), fragmentation=fragmentation,
                generalize_first=best["column"])


def build_demo_data():
    rows = []
    for band, zone, values in [("A", "X", "AABBCC"), ("B", "X", "AAAAB"), ("C", "Y", "AA")]:
        for value in values:
            rows.append(dict(id=str(len(rows)), band=band, zone=zone, category=value,
                             token="未遮盖" if not rows else "***"))
    return dict(qi=["band", "zone"], sensitive="category", direct=["token"], rows=rows)


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"## 审计结果 {r['status']}", "",
             f"{POLICY}，k ≥ {r['k_target']}，l ≥ {r['l_target']}，熵下限 {r['entropy_floor']}。",
             f"共 {r['total_rows']} 行，{r['num_classes']} 类，最小 k 为 {r['min_k']}。",
             f"目标个体风险 {r['prosecutor_risk']}，平均风险 {r['marketer_risk']}。",
             f"未遮盖直接标识单元格 {r['unmasked_cells']} 个。{' '.join(r['critical_codes'])}",
             "", "|类序号|行数|不同敏感值数|熵（纳特）|CRITICAL 代码|抑制行数|",
             "|---:|---:|---:|---:|---|---:|"]
    for c in r["classes"]:
        lines.append(f"|{c['class_id']}|{c['size']}|{c['distinct_l']}|{c['entropy']}|"
                     f"{', '.join(c['critical_codes']) or '无'}|{c['suppress_rows']}|")
    lines += ["", "## 整改建议", "", "先清除直接标识。固定准标识分组，优先削减类内高频敏感值。",
              f"最少抑制 {r['suppression_rows']} 行（{r['suppression_pct']}%），剩余 {r['remaining_rows']} 行。"]
    if not r["remaining_rows"]:
        lines.append("无可保留的非空数据集，请调整泛化方案并复核。")
    lines += [f"优先评估泛化列 {r['generalize_first']}，泛化后重新评估。", "",
              "|准标识列|基数|完全泛化减少类数|", "|---|---:|---:|"]
    lines.extend(f"|{f['column']}|{f['cardinality']}|{f['merged_classes']}|" for f in r["fragmentation"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(_):
    raise ValueError("禁止非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令行参数无效\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_float=D, parse_int=D,
                              parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError):
        print("[ERROR] 输入无效，请检查文件、JSON 结构、列声明、行标识及目标范围。", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
