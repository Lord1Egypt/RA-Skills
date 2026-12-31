#!/usr/bin/env python3
"""恒线速端面车削单刀工时与机时费。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "恒线速车削工时积分"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作工时与费用估算辅助工具，不构成最终审核或机床操作指令。"
FACTORS = ("outer_mm", "inner_mm", "v", "f", "rpm_cap", "pi", "rate_per_hour")
REQUIRED = {"id", *FACTORS}
ZERO = D(0)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?[0-9]{1,36}(?:\.[0-9]{1,36})?", token):
        raise ValueError(f"{key} 格式无效，整数和小数部分各限 36 位")
    n = D(value)
    if n < ZERO or (not n and key != "inner_mm"):
        raise ValueError(f"{key} 仅内径允许为零，其余数值必须为正")
    return n or ZERO


def parse_token(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    if len(token) > 74:
        raise ValueError("数值过长")
    return D(token)


def reject_constant(token):
    raise ValueError("不接受非有限数")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=parse_token, parse_int=parse_token,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def rounded(num, den, places=6):
    # 用余数判定半单位，避免循环小数在舍入边界二次舍入。
    units, remainder = divmod(num.scaleb(places), den)
    if remainder * 2 >= den:
        units += 1
    return format(units.scaleb(-places).quantize(D(1).scaleb(-places),
                                                rounding=ROUND_HALF_UP), "f")


def operation(row, seen, alerts):
    if not isinstance(row, dict) or not REQUIRED <= row.keys() <= REQUIRED | {"max_minutes"}:
        raise ValueError("刀次字段缺失或多余")
    ident = row["id"]
    if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,64}", ident):
        raise ValueError("刀次 ID 无效")
    if ident in seen:
        raise ValueError("刀次 ID 重复")
    seen.add(ident)
    outer, inner, v, f, rpm, pi, rate = (number(row[k], k) for k in FACTORS)
    if inner > outer:
        raise ValueError("内径不可大于外径")
    limit = number(row["max_minutes"], "max_minutes") if "max_minutes" in row else None

    # 将所有直径乘以 y，分界点 x/y 无须提前取近似值。
    x, y = 1000 * v, pi * rpm
    low, high = inner * y, outer * y
    split = min(high, max(low, x))
    # 两段通分至 4000 f v y²。限转项利用 y/R = pi。
    den = 4000 * f * v * y * y
    capped = 2 * pi * x * (split - low)
    free = pi * (high - split) * (high + split)
    total = capped + free
    if limit is not None and total > limit * den:
        alerts.append(dict(id=ident, level="CRITICAL", code="TIME_LIMIT_EXCEEDED",
                           message="未舍入工时超过拟议单刀工时上限"))

    def plain(n):
        return format(n.normalize(), "f")

    return dict(id=ident, rpm_cap=plain(rpm), rate_per_hour=plain(rate),
                max_minutes=plain(limit) if limit is not None else None,
                transition_mm=rounded(x, y), split_mm=rounded(split, y),
                capped_minutes=rounded(capped, den), free_minutes=rounded(free, den),
                total_minutes=rounded(total, den), cost=rounded(total * rate, den * 60, 2))


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"operations"}:
        raise ValueError("根对象仅允许 operations 字段")
    rows = data["operations"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("operations 必须为非空数组")
    with localcontext() as ctx:
        # 最长乘积含 7 个至多 72 位的因子，另留常量、进位及输出位。
        ctx.prec = 600
        ctx.rounding = ROUND_HALF_UP
        seen, alerts = set(), []
        results = [operation(row, seen, alerts) for row in rows]
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    operations=results, alerts=alerts)


def build_demo_data():
    base = dict(outer_mm=120, inner_mm=60, v=120, f="0.2",
                rpm_cap=1000, pi="3.14159265", rate_per_hour=180)
    return dict(operations=[dict(base, id="A", max_minutes=1),
                            dict(base, id="B", inner_mm=0, max_minutes="0.4")])


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"限转及工时上限均为{POLICY}。",
             "", "## 单刀工时与机时费", "",
             "|刀次|限转 rpm|理论分界 mm|实际分界 mm|限转 min|恒线速 min|合计 min|上限 min|元/小时|费用 元|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in report["operations"]:
        lines.append(f"|`{r['id']}`|{r['rpm_cap']}|{r['transition_mm']}|{r['split_mm']}|"
                     f"{r['capped_minutes']}|{r['free_minutes']}|{r['total_minutes']}|"
                     f"{r['max_minutes'] or '未设'}|{r['rate_per_hour']}|{r['cost']}|")
    lines.extend(["", "## 工时预警", ""])
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** `{a['id']}` {a['code']} {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重预警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
