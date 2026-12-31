#!/usr/bin/env python3
"""供应链订货波动放大核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "供应链订货波动放大核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTE = "仅作辅助核算，不构成最终审计结论。"
ZERO = D(0)
ONE = D(1)


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数量及阈值须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", str(value)) and not isinstance(value, D):
        raise ValueError("仅接受普通十进制，整数最多24位，小数最多12位")
    n = D(value)
    if not n.is_finite() or n < ZERO or n.adjusted() >= 24 or n.as_tuple().exponent < -12:
        raise ValueError("数量或阈值越界")
    return n or ZERO


def parse_decimal(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_json(raw):
    return json.loads(raw, parse_float=parse_decimal, parse_int=parse_decimal,
                      parse_constant=parse_decimal, object_pairs_hook=unique_object)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("对象字段缺失或多余，应包含 " + "、".join(sorted(required)))


def display(ratio):
    if ratio is None:
        return None
    a, b = ratio
    value = (a / b).quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    return format(value, "f").rstrip("0").rstrip(".") if value else "0"


def moments(series):
    n = D(len(series))
    total = sum(series, ZERO)
    # 用精确和式保留方差分子，避免先舍入均值。
    spread = n * sum((x * x for x in series), ZERO) - total * total
    cv2 = (spread, total * total) if total else None
    return dict(mean=display((total, n)), variance=display((spread, n * n)),
                cv2=display(cv2)), cv2


def gain(demand, orders):
    if demand is None or orders is None or not demand[0]:
        return None
    return orders[0] * demand[1], orders[1] * demand[0]


def calculate(data):
    # 每个和式平方至多82位，每层增益分子/分母至多164位。
    # 32层连乘、端点交叉相乘及最终除法均预留保护位。
    with localcontext() as ctx:
        ctx.prec = 11000
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, {"periods", "echelons"}, {"critical_gain"})
    periods, rows = data["periods"], data["echelons"]
    if not isinstance(periods, list) or not 2 <= len(periods) <= 10000:
        raise ValueError("须有2至10000期")
    previous = None
    for p in periods:
        if isinstance(p, bool) or not isinstance(p, (int, D)):
            raise ValueError("期号须为数字")
        current = number(p)
        if current != current.to_integral_value() or (previous is not None and current != previous + ONE):
            raise ValueError("期号须为连续递增的非负整数")
        previous = current
    if not isinstance(rows, list) or not 1 <= len(rows) <= 32:
        raise ValueError("须有1至32层")
    limit = number(data.get("critical_gain", 2))
    if not limit:
        raise ValueError("critical_gain 须大于零")
    alerts, results, seen = [], [], set()
    product = (ONE, ONE)
    linked = True
    last_orders = None

    def check(scope, ratio):
        if ratio is not None and ratio[0] > limit * ratio[1]:
            alerts.append(dict(level="CRITICAL", code="GAIN_HIGH", message=f"{scope}增益超过拟议阈值"))

    for row in rows:
        fields(row, {"id", "demand", "orders"})
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", key) or key in seen:
            raise ValueError("层级标识无效或重复")
        seen.add(key)
        for name in ("demand", "orders"):
            if not isinstance(row[name], list) or len(row[name]) != len(periods):
                raise ValueError(f"{key} 的 {name} 必须逐期齐全")
        demand, orders = ([number(v) for v in row[name]] for name in ("demand", "orders"))
        if last_orders is not None and last_orders != demand:
            linked = False
            index = next(i for i, pair in enumerate(zip(last_orders, demand)) if pair[0] != pair[1])
            alerts.append(dict(level="CRITICAL", code="LINK_CONFLICT",
                               message=f"{results[-1]['id']}订货与{key}需求首次不符于第{int(periods[index])}期"))
        ds, dc = moments(demand)
        os, oc = moments(orders)
        if last_orders is None:
            first = dc
        last_orders = orders
        if dc is None or not dc[0]:
            alerts.append(dict(level="WARNING", code="CONSTANT_DEMAND",
                               message=f"{key}需求恒定，增益分母不可用"))
        if dc is None or oc is None:
            alerts.append(dict(level="WARNING", code="ZERO_MEAN",
                               message=f"{key}需求或订货均值为零，对应变异系数无定义"))
        ratio = gain(dc, oc)
        check(f"层级 {key} ", ratio)
        results.append(dict(id=key, demand=ds, orders=os, gain=display(ratio)))
        if ratio is None or product is None:
            product = None
        else:
            product = product[0] * ratio[0], product[1] * ratio[1]

    endpoint = gain(first, oc) if linked else None
    if not linked:
        product = None
    if len(rows) > 1:
        check("端点", endpoint)
    status = "UNDEFINED" if linked else "CONFLICT"
    if product is not None and endpoint is not None:
        if product[0] * endpoint[1] == product[1] * endpoint[0]:
            status = "MATCH"
        else:
            status = "CONFLICT"
            alerts.append(dict(level="CRITICAL", code="GAIN_CONFLICT", message="连乘与端点增益不符"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTE, critical_gain=display((limit, ONE)),
                periods=[int(p) for p in periods], echelons=results, alerts=alerts,
                chain=dict(linked=linked, product=display(product), endpoint=display(endpoint), status=status))


def demo():
    return dict(periods=[1, 2, 3, 4], echelons=[
        dict(id="零售", demand=[90, 110, 90, 110], orders=[95, 105, 95, 105]),
        dict(id="分拨", demand=[95, 105, 95, 105], orders=[80, 120, 80, 120])])


def markdown(r):
    def show(value):
        return value if value is not None else "无定义"

    c, p = r["chain"], r["periods"]
    lines = [f"# {TITLE}", "", NOTE, "", f"第 {p[0]} 至 {p[-1]} 期，共 {len(p)} 期。"
             f"增益阈值 {r['critical_gain']}（{POLICY}），按未舍入值判断。", "",
             "## 分层核算", "", "|层级|序列|均值|总体方差|变异系数平方|层级增益|",
             "|---|---|---:|---:|---:|---:|"]
    for row in r["echelons"]:
        for name, label in (("demand", "需求"), ("orders", "订货")):
            s = row[name]
            g = show(row["gain"]) if name == "orders" else "—"
            lines.append(f"|`{row['id']}`|{label}|{s['mean']}|{s['variance']}|{show(s['cv2'])}|{g}|")
    lines += ["", "## 链路核对", "", f"连乘 {show(c['product'])}，端点 {show(c['endpoint'])}，"
              f"核对结果 {c['status']}。", "", "## 风险提示", ""]
    lines.extend([f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"]] or ["无预警。"])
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
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else read_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
