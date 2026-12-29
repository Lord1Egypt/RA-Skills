#!/usr/bin/env python3
"""资产组减值分摊与单项下限。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "资产组减值分摊与单项下限"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或入账依据。"
ZERO = D("0.00")
CENT = D("0.01")


def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def amount(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制金额")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,2})?", token):
        raise ValueError(f"{key} 限整数部分最多24位、小数最多2位的普通十进制数")
    number = D(token)
    if number < ZERO:
        raise ValueError(f"{key} 不得为负")
    return money(abs(number))


def decimal_token(token):
    if "e" in token or "E" in token or token in ("Infinity", "-Infinity", "NaN"):
        raise ValueError("禁止科学计数法或非有限数")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象必须且只能包含 {keys}")


def read_assets(items):
    if not isinstance(items, list) or not 1 <= len(items) <= 1000:
        raise ValueError("assets 需要 1 至 1000 项")
    rows = []
    seen = set()
    for index, item in enumerate(items):
        fields(item, "id book floor")
        key = item["id"]
        if (not isinstance(key, str) or not 1 <= len(key) <= 64
                or not key.isprintable() or key != key.strip() or key in seen):
            raise ValueError(f"assets[{index}] 的 id 无效或重复")
        seen.add(key)
        book = amount(item["book"], f"assets[{index}].book")
        floor = amount(item["floor"], f"assets[{index}].floor")
        if floor > book:
            raise ValueError(f"assets[{index}] 下限超过账面价值")
        rows.append(dict(id=key, book=book, floor=floor, loss=ZERO))
    return rows


def allocate(rows, remaining):
    active = [row for row in rows if row["book"] > row["floor"]]
    while remaining and active:
        weight = sum((row["book"] for row in active), ZERO)
        # 同轮按原账面权重交叉相乘，避免舍入改变触底判断。
        frozen = []
        free = []
        for row in active:
            capacity = row["book"] - row["floor"]
            if remaining * row["book"] >= capacity * weight:
                row["loss"] = capacity
                frozen.append(row)
            else:
                free.append(row)
        if frozen:
            remaining -= sum((row["loss"] for row in frozen), ZERO)
            active = free
            continue

        # 本轮均未触底。按精确误差排序调分，误差同值时先保留靠前项的进位。
        errors = {}
        for row in active:
            numerator = remaining * row["book"]
            row["loss"] = money(numerator / weight)
            errors[row["id"]] = numerator - row["loss"] * weight
        delta = remaining - sum((row["loss"] for row in active), ZERO)
        if delta:
            order = sorted(active, key=lambda r: errors[r["id"]], reverse=True)
            if delta < ZERO:
                order.reverse()
            step = CENT if delta > ZERO else -CENT
            for row in order:
                row["loss"] += step
                delta -= step
                if not delta:
                    break
        return ZERO
    return remaining


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        fields(data, "assets goodwill value_in_use fair_value_less_disposal_costs")
        rows = read_assets(data["assets"])
        goodwill = amount(data["goodwill"], "goodwill")
        use = amount(data["value_in_use"], "value_in_use")
        fair = amount(data["fair_value_less_disposal_costs"], "fair_value_less_disposal_costs")
        book = sum((row["book"] for row in rows), goodwill)
        recovery = max(use, fair)
        loss = max(ZERO, book - recovery)
        first = min(goodwill, loss)
        gap = allocate(rows, loss - first)
        alerts = []
        for row in rows:
            row["closing"] = row["book"] - row["loss"]
            row["at_floor"] = row["closing"] == row["floor"]
            if row["at_floor"] and row["loss"]:
                alerts.append(dict(level="WARNING", code="AT_FLOOR", asset_id=row["id"],
                                   message="分摊后达到单项下限"))
        if gap:
            alerts.append(dict(level="CRITICAL", code="SHORTFALL", asset_id=None,
                               message="单项下限阻止继续分摊，请复核未分摊金额"))
        return dict(policy=POLICY, disclaimer=NOTICE, book_total=book, goodwill=goodwill,
                    value_in_use=use, fair_value_less_disposal_costs=fair, recoverable=recovery,
                    impairment=loss, goodwill_loss=first, goodwill_closing=goodwill-first,
                    asset_loss=loss-first-gap, allocated=loss-gap, shortfall=gap,
                    closing_total=book-loss+gap, assets=rows, alerts=alerts)


def demo():
    return dict(goodwill=20000, value_in_use=45000, fair_value_less_disposal_costs=50000,
                assets=[dict(id="设备-A", book=80000, floor=46000),
                        dict(id="设备-B", book=40000, floor=12000)])


def escape_id(key):
    # 同时转义百分号，确保原始 ID 中的 %20 与空格可区分。
    label = "".join(
        char if char.isalnum() or char == "-" else
        "".join(f"%{byte:02X}" for byte in char.encode("utf-8"))
        for char in key
    )
    return f"`{label}`"


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"单项下限为{r['policy']}。金额单位为元。{r['disclaimer']}",
             "", "## 测算结果", "",
             f"- 含商誉账面价值 {r['book_total']}，其中商誉 {r['goodwill']}。",
             f"- 使用价值 {r['value_in_use']}，公允价值减处置费用 {r['fair_value_less_disposal_costs']}，"
             f"可收回金额 {r['recoverable']}。",
             f"- 应减值 {r['impairment']}，商誉抵减 {r['goodwill_loss']}，商誉余额 {r['goodwill_closing']}。",
             f"- 单项合计抵减 {r['asset_loss']}，含商誉已分摊 {r['allocated']}，"
             f"未分摊缺口 **{r['shortfall']}**，期末合计 {r['closing_total']}。",
             "", "## 单项明细", "", "|资产|账面|下限|分摊|期末|触底|", "|---|---:|---:|---:|---:|---|"]
    for row in r["assets"]:
        lines.append(f"|{escape_id(row['id'])}|{row['book']}|{row['floor']}|{row['loss']}|"
                     f"{row['closing']}|{'是' if row['at_floor'] else '否'}|")
    lines += ["", "## 风险提示", ""]
    for alert in r["alerts"]:
        key = escape_id(alert["asset_id"]) + " " if alert["asset_id"] is not None else ""
        lines.append(f"- **{alert['level']}** {alert['code']} {key}{alert['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="存在未分摊缺口时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_token,
            parse_int=decimal_token, parse_constant=decimal_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["shortfall"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
