#!/usr/bin/env python3
"""采购评审价格优惠逆转测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "采购评审价格优惠逆转测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，须人工复核资格、优惠规则及结果，不构成最终审计或定标意见。"
ZERO, ONE = D("0"), D("1")
DEMO = {"bids": [
    {"id": "A", "price": "96000", "eligible": False, "discount": "0"},
    {"id": "B", "price": "100000", "eligible": True, "discount": "0.04"},
    {"id": "C", "price": "102000", "eligible": False, "discount": "0.08"},
    {"id": "D", "price": "0", "eligible": False, "discount": "0"},
]}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复键")
    return obj


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", token):
        raise ValueError("仅支持普通十进制数，整数部分最多 30 位，小数部分最多 18 位")
    return D(token)


def load_input(text):
    return json.loads(text, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = decimal_token(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or n < ZERO or n.adjusted() >= 30:
        raise ValueError(f"{key} 超出范围")
    if key == "price" and n.as_tuple().exponent < -2:
        raise ValueError("price 最多两位小数")
    if key == "discount" and (n > ONE or n.as_tuple().exponent < -18):
        raise ValueError("discount 须在 0 至 1 之间，最多 18 位小数")
    return n if n else ZERO


def fixed(n, unit="0.01"):
    return format(n.quantize(D(unit), rounding=ROUND_HALF_UP), "f")


def plain(n):
    return format(n.normalize(), "f")


def ranks(prices):
    result = {}
    for pos, price in enumerate(sorted(prices), 1):
        result.setdefault(price, pos)
    return result


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"bids"}:
        raise ValueError("根对象仅需 bids 字段")
    bids = data["bids"]
    if not isinstance(bids, list) or not bids:
        raise ValueError("bids 必须为非空数组")
    with localcontext() as ctx:
        # 报价最多 32 位有效数字，折后乘积最多 50 位，平价比率留足保护位。
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return evaluate(bids)


def evaluate(bids):
    seen, rows, alerts = set(), [], []
    for i, bid in enumerate(bids, 1):
        if not isinstance(bid, dict) or set(bid) != {"id", "price", "eligible", "discount"}:
            raise ValueError(f"第 {i} 项需且仅需 id、price、eligible、discount")
        key = bid["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", key):
            raise ValueError(f"第 {i} 项 id 无效")
        if key in seen:
            raise ValueError("id 重复")
        seen.add(key)
        eligible = bid["eligible"]
        if not isinstance(eligible, bool):
            raise ValueError("eligible 必须为布尔值")
        price = number(bid["price"], "price")
        discount = number(bid["discount"], "discount")
        applied = discount if eligible else ZERO
        if not price:
            alerts.append(dict(level="CRITICAL", code="ZERO_BID", id=key,
                               message="零报价，保留参与模拟排名，请核实。"))
        if discount and not eligible:
            alerts.append(dict(level="WARN", code="IGNORED_DISCOUNT", id=key,
                               message="无优惠资格，已忽略所填优惠率。"))
        rows.append(dict(id=key, price=price, eligible=eligible, discount=plain(discount),
                         applied_discount=plain(applied), evaluation=price * (ONE - applied)))

    raw = ranks(r["price"] for r in rows)
    adjusted = ranks(r["evaluation"] for r in rows)
    leader = min(raw)
    total = sum((r["price"] for r in rows), ZERO)
    rows.sort(key=lambda r: r["evaluation"])
    for r in rows:
        price, value = r["price"], r["evaluation"]
        r.update(raw_rank=raw[price], rank=adjusted[value], payable=fixed(price),
                 price=fixed(price), evaluation=fixed(value), evaluation_exact=plain(value),
                 tie_discount=fixed((price - leader) / price, "0.000000000000000001")
                 if price else None)
    return dict(skill_id="413_bid_preference_reversal", policy=POLICY, disclaimer=NOTICE,
                raw_min=fixed(leader), payable_total=fixed(total),
                reversal=all(r["raw_rank"] != 1 for r in rows if r["rank"] == 1),
                ranking=rows, alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "", f"优惠参数为{report['policy']}。",
             "", f"原最低报价 {report['raw_min']} 元，应付金额合计 {report['payable_total']} 元。"
             f"首位逆转：{'是' if report['reversal'] else '否'}。", "",
             "## 评审排名", "", "按未舍入评审价排名，金额单位为元，优惠率均为小数。平价以原最低报价为准。",
             "", "|代号|原名次|原报价|资格|填报率|生效率|评审价|未舍入评审价|名次|应付|平价优惠率|",
             "|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in report["ranking"]:
        lines.append(f"|{r['id']}|{r['raw_rank']}|{r['price']}|{'有' if r['eligible'] else '无'}|"
                     f"{r['discount']}|{r['applied_discount']}|{r['evaluation']}|"
                     f"{r['evaluation_exact']}|{r['rank']}|{r['payable']}|{r['tie_discount'] or '无定义'}|")
    lines += ["", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} · {a['id']}　{a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = DEMO if args.demo else load_input(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
