#!/usr/bin/env python3
"""离线核验单表汇总或两侧完整行快照。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "跨库迁移与日终 ETL 对账引擎（总行数/金额校验和/主键差集/空值率漂移确定性核验）"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核验，结果不构成最终审计结论或正式认证。"
ZERO = D(0)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(required))


def name(s):
    if not isinstance(s, str) or not s or s.strip() != s or not s.isprintable():
        raise ValueError("字段名或文本主键须为无首尾空白的非空可打印字符串")
    return s


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, D, str)):
        raise ValueError("需要十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError("十进制字符串格式错误")
    n = D(value)
    if not n.is_finite() or n.adjusted() >= 38 or n.as_tuple().exponent < -18:
        raise ValueError("仅支持有限数，整数部分最多38位，小数最多18位")
    return n if n else ZERO


def fmt(n):
    s = format(n, "f") if n else "0"
    return s.rstrip("0").rstrip(".") if "." in s else s


def rate(value):
    n = number(value)
    if not ZERO <= n <= 1:
        raise ValueError("空值率与容差须在 [0,1] 内")
    return n


def summary(obj):
    fields(obj, ("row_count", "distinct_key_count", "sums", "null_rates"))
    rows, keys = obj["row_count"], obj["distinct_key_count"]
    if (type(rows) is not int or type(keys) is not int or
            not 0 <= keys <= rows or bool(rows) != bool(keys)):
        raise ValueError("行数与非空主键去重数须为合理的非负整数")
    number(rows)
    if not isinstance(obj["sums"], dict) or not isinstance(obj["null_rates"], dict):
        raise ValueError("sums 和 null_rates 须为对象")
    sums = {name(k): number(v) for k, v in obj["sums"].items()}
    rates = {name(k): rate(v) for k, v in obj["null_rates"].items()}
    if not rows and (any(sums.values()) or any(rates.values())):
        raise ValueError("空表合计及空值率须为零")
    if any(rates.get(k) == 1 and v for k, v in sums.items()):
        raise ValueError("全空列合计须为零")
    return D(rows), D(keys), sums, rates


def cell(v):
    if isinstance(v, str):
        v.encode("utf-8")
    if v is None or isinstance(v, str):
        return ("null" if v is None else "text", v)
    return ("number", fmt(number(v)))


def index_rows(rows, pk, columns):
    if not isinstance(rows, list):
        raise ValueError("逐行模式需要数组")
    groups = {}
    totals = dict.fromkeys(columns, ZERO)
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or pk not in row or not columns <= row.keys():
            raise ValueError(f"第 {i} 行缺主键或求和列（从0起）")
        key = row[pk]
        if type(key) is int:
            number(key)
        else:
            name(key)
        groups.setdefault(key, []).append(i)
        for field, value in row.items():
            name(field)
            if field in columns and value is not None:
                totals[field] += number(value)
            else:
                cell(value)
    return groups, (D(len(rows)), D(len(groups)), totals, {})


def compare_rows(data, diff):
    pk = name(data["primary_key"])
    cols = data.get("sum_columns", [])
    if not isinstance(cols, list):
        raise ValueError("sum_columns 须为数组")
    columns = {name(c) for c in cols}
    if len(columns) != len(cols) or pk in columns:
        raise ValueError("求和列重复或包含主键")
    left, source = index_rows(data["source"], pk, columns)
    right, target = index_rows(data["target"], pk, columns)
    for side, groups, other, bucket in (
        ("source", left, right, "missing_in_target"),
        ("target", right, left, "extra_in_target"),
    ):
        for key, indices in groups.items():
            if key not in other:
                diff[bucket].append(dict(key=key, indices=indices))
            if len(indices) > 1:
                diff["duplicate_keys"].append(dict(side=side, key=key, indices=indices))

    def read(row, field):
        if field not in row:
            return ("absent", None)
        value = row[field]
        return cell(number(value) if field in columns and value is not None else value)

    for key, indices in left.items():
        if len(indices) != 1 or len(right.get(key, [])) != 1:
            continue
        i, j = indices[0], right[key][0]
        a, b = data["source"][i], data["target"][j]
        for field in sorted((a.keys() | b.keys()) - {pk}):
            x, y = read(a, field), read(b, field)
            if x != y:
                diff["field_mismatches"].append(dict(
                    key=key, source_index=i, target_index=j, field=field, source=x, target=y))
    return source, target


def calculate(data):
    # 38 integer + 18 fractional digits, with headroom for all addressable rows.
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return reconcile(data)


def reconcile(data):
    base = ("mode", "source", "target")
    diff = dict(missing_in_target=[], extra_in_target=[], duplicate_keys=[], field_mismatches=[])
    if not isinstance(data, dict) or data.get("mode") not in ("summary", "records"):
        raise ValueError("mode 须为 summary 或 records")
    if data["mode"] == "summary":
        fields(data, base, ("null_rate_tolerance",))
        tolerance = rate(data.get("null_rate_tolerance", 0))
        a, b = summary(data["source"]), summary(data["target"])
        if a[2].keys() != b[2].keys() or a[3].keys() != b[3].keys():
            raise ValueError("两侧求和列、空值率列须分别一致")
    else:
        fields(data, base + ("primary_key",), ("sum_columns",))
        tolerance = None
        a, b = compare_rows(data, diff)

    checks = []
    alerts = []

    def check(metric, column, x, y, limit=ZERO):
        delta = y - x
        level = "CRITICAL" if abs(delta) > limit else "WARNING" if delta else "OK"
        checks.append(dict(metric=metric, column=column, source=fmt(x), target=fmt(y),
                           delta=fmt(delta), level=level))
        if level != "OK":
            alerts.append(dict(level=level, code=metric, field=column))

    check("row_count", None, a[0], b[0])
    check("distinct_key_count", None, a[1], b[1])
    for k in sorted(a[2]):
        check("sum", k, a[2][k], b[2][k])
    for k in sorted(a[3]):
        check("null_rate", k, a[3][k], b[3][k], tolerance)
    if tolerance is not None:
        for side, stats in (("source", a), ("target", b)):
            if stats[0] != stats[1]:
                alerts.append(dict(level="CRITICAL", code="duplicate_keys", field=side))
    for code, items in diff.items():
        if items:
            alerts.append(dict(level="CRITICAL", code=code, field=None))
    critical = len([v for v in alerts if v["level"] == "CRITICAL"])
    return dict(mode=data["mode"], policy=POLICY, disclaimer=NOTICE,
                primary_key=data.get("primary_key"),
                null_rate_tolerance=None if tolerance is None else fmt(tolerance),
                status="UNBALANCED" if critical else "BALANCED",
                net_discrepancy=dict(row_count=fmt(b[0]-a[0]), distinct_key_count=fmt(b[1]-a[1]),
                                     sums={k: fmt(b[2][k]-a[2][k]) for k in sorted(a[2])}),
                checks=checks, differences=diff, alerts=alerts,
                certificate=dict(critical=critical, warnings=len([v for v in alerts if v["level"] == "WARNING"]),
                                 difference_counts={k: len(v) for k, v in diff.items()}))


def demo():
    return dict(mode="records", primary_key="id", sum_columns=["amount"],
                source=[dict(id="A", amount="10.20"), dict(id="B", amount=5),
                        dict(id="C", amount=7), dict(id="D", amount=2)],
                target=[dict(id="A", amount="10.2"), dict(id="B", amount="4.99"),
                        dict(id="D", amount=2), dict(id="D", amount=2), dict(id="E", amount=4)])


def markdown(r):
    cert = r["certificate"]
    lines = [f"# {TITLE}", "", f"## 对账凭证摘要 · {r['status']}",
             f"模式 {r['mode']}，严重告警 {cert['critical']}，提醒 {cert['warnings']}。",
             "", f"阈值均为{POLICY}。空值率容差 {r['null_rate_tolerance'] or '不适用'}。",
             "", NOTICE, "", "## 汇总校验（净差额为目标减源）", "",
             "|指标|列|源|目标|净差额|级别|", "|---|---|---:|---:|---:|---|"]
    labels = dict(row_count="总行数", distinct_key_count="去重键数", sum="合计", null_rate="空值率")
    for item in r["checks"]:
        col = (item["column"] or "—").replace("&", "&amp;").replace("<", "&lt;").replace("|", "&#124;")
        lines.append(f"|{labels[item['metric']]}|{col}|{item['source']}|{item['target']}|"
                     f"{item['delta']}|{item['level']}|")
    lines += ["", "## 告警与定位（数组下标从 0 起）", ""]
    for title, items in [("告警", r["alerts"]), *r["differences"].items()]:
        if items:
            lines += [f"### {title}（{len(items)}）", "", "~~~jsonl",
                      *[json.dumps(item, ensure_ascii=False) for item in items], "~~~", ""]
    if not r["alerts"]:
        lines.append("未发现差异。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def invalid_constant(token):
    raise ValueError("禁止非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--demo", action="store_true")
    choice.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_float=D, parse_constant=invalid_constant,
                              object_pairs_hook=unique)
        report = calculate(data)
        output = markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2)
        output.encode("utf-8")
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(output)
    return 2 if args.strict_exit and report["status"] == "UNBALANCED" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
