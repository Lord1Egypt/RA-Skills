#!/usr/bin/env python3
"""离线审计一张维表、一张事实表及一组分区或桶。"""
import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "数仓星型模型 SCD Type 2 拉链表时间重叠/断档检测与分区数据倾斜健康审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助核查输入快照，不构成最终审计结论。"
DEFAULTS = dict(warn_ratio="5", critical_ratio="10", tiny_bytes="1048576")
ZERO = D(0)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段错误，必填 {required or '无'}，可选 {optional or '无'}")


def array(value, name):
    if not isinstance(value, list):
        raise ValueError(f"{name} 必须为数组")
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.=/:-]{1,128}", value):
        raise ValueError("标识符无效")
    return value


def number(value, name, ratio=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{name} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError(f"{name} 数字格式错误")
    n = D(value)
    if not n.is_finite() or not ZERO <= n < D("1e24"):
        raise ValueError(f"{name} 超出范围")
    if not n:
        return ZERO
    if n.as_tuple().exponent < -6 or (not ratio and n != n.to_integral_value()):
        raise ValueError(f"{name} 精度错误或数量非整数")
    return n.normalize()


def fixed(n):
    return format(n, "f")


def rounded(n):
    return fixed(n.quantize(D("0.000001"), rounding=ROUND_HALF_UP).normalize())


def percent(count, total):
    return rounded(D(count) * D(100) / D(total)) if total else None


def instant(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}(?:T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z)?", value):
        raise ValueError("日期或 UTC 时间格式错误")
    stamp, dot, fraction = value.removesuffix("Z").partition(".")
    if dot:
        # Python 3.10 accepts only three or six fractional digits.
        stamp += "." + fraction.ljust(6, "0")
    return datetime.fromisoformat(stamp)


def dimensions(rows, flag):
    keys = set()
    current = {}
    histories = defaultdict(list)
    for i, row in enumerate(rows, 1):
        fields(row, "natural_key surrogate_key effective_from effective_to is_current")
        nk = identifier(row["natural_key"])
        sk = identifier(row["surrogate_key"])
        start = instant(row["effective_from"])
        end = None if row["effective_to"] is None else instant(row["effective_to"])
        if type(row["is_current"]) is not bool:
            raise ValueError("is_current 必须为布尔值")
        if sk in keys:
            flag("DUPLICATE_SURROGATE", f"维表第 {i} 行代理键 {sk} 重复")
        keys.add(sk)
        if row["is_current"]:
            if nk in current:
                flag("MULTIPLE_CURRENT", f"自然键 {nk} 第 {current[nk]}、{i} 行均为当前版本")
            else:
                current[nk] = i
        if end is not None and end <= start:
            flag("INVALID_INTERVAL", f"维表第 {i} 行 {sk} 结束时间未晚于开始时间")
            continue
        histories[nk].append((start, i, end))

    for nk in sorted(histories):
        # Track the union frontier, including open-ended and nested intervals.
        history = histories[nk]
        history.sort()
        _, owner, frontier = history[0]
        for start, i, end in history[1:]:
            where = f"自然键 {nk} 维表第 {owner}、{i} 行"
            if frontier is None or start < frontier:
                flag("OVERLAP", where + " 时间重叠")
            elif start > frontier:
                flag("GAP", where + " 时间断档", "WARN")
            if frontier is not None and (end is None or end > frontier):
                owner, frontier = i, end
    return keys


def facts(rows, keys, flag):
    seen = {}
    width = None
    missing = ZERO
    for i, row in enumerate(rows, 1):
        fields(row, "dimension_key grain")
        fk = identifier(row["dimension_key"])
        grain = tuple(identifier(x) for x in array(row["grain"], "grain"))
        if not grain or width is not None and len(grain) != width:
            raise ValueError("grain 必须非空且各行长度一致")
        width = len(grain)
        if fk not in keys:
            missing += D(1)
            flag("ORPHAN", f"事实表第 {i} 行外键 {fk} 缺少对应维表记录")
        if grain in seen:
            flag("DUPLICATE_GRAIN", f"事实表第 {seen[grain]}、{i} 行粒度重复")
        else:
            seen[grain] = i
    return dict(count=len(rows), orphan_count=int(missing), orphan_pct=percent(missing, len(rows)))


def distribution(values, label, policy, flag):
    ordered = sorted(values.values())
    n = D(len(ordered))
    mid = len(ordered) // 2
    median = ordered[mid] if len(ordered) % 2 else (ordered[mid-1] + ordered[mid]) / D(2)
    peak = ordered[-1]
    total = sum(ordered, ZERO)
    # Population CV = sqrt(n * sum(x²) - sum(x)²) / sum(x).
    cv = (n * sum((x*x for x in ordered), ZERO) - total*total).sqrt() / total if total else None
    ids = [k for k, v in values.items() if v == peak]
    level = "OK"
    for key, severity in (("critical_ratio", "CRITICAL"), ("warn_ratio", "WARN")):
        if peak > policy[key] * median:
            level = severity
            reason = "中位数为零且峰值为正" if not median else f"倾斜倍数超过 {fixed(policy[key])}"
            flag("SKEW_" + label.upper(), f"{label} 峰值分区 {', '.join(ids)}，{reason}", level)
            break
    return dict(max=fixed(peak), max_ids=ids, median=fixed(median),
                skew_ratio=rounded(peak / median) if median else None,
                cv=rounded(cv) if cv is not None else None, level=level)


def partitions(rows, policy, flag):
    if not rows:
        raise ValueError("partitions 不可为空")
    counts, sizes = {}, {}
    tiny = small = files = ZERO
    with_files = None
    for row in rows:
        fields(row, "id rows bytes", "file_sizes")
        key = identifier(row["id"])
        if key in counts:
            raise ValueError("分区 ID 重复")
        counts[key] = number(row["rows"], "rows")
        sizes[key] = number(row["bytes"], "bytes")
        if counts[key] and not sizes[key]:
            raise ValueError("非空分区字节数须为正")
        if sizes[key] < policy["tiny_bytes"]:
            tiny += D(1)
        supplied = "file_sizes" in row
        if with_files is not None and supplied != with_files:
            raise ValueError("file_sizes 必须全部提供或全部省略")
        with_files = supplied
        if supplied:
            subtotal = ZERO
            for value in array(row["file_sizes"], "file_sizes"):
                size = number(value, "file_sizes")
                subtotal += size
                files += D(1)
                if size < policy["tiny_bytes"]:
                    small += D(1)
            if subtotal != sizes[key]:
                raise ValueError("文件字节合计与分区不符")
    return dict(count=len(rows), tiny_pct=percent(tiny, len(rows)),
                file_count=int(files) if with_files else None, small_file_pct=percent(small, files),
                rows=distribution(counts, "rows", policy, flag),
                bytes=distribution(sizes, "bytes", policy, flag))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        fields(data, "dimensions facts partitions", "policy")
        overrides = data.get("policy", {})
        fields(overrides, "", " ".join(DEFAULTS))
        policy = {k: number(overrides.get(k, v), k, k.endswith("_ratio")) for k, v in DEFAULTS.items()}
        if not D(1) <= policy["warn_ratio"] < policy["critical_ratio"] or not policy["tiny_bytes"]:
            raise ValueError("要求 1 ≤ 预警倍数 < 严重倍数，微小字节阈值须为正")
        alerts = []

        def flag(code, message, level="CRITICAL"):
            alerts.append(dict(level=level, code=code, message=message))

        dims = array(data["dimensions"], "dimensions")
        keys = dimensions(dims, flag)
        fact = facts(array(data["facts"], "facts"), keys, flag)
        part = partitions(array(data["partitions"], "partitions"), policy, flag)
        status = "CRITICAL" if any(a["level"] == "CRITICAL" for a in alerts) else "WARN" if alerts else "OK"
        return dict(status=status, disclaimer=NOTICE, policy=dict(tag=POLICY, **{k: fixed(v) for k,v in policy.items()}),
                    dimension_count=len(dims), facts=fact, partitions=part, alerts=alerts)


def demo():
    return dict(dimensions=[
        dict(natural_key="N1", surrogate_key="S1", effective_from="2025-01-01",
             effective_to="2025-03-01", is_current=False),
        dict(natural_key="N1", surrogate_key="S2", effective_from="2025-02-01",
             effective_to=None, is_current=True),
        dict(natural_key="N2", surrogate_key="S3", effective_from="2025-01-01",
             effective_to=None, is_current=True)],
        facts=[dict(dimension_key="S3", grain=["A", "1"]), dict(dimension_key="S4", grain=["A", "1"])],
        partitions=[dict(id=k, rows=r, bytes=b, file_sizes=[b]) for k,r,b in
                    (("P1", 1000, 800000), ("P2", 1000, 900000), ("P3", 6000, 12000000))])


def markdown(report):
    p, f, t = report["partitions"], report["facts"], report["policy"]

    def show(x, suffix=""):
        return "—" if x is None else x + suffix

    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"**{report['status']}**　维表 {report['dimension_count']} 行，事实表 {f['count']} 行，"
             f"孤儿 {f['orphan_count']} 行（{show(f['orphan_pct'], '%')}）。", "",
             f"阈值（{t['tag']}）预警 > {t['warn_ratio']} 倍，严重 > {t['critical_ratio']} 倍，"
             f"微小分区及小文件 < {t['tiny_bytes']} 字节。", "", "## 分区健康", "",
             f"分区 {p['count']} 个，微小分区占 {show(p['tiny_pct'], '%')}，"
             f"小文件占 {show(p['small_file_pct'], '%')}。— 表示未提供或分母为零。", "",
             "|指标|最大值|峰值分区|中位数|倾斜倍数|总体 CV|等级|", "|---|---:|---|---:|---:|---:|---|"]
    for key, label in (("rows", "行数"), ("bytes", "字节")):
        s = p[key]
        lines.append(f"|{label}|{s['max']}|{', '.join(s['max_ids'])}|{s['median']}|"
                     f"{show(s['skew_ratio'])}|{show(s['cv'])}|{s['level']}|")
    lines += ["", "## 风险明细", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in report["alerts"])
    if not report["alerts"]:
        lines.append("未发现规则命中的异常。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def invalid_constant(_):
    raise ValueError("禁止非有限数值")


def json_decimal(token):
    # Check the original JSON token before Decimal loses the spelling.
    if "e" in token or "E" in token:
        raise ValueError("数值禁止使用科学计数法")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_int=D, parse_float=json_decimal, parse_constant=invalid_constant)
        report = calculate(data)
        print(markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))
    except (ValueError, DecimalException, OSError, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
