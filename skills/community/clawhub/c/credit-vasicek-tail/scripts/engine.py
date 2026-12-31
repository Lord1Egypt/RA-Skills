#!/usr/bin/env python3
"""单因子信贷尾部损失测算。"""

import argparse
from bisect import bisect_left
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
import json
from math import lcm
from pathlib import Path
import re
import sys


TITLE = "单因子信贷尾部损失测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或授信建议。"
ZERO, ONE = D("0"), D("1")
CENT = D("0.01")
DETAIL = D("0.000000000001")


def number(value, key="JSON"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,36}(?:\.[0-9]{1,36})?", token):
        raise ValueError(f"{key} 仅接受普通十进制，整数与小数部分各至多 36 位")
    n = D(token)
    return n if n else ZERO


def probability(value, key):
    n = number(value, key)
    if not ZERO <= n <= ONE:
        raise ValueError(f"{key} 必须在 [0,1] 内")
    return n


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class NumericToken(str):
    """保留 JSON 数字与字符串的类型差异。"""


def parse_token(token):
    # 保留原始普通小数写法，避免极小值再次校验时变成指数形式。
    number(token)
    return NumericToken(token)


def load_json(text):
    return json.loads(text, parse_int=parse_token, parse_float=parse_token,
                      parse_constant=parse_token, object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def read_table(rows):
    if not isinstance(rows, list) or len(rows) < 2:
        raise ValueError("cdf 至少需要两个节点")
    zs, fs = [], []
    for row in rows:
        fields(row, "z F")
        z, f = number(row["z"], "z"), probability(row["F"], "F")
        if zs and (z <= zs[-1] or f <= fs[-1]):
            raise ValueError("z 和 F 必须同时严格递增")
        zs.append(z)
        fs.append(f)
    return zs, fs


def interpolation_ratio(xs, ys, numerator, label, denominator=ONE):
    """在同一正分母下定位和插值，返回 Decimal 分子、分母，避免中途除法。"""
    if numerator < xs[0] * denominator or numerator > xs[-1] * denominator:
        raise ValueError(f"{label} 超出表范围，禁止外推")
    i = bisect_left(xs, numerator, key=lambda node: node * denominator)
    right = xs[i] * denominator
    if right == numerator:
        return ys[i], ONE
    left = xs[i-1] * denominator
    return ((right - numerator) * ys[i-1] + (numerator - left) * ys[i],
            right - left)


def quantile_factors(r):
    """返回 x = (a × z_p + b × z_c) / d 的三个系数。"""
    s = ONE - r
    with localcontext() as roots:
        roots.prec = 256
        root_r, root_s = r.sqrt(), s.sqrt()
        root_product = (r * s).sqrt()
    if root_r * root_r == r:
        return ONE, root_r, root_s
    # 分子分母同乘 sqrt(s)，保留 sqrt(r/s) 可约为有理数时的精确比例。
    return root_s, root_product, s


def portfolio_losses(terms, expected):
    """按分母归组后通分，避免逐笔循环小数相加改变等额限额判断。"""
    # 分母 n/d 对应乘数 d/n。仅用整数求公倍数，金额始终使用 Decimal。
    parts = [(amount, *den.as_integer_ratio()) for den, amount in terms.items()]
    common = lcm(*(n for _, n, _ in parts))
    with localcontext() as ctx:
        # 为金额、分母的整数比例及公倍数各保留足够位数。
        ctx.prec = 2 * ctx.prec + D(common).adjusted() + 1
        total = sum((amount * d * (common // n) for amount, n, d in parts), ZERO)
        return total / common, (total - expected * common) / common


def display(n, unit=None):
    if unit is not None:
        n = n.quantize(unit, rounding=ROUND_HALF_UP)
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def calculate(data):
    # 为 256 位平方根、两次反查、正查及敞口乘积留足中间位数。
    with localcontext(Context(prec=640, rounding=ROUND_HALF_UP)):
        return _calculate(data)


def _calculate(data):
    fields(data, "r c cdf exposures", "ul_limit")
    r = probability(data["r"], "r")
    if r == ONE:
        raise ValueError("相关系数 r 必须小于 1")
    c = probability(data["c"], "c")
    limit = number(data["ul_limit"], "ul_limit") if "ul_limit" in data else None
    if limit is not None and limit < ZERO:
        raise ValueError("ul_limit 不能为负")
    zs, fs = read_table(data["cdf"])
    zc_num, zc_den = interpolation_ratio(fs, zs, c, "c")
    factor_p, factor_c, scale = quantile_factors(r)
    shift = factor_c * zc_num
    rows = data["exposures"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("exposures 必须为非空数组")
    seen = set()
    details = []
    expected = ZERO
    tail_terms = {}
    for index, row in enumerate(rows, 1):
        fields(row, "id E L p")
        key = row["id"]
        if type(key) is not str or not re.fullmatch(r"[A-Za-z0-9_一-鿿.-]{1,64}", key):
            raise ValueError(f"第 {index} 笔 id 无效")
        if key in seen:
            raise ValueError("id 重复")
        seen.add(key)
        e = number(row["E"], "E")
        if e < ZERO:
            raise ValueError("E 不能为负")
        loss = probability(row["L"], "L")
        p = probability(row["p"], "p")
        zp_num, zp_den = interpolation_ratio(fs, zs, p, f"第 {index} 笔 p")
        # 先通分。端点比较和正查都使用同一个未除的 x。
        x_num = factor_p * zp_num * zc_den + shift * zp_den
        x_den = scale * zp_den * zc_den
        if r:
            q_num, q_den = interpolation_ratio(zs, fs, x_num, f"第 {index} 笔条件分位点", x_den)
        else:
            q_num, q_den = p, ONE
        base = e * loss
        el, tl_num = base * p, base * q_num
        expected += el
        tail_terms[q_den] = tail_terms.get(q_den, ZERO) + tl_num
        details.append(dict(id=key, E=display(e), L=display(loss), p=display(p),
                            z_p=display(zp_num / zp_den, DETAIL), x=display(x_num / x_den, DETAIL),
                            conditional_rate=display(q_num / q_den, DETAIL),
                            expected_loss=display(el, CENT), tail_loss=display(tl_num / q_den, CENT)))
    tail, ul = portfolio_losses(tail_terms, expected)
    alerts = []
    if limit is not None and ul >= limit:
        if ul > limit:
            alerts.append(dict(level="CRITICAL", code="UL_OVER", message="非预期损失超过拟议限额"))
        else:
            alerts.append(dict(level="WARNING", code="UL_AT", message="非预期损失等于拟议限额"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, r=display(r), c=display(c),
                z_c=display(zc_num / zc_den, DETAIL), ul_limit=display(limit) if limit is not None else None,
                exposures=details, expected_loss=display(expected, CENT),
                tail_loss=display(tail, CENT), unexpected_loss=display(ul, CENT), alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"限额状态为 {POLICY}。",
             "相关系数 {r}，置信度 {c}，对应分位点 {z_c}。".format(**report),
             "", "## 组合损失", "",
             "预期损失 {expected_loss}，尾部损失 {tail_loss}，非预期损失 {unexpected_loss}。".format(**report),
             "拟议限额为 " + (report["ul_limit"] or "未设置") + "，按舍入前金额比较。",
             "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append("- **{level}** {code}　{message}".format(**a))
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 逐笔测算", "",
              "|编号|敞口|损失率|违约率|违约分位点|条件分位点|条件违约率|预期损失|尾部损失|",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in report["exposures"]:
        lines.append("|{id}|{E}|{L}|{p}|{z_p}|{x}|{conditional_rate}|{expected_loss}|{tail_loss}|".format(**row))
    return "\n".join(lines)


def build_demo_data():
    return dict(r="0.16", c="0.99", ul_limit=50000,
                cdf=[dict(z=z, F=f) for z, f in [
                    (-3, "0.00135"), (-2, "0.02275"), (-1, "0.15866"), (0, "0.5"),
                    (1, "0.84134"), (2, "0.97725"), (3, "0.99865")]],
                exposures=[dict(id="A", E=1000000, L="0.45", p="0.02"),
                           dict(id="B", E=600000, L="0.4", p="0.04")])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="超限时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = load_json(raw.decode("utf-8-sig"))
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
