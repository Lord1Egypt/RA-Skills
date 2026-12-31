#!/usr/bin/env python3
"""药品拆零包装结余复核。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "药品拆零包装结余复核"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供库存复核辅助使用，不构成最终审计结论或发药指令。"
ZERO, ONE = D("0"), D("1")


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,59})(?:\.0{1,60})?", token):
        raise ValueError("数量须为普通十进制整数，整数部分和小数部分各最多 60 位")
    return D(token)


def count(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 数量类型无效")
    n = parse_number(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or n < ZERO or n.adjusted() >= 60 or n != n.to_integral_value():
        raise ValueError(f"{key} 须为非负整数且最多 60 位")
    return n.copy_abs().quantize(ONE, rounding=ROUND_HALF_UP)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象必须且只能包含 {names}")


def quantities(**values):
    return {k: format(v.quantize(ONE, rounding=ROUND_HALF_UP), "f")
            for k, v in values.items()}


def calculate(data):
    with localcontext() as ctx:
        # Two 60-digit factors plus a possible carry in the inventory total.
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return reconcile(data)


def reconcile(data):
    fields(data, "sealed_packs units_per_pack open_balance orders")
    sealed = count(data["sealed_packs"], "sealed_packs")
    size = count(data["units_per_pack"], "units_per_pack")
    loose = count(data["open_balance"], "open_balance")
    if not size:
        raise ValueError("units_per_pack 必须大于零")
    if not isinstance(data["orders"], list) or not data["orders"]:
        raise ValueError("orders 须为非空数组")

    initial = sealed * size + loose
    dispensed = ZERO
    alerts, rows = [], []
    seen = set()
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                  opening=quantities(sealed_packs=sealed, units_per_pack=size,
                                     open_balance=loose, total_units=initial),
                  orders=rows, alerts=alerts)
    if loose >= size:
        alerts.append(dict(level="CRITICAL", code="LOOSE_GE_PACK", order_id=None,
                           message="期初散量达到或超过整包规格，请核对原始库存。"))

    for order in data["orders"]:
        fields(order, "id quantity")
        key = order["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\-一-鿿]{1,64}", key):
            raise ValueError("订单标识须为 1 至 64 位中英文、数字、下划线或短横线")
        if key in seen:
            raise ValueError("订单标识重复")
        seen.add(key)
        demand = count(order["quantity"], "quantity")
        if not demand:
            raise ValueError("quantity 必须大于零")
        used = min(loose, demand)
        remaining = demand - used
        needed, remainder = divmod(remaining, size)
        if remainder:
            needed += ONE
        if needed > sealed:
            shortage = remaining - sealed * size
            alerts.append(dict(level="CRITICAL", code="INSUFFICIENT_PACKS",
                               order_id=key, message=f"缺 {shortage} 单位，整单未扣减。"))
            used = opened = issued = ZERO
        else:
            shortage = ZERO
            opened, issued = needed, demand
            sealed -= opened
            loose = loose - used + opened * size - remaining
            dispensed += issued
        total = sealed * size + loose
        if initial != dispensed + total:
            raise ValueError("库存守恒校验失败")
        rows.append(dict(id=key, **quantities(
            quantity=demand, used_open=used, required_packs=needed, opened_packs=opened,
            dispensed=issued, shortage_units=shortage, sealed_packs=sealed,
            open_balance=loose, total_units=total)))

    report["closing"] = quantities(sealed_packs=sealed, open_balance=loose,
                                   total_units=total, dispensed=dispensed)
    return report


def build_demo_data():
    return dict(sealed_packs=2, units_per_pack=12, open_balance=3,
                orders=[dict(id="A", quantity=8), dict(id="B", quantity=20),
                        dict(id="C", quantity=7)])


def render_markdown(report):
    start, end = report["opening"], report["closing"]
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"复核规则为{report['policy']}。缺货时整单跳过，后续订单继续试算。",
             "", "## 风险提示", ""]
    for alert in report["alerts"]:
        label = alert["order_id"] or "期初"
        lines.append(f"- **{alert['level']}** {alert['code']} `{label}` {alert['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 逐单复核", "",
              f"期初 {start['sealed_packs']} 包，每包 {start['units_per_pack']} 单位，"
              f"另有散量 {start['open_balance']} 单位。", "",
              "|订单|需求|用散量|需开包|实开包|试发量|缺口|余包|余散量|总余量|",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in report["orders"]:
        values = [f"`{row['id']}`"] + [v for k, v in row.items() if k != "id"]
        lines.append("|" + "|".join(values) + "|")
    lines += ["", "## 库存核对", "",
              f"期初 {start['total_units']} − 累计试发 {end['dispensed']} = "
              f"结余 {end['total_units']} 单位（{end['sealed_packs']} 包及散量 {end['open_balance']}）。"]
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
        data = build_demo_data() if args.demo else loads(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
