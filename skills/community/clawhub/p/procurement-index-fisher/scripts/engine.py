#!/usr/bin/env python3
"""采购价量几何指数分解。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "采购价量几何指数分解"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供采购分析辅助使用，不构成最终审计结论。"
ZERO = D("0")
ONE = D("1")
HUNDRED = D("100")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值类型错误")
    if isinstance(value, D):
        if not value.is_finite() or not -8 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 20:
            raise ValueError("十进制数超出范围")
    elif not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,19})(?:\.[0-9]{1,8})?", str(value)):
        raise ValueError("须为普通十进制数，整数最多20位，小数最多8位")
    n = D(value)
    if n < ZERO:
        raise ValueError("数值不能为负")
    return n if n else ZERO


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("禁止科学计数法")
    return number(raw)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=token,
                      parse_int=token, parse_constant=token, object_pairs_hook=unique_object)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("字段缺失或多余")


def basket(obj):
    fields(obj, {"date", "items"})
    day = obj["date"]
    if not isinstance(day, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
        raise ValueError("日期须为 YYYY-MM-DD")
    when = date.fromisoformat(day)
    rows = obj["items"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("每期需要 1 至 10000 项")
    items = {}
    for row in rows:
        fields(row, {"id", "price", "quantity"})
        key = row["id"]
        if (not isinstance(key, str) or not 1 <= len(key) <= 128
                or not key.isprintable() or key.strip() != key or key in items):
            raise ValueError("物料 ID 无效或重复")
        items[key] = number(row["price"]), number(row["quantity"])
    return when, items


def display(value, unit="0.00000001"):
    rounded = value.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(rounded.normalize(), "f") if rounded else "0"


def calculate(data):
    with localcontext() as ctx:
        # 每个合计至多 60 位有效数字，预留交叉乘积及开方的保护位。
        ctx.prec = 320
        ctx.rounding = ROUND_HALF_UP
        fields(data, {"base", "current"}, {"warn_pct", "critical_pct"})
        warn = number(data.get("warn_pct", "5"))
        critical = number(data.get("critical_pct", "10"))
        if not ZERO < warn < critical:
            raise ValueError("须满足 0 < warn_pct < critical_pct")
        start, base = basket(data["base"])
        end, current = basket(data["current"])
        if start >= end:
            raise ValueError("基期日期须早于现期")
        if base.keys() != current.keys():
            raise ValueError("两期物料 ID 集合不一致")

        def total(prices, quantities):
            return sum((prices[k][0] * quantities[k][1] for k in base), ZERO)

        a, b = total(base, base), total(current, base)
        c, d = total(base, current), total(current, current)
        if min(a, b, c, d) <= ZERO:
            raise ValueError("四个交叉总额均须为正")
        numerator, denominator = b * d, a * c
        price = (numerator / denominator).sqrt()
        spend = d / a
        # 直接计算 Q² = CD/AB，避免 S/P 的两次近似把精确中点推向下方。
        volume = ((c * d) / (a * b)).sqrt()
        product = price * volume
        closed = abs(product / spend - ONE) <= D("1e-300")

        # 正数平方后交叉相乘，避免恰好达线时的开方舍入误判。
        def reached(pct):
            return numerator * HUNDRED ** 2 >= denominator * (HUNDRED + pct) ** 2

        if not closed:
            level, reason = "CRITICAL", "价量乘积未闭合"
        elif reached(critical):
            level, reason = "CRITICAL", "价格涨幅达到严重阈值"
        elif reached(warn):
            level, reason = "WARN", "价格涨幅达到预警阈值"
        else:
            level, reason = "OK", "价格涨幅低于预警阈值"
        return dict(
            title=TITLE, policy=POLICY, disclaimer=NOTICE,
            base_date=str(start), current_date=str(end), item_count=len(base),
            warn_pct=display(warn), critical_pct=display(critical),
            totals={k: display(v, "0.0000000000000001") for k, v in
                    zip(("p0q0", "p1q0", "p0q1", "p1q1"), (a, b, c, d))},
            base_price_relative=display(b / a), current_price_relative=display(d / c),
            price_relative=display(price), volume_relative=display(volume),
            spend_relative=display(spend), price_change_pct=display((price - ONE) * HUNDRED),
            # 闭合后用 PQ = D/A 展示，避免两个近似平方根相乘影响中点舍入。
            product=display(spend if closed else product), closed=closed, level=level, reason=reason)


def build_demo_data():
    return {
        "base": {"date": "2025-01-01", "items": [
            {"id": "材料甲", "price": "10", "quantity": "100"},
            {"id": "材料乙", "price": "20", "quantity": "20"}]},
        "current": {"date": "2026-01-01", "items": [
            {"id": "材料乙", "price": "20", "quantity": "25"},
            {"id": "材料甲", "price": "12", "quantity": "80"}]}}


def render_markdown(r):
    t = r["totals"]
    return "\n".join([
        f"# {r['title']}", "", r["disclaimer"], "",
        f"{r['base_date']} 至 {r['current_date']}，匹配 {r['item_count']} 项。", "",
        "## 交叉总额", "", "|价格口径|基期数量|现期数量|", "|---|---:|---:|",
        f"|基期价格|{t['p0q0']}|{t['p0q1']}|", f"|现期价格|{t['p1q0']}|{t['p1q1']}|",
        "", "## 价量分解（基期为 1）", "",
        f"- 基期篮子价格比 {r['base_price_relative']}，现期篮子价格比 {r['current_price_relative']}",
        f"- 价格指数 {r['price_relative']}，数量指数 {r['volume_relative']}，支出比 {r['spend_relative']}",
        f"- 舍入前验算的价量乘积 {r['product']}，闭合校验{'通过' if r['closed'] else '失败'}",
        "", "## 涨幅提示", "",
        f"阈值（{r['policy']}）预警 {r['warn_pct']}%，严重 {r['critical_pct']}%。", "",
        f"**{r['level']}** 价格变动 {r['price_change_pct']}%，{r['reason']}。"])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_json(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
