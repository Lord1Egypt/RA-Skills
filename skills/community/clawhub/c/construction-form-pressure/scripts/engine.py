#!/usr/bin/env python3
"""模板侧压分段合力核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "模板侧压分段合力核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助核算工具，不构成最终审计、设计或施工安全结论。"
STEP = D("0.000001")
ZERO = D("0")
TWO, THREE, SIX = D("2"), D("3"), D("6")
REQUIRED = ("H", "g", "P", "w")


def plain(value):
    if not value:
        return "0"
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(value):
    return plain(value.quantize(STEP, rounding=ROUND_HALF_UP))


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,40}(?:\.[0-9]{1,24})?", token):
        raise ValueError("须用普通十进制数，整数最多 40 位，小数最多 24 位")
    n = D(token)
    return n if n else ZERO


def positive(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为数值")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 40 or not -24 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 数值无效")
        n = value
    else:
        n = decimal_token(str(value))
    if n <= ZERO:
        raise ValueError(f"{key} 必须大于零")
    return n


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json(text):
    return json.loads(text, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def compute(row, case_id):
    values = {k: positive(row[k], k) for k in REQUIRED}
    H, g, P, w = values.values()
    # h = q/g。保留公共分母，避免循环小数在临界舍入点引入误差。
    bottom = g * H
    q = min(bottom, P)
    remainder = bottom - q
    force_den = TWO * g
    moment_den = SIX * g * g
    tri = w * q * q
    rect = TWO * w * P * remainder
    tri_m = TWO * tri * q
    rect_m = THREE * w * P * remainder * (bottom + q)
    total = tri + rect
    moment = tri_m + rect_m
    force = rounded(total / force_den)
    declared = None
    alerts = []
    if "declared_force_kN" in row:
        declared = plain(positive(row["declared_force_kN"], "declared_force_kN"))
        if rounded(D(declared)) != force:
            alerts.append(dict(level="CRITICAL", code="FORCE_CONFLICT",
                               message="申报合力与分段积分合力按六位小数核对不一致。"))
    return dict(id=case_id, inputs={k: plain(v) for k, v in values.items()},
                declared_force_kN=declared, h_m=rounded(q / g),
                triangle_kN=rounded(tri / force_den), rectangle_kN=rounded(rect / force_den),
                triangle_moment_kNm=rounded(tri_m / moment_den),
                rectangle_moment_kNm=rounded(rect_m / moment_den),
                total_force_kN=force, top_moment_kNm=rounded(moment / moment_den),
                depth_m=rounded(moment / (THREE * g * total)), alerts=alerts)


def calculate(data):
    if not isinstance(data, dict):
        raise ValueError("根节点必须是对象")
    batch = "cases" in data
    if batch and set(data) != {"cases"}:
        raise ValueError("批量输入只能包含 cases")
    rows = data["cases"] if batch else [data]
    if not isinstance(rows, list) or not rows:
        raise ValueError("cases 必须为非空数组")
    seen = set()
    results = []
    with localcontext() as ctx:
        # 最长乘积含六个至多 64 位的因子，另留除法和舍入保护位。
        ctx.prec = 512
        ctx.rounding = ROUND_HALF_UP
        for row in rows:
            if not isinstance(row, dict) or not set(REQUIRED) <= row.keys() or (
                    row.keys() - set(REQUIRED) - {"id", "declared_force_kN"}):
                raise ValueError("必填 H、g、P、w，仅允许附加 id、declared_force_kN")
            key = row.get("id", None if batch else "single")
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
                raise ValueError("工况 id 无效或缺失")
            if key in seen:
                raise ValueError("工况 id 重复")
            seen.add(key)
            results.append(compute(row, key))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results)


def build_demo_data():
    return {"cases": [dict(id="A", H=2, g=24, P=60, w=1),
                      dict(id="B", H=4, g=24, P=48, w="1.5", declared_force_kN=210)]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"压力上限 P 为{POLICY}。{NOTICE}", "",
             "深度从浇筑顶面向下量取。结果独立舍入至六位小数。"]
    for r in report["results"]:
        v = r["inputs"]
        lines += ["", f"## 工况 `{r['id']}`", "",
                  f"H = {v['H']} m，g = {v['g']} kN/m³，P = {v['P']} kPa，w = {v['w']} m。",
                  f"分界深度 {r['h_m']} m，合力作用深度 **{r['depth_m']} m**。", "",
                  "|区段|合力 (kN)|对顶面力矩 (kN·m)|", "|---|---:|---:|",
                  f"|三角形|{r['triangle_kN']}|{r['triangle_moment_kNm']}|",
                  f"|矩形|{r['rectangle_kN']}|{r['rectangle_moment_kNm']}|",
                  f"|合计|{r['total_force_kN']}|{r['top_moment_kNm']}|", ""]
        if r["declared_force_kN"] is None:
            lines.append("未提供申报合力，未核对。")
        else:
            lines.append(f"申报合力 {r['declared_force_kN']} kN。")
            if not r["alerts"]:
                lines.append("核对一致。")
            for a in r["alerts"]:
                lines.append(f"- **{a['level']}** {a['code']} {a['message']}")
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
    parser.add_argument("--strict-exit", action="store_true", help="合力冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for r in report["results"] for a in r["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
