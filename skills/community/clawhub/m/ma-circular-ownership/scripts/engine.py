#!/usr/bin/env python3
"""交叉持股穿透估值测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "交叉持股穿透估值测算"
NOTICE = "仅为辅助测算工具，不构成最终审计结论或投资建议。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
CRITICAL_MAX = D("0.01")
WARN_MAX = D("0.05")
ONE = D("1")
CENT = D("0.01")
DEMO = {"cases": [
    {"id": "BASE", "A": "900000", "B": "800000", "x": "0.1", "y": "0.2"},
    {"id": "REVIEW", "A": "900000", "B": "800000", "x": "0.98", "y": "0.98"},
    {"id": "STRESS", "A": "900000", "B": "800000", "x": "0.999", "y": "0.999"},
]}


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,100}(?:\.[0-9]{1,100})?", token):
        raise ValueError("仅接受普通十进制数，整数和小数部分各最多 100 位")
    return D(token)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("JSON 字段重复")
        obj[key] = value
    return obj


def parse_json(raw):
    return json.loads(raw, parse_float=decimal_token, parse_int=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = decimal_token(str(value)) if not isinstance(value, D) else value
    if (not n.is_finite() or n.as_tuple().exponent < -100 or n.adjusted() >= 100
            or n < 0 or (key in ("x", "y") and n > ONE)):
        raise ValueError(f"{key} 超出范围，独立价值须非负，持股比例须在 [0,1]")
    return n if n else D("0")


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else D("0.00"), "f")


def solve(row, case_id):
    a, b, x, y = (number(row[k], k) for k in ("A", "B", "x", "y"))
    det = ONE - x * y
    if not det:
        raise ValueError(f"{case_id} 行列式为零，无法唯一求解")
    na, nb = a + x * b, b + y * a
    oa, ob = ONE - y, ONE - x
    # 保留公共分母，先对账再除法，避免循环小数产生虚假差异。
    va, vb = na * oa, nb * ob
    total = a + b
    delta = va + vb - total * det
    level = "OK"
    if delta or det <= CRITICAL_MAX:
        level = "CRITICAL"
    elif det <= WARN_MAX:
        level = "WARN"
    outside_a, outside_b = money(va / det), money(vb / det)
    outside_total = money((va + vb) / det)
    return dict(id=case_id, A=plain(a), B=plain(b), x=plain(x), y=plain(y),
                determinant=plain(det), gross_A=money(na / det), gross_B=money(nb / det),
                outside_share_A=plain(oa), outside_share_B=plain(ob),
                outside_A=outside_a, outside_B=outside_b, outside_total=outside_total,
                standalone_total=money(total), difference=money(delta / det),
                reconciled=not delta,
                rounding_gap=money(D(outside_a) + D(outside_b) - D(outside_total)),
                level=level)


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError("输入必须为对象")
    if set(data) == {"cases"}:
        rows = data["cases"]
    elif set(data) == {"A", "B", "x", "y"}:
        rows = [dict(data, id="BASE")]
    else:
        raise ValueError("须提供 A、B、x、y 或 cases")
    if not isinstance(rows, list) or not rows:
        raise ValueError("cases 必须为非空数组")
    results = []
    seen = set()
    with localcontext() as ctx:
        # 输入各至多 100 位整数和 100 位小数。公共分子最多 300 位小数，
        # 行列式最多 200 位小数。800 位足以保留分位舍入所需的保护位。
        ctx.prec = 800
        ctx.rounding = ROUND_HALF_UP
        for row in rows:
            if not isinstance(row, dict) or set(row) != {"id", "A", "B", "x", "y"}:
                raise ValueError("每个场景仅允许且必须包含 id、A、B、x、y")
            key = row["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
                raise ValueError("场景 id 格式无效")
            if key in seen:
                raise ValueError("场景 id 重复")
            seen.add(key)
            results.append(solve(row, key))
    return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY,
                critical_max=plain(CRITICAL_MAX), warn_max=plain(WARN_MAX), cases=results)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"行列式阈值（{POLICY}）按顺序判断，≤ {CRITICAL_MAX} 为 CRITICAL，"
             f"≤ {WARN_MAX} 为 WARN。对账不符为 CRITICAL。", ""]
    for r in report["cases"]:
        lines.extend([
            f"## `{r['id']}` · {r['level']}", "",
            f"A 持 B 比例 {r['x']}，B 持 A 比例 {r['y']}，行列式 {r['determinant']}。", "",
            "|主体|独立价值|含互持价值|外部持股比例|外部权益价值|",
            "|---|---:|---:|---:|---:|",
            *[f"|{k}|{r[k]}|{r['gross_'+k]}|{r['outside_share_'+k]}|{r['outside_'+k]}|"
              for k in ("A", "B")], "",
            f"外部合计 {r['outside_total']}，独立合计 {r['standalone_total']}，"
            f"差额 {r['difference']}，对账{'一致' if r['reconciled'] else '不符'}。"
            f"分项舍入尾差 {r['rounding_gap']}。", ""])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", metavar="PATH")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    try:
        args = parser.parse_args(argv)
        if args.demo:
            data = DEMO
        else:
            raw = (sys.stdin.buffer.read().decode("utf-8") if args.input == "-"
                   else Path(args.input).read_text(encoding="utf-8"))
            data = parse_json(raw)
        report = calculate(data)
        print(render_markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, indent=2))
        return 2 if args.strict_exit and any(
            r["level"] == "CRITICAL" for r in report["cases"]) else 0
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"输入错误：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
