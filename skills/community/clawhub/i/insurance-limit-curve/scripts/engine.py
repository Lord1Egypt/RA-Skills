#!/usr/bin/env python3
"""赔偿限额提升因子测算。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "赔偿限额提升因子测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审核、承保决定或正式报价。"
ZERO = D("0")
ONE = D("1")
TWO = D("2")
CENT = D("0.01")
SIX = D("0.000001")


def number(value, key="JSON"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = str(value)
    if isinstance(value, D) and value.is_finite():
        if not -18 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 精度无效")
        token = format(value, "f")
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", token):
        raise ValueError(f"{key} 仅接受普通十进制，整数最多30位，小数最多18位")
    n = D(token)
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_input(raw):
    return json.loads(raw, parse_int=number, parse_float=number,
                      parse_constant=number, object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def curve(rows):
    if not isinstance(rows, list) or len(rows) < 2:
        raise ValueError("knots 至少需要两个节点")
    points = []
    seen = set()
    for row in rows:
        fields(row, "id severity survival")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
            raise ValueError("节点 id 格式无效")
        if key in seen:
            raise ValueError("节点 id 重复")
        seen.add(key)
        x = number(row["severity"], "severity")
        p = number(row["survival"], "survival")
        if p > ONE or (points and p > points[-1][1]):
            raise ValueError("生存概率须在 [0,1] 且不得上升")
        if (not points and x != ZERO) or (points and x <= points[-1][0]):
            raise ValueError("损失金额须自零严格递增")
        points.append((x, p))
    return points


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(n, unit):
    return format(n.quantize(unit, rounding=ROUND_HALF_UP), "f")


def limited(points, limit):
    # 保留末段的公共分母，避免循环小数在恰好半分时改变舍入方向。
    twice_area = ZERO
    for (x, p), (y, q) in zip(points, points[1:]):
        width = y - x
        if limit <= y:
            offset = limit - x
            survival_num = p * (y - limit) + q * offset
            area_num = twice_area * width + offset * (p * width + survival_num)
            area_den = TWO * width
            row = dict(limit=plain(limit), survival=rounded(survival_num / width, SIX),
                       lev=rounded(area_num / area_den, CENT))
            return row, area_num, area_den
        twice_area += width * (p + q)
    raise ValueError("限额超过曲线末节点，禁止外推")


def calculate(data):
    # 最多 48 位输入系数，交叉相乘与保费乘积最多含五个输入因子。
    with localcontext(Context(prec=320, rounding=ROUND_HALF_UP)):
        fields(data, "base_premium base_limit requested_limit knots", "premium_cap")
        points = curve(data["knots"])
        premium = number(data["base_premium"], "base_premium")
        low = number(data["base_limit"], "base_limit")
        high = number(data["requested_limit"], "requested_limit")
        if not premium or not low or high < low:
            raise ValueError("基准保费和基准限额须为正，申请限额不得低于基准")
        base, bn, bd = limited(points, low)
        requested, rn, rd = limited(points, high)
        if not bn:
            raise ValueError("基准限额期望值为零，无法计算因子")
        numerator, denominator = rn * bd, bn * rd
        price = premium * numerator / denominator
        alerts = []
        cap = None
        if "premium_cap" in data:
            cap = number(data["premium_cap"], "premium_cap")
            if cap != cap.quantize(CENT):
                raise ValueError("保费上限须为整分")
            payable = price.quantize(CENT, rounding=ROUND_HALF_UP)
            if payable > cap:
                alerts.append(dict(level="CRITICAL", code="CAP_EXCEEDED", message="重算保费超过拟议上限"))
            elif payable == cap:
                alerts.append(dict(level="WARNING", code="CAP_REACHED", message="重算保费达到拟议上限"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    base_premium=plain(premium), base=base, requested=requested,
                    factor=rounded(numerator / denominator, SIX),
                    repriced_premium=rounded(price, CENT),
                    premium_cap=None if cap is None else rounded(cap, CENT), alerts=alerts)


def build_demo_data():
    return dict(base_premium=6000, base_limit=50000, requested_limit=150000,
                premium_cap=10000, knots=[
                    dict(id="A", severity=0, survival=1),
                    dict(id="B", severity=100000, survival="0.4"),
                    dict(id="C", severity=200000, survival="0.1")])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"参数状态为{r['policy']}。金额单位为元。",
             "", "## 限额测算", "", "|方案|限额|生存概率|限额期望值|", "|---|---:|---:|---:|"]
    for label, row in (("基准", r["base"]), ("申请", r["requested"])):
        lines.append(f"|{label}|{row['limit']}|{row['survival']}|{row['lev']}|")
    lines += ["", f"基准保费 {r['base_premium']}，提升因子 {r['factor']}，"
              f"重算保费 **{r['repriced_premium']}**。", "", "## 风险提示", "",
              f"拟议保费上限 {r['premium_cap'] or '未设置'}。"]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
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
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_input(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
