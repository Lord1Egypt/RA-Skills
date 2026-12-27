#!/usr/bin/env python3
"""采购三单匹配与发票风险核验。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "采购发票-合同-验收单三单匹配核验、增值税价税分离复算与重复报销风控器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核验，不构成最终审计结论或付款授权。"
CENT = D("0.01")
ZERO = D("0")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"对象字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def records(value, name, minimum=0):
    if not isinstance(value, list) or not minimum <= len(value) <= 10000:
        raise ValueError(f"{name} 须为含 {minimum} 至 10000 项的数组")
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value):
        raise ValueError("标识须为 1 至 64 位字母、数字、下划线或短横线，首位为字母或数字")
    return value.upper()


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ValueError("日期不存在") from None
    return value


def number(value, key, places=2, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 数值格式无效")
    n = D(value)
    if (not n.is_finite() or n < ZERO or n.adjusted() >= 16 or
            (positive and not n) or not -places <= n.as_tuple().exponent <= 0):
        raise ValueError(f"{key} 范围或精度无效")
    return n or ZERO


def fixed(n):
    return format(n or ZERO, "f")


def money(n):
    return format((n or ZERO).quantize(CENT, rounding=ROUND_HALF_UP), "f")


def ticket(row):
    return identifier(row["invoice_code"]), identifier(row["invoice_no"])


def unique_add(seen, key, label):
    if key in seen:
        raise ValueError(f"{label} 重复")
    seen.add(key)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "contract acceptance invoices",
           "blacklist history tolerance approval_threshold near_ratio")
    c = data["contract"]
    fields(c, "contract_id contract_date vendor_tax_id qty unit_price ceiling",
           "prior_amount prior_qty")
    contract_id = identifier(c["contract_id"])
    start = day(c["contract_date"])
    vendor = identifier(c["vendor_tax_id"])
    ordered = number(c["qty"], "contract.qty", 6, True)
    price = number(c["unit_price"], "contract.unit_price", 6, True)
    ceiling = number(c["ceiling"], "ceiling", positive=True)
    amount = number(c.get("prior_amount", 0), "prior_amount")
    quantity = number(c.get("prior_qty", 0), "prior_qty", 6)
    receipt = data["acceptance"]
    fields(receipt, "acceptance_id accepted_qty")
    accepted = number(receipt["accepted_qty"], "accepted_qty", 6)
    tolerance = number(data.get("tolerance", "0.01"), "tolerance")
    threshold = number(data.get("approval_threshold", 10000), "approval_threshold", positive=True)
    ratio = number(data.get("near_ratio", "0.95"), "near_ratio", 6, True)
    if ratio >= 1:
        raise ValueError("near_ratio 必须小于 1")

    blacklist = set()
    for item in records(data.get("blacklist", []), "blacklist"):
        unique_add(blacklist, identifier(item), "黑名单税号")
    seen = set()
    for item in records(data.get("history", []), "history"):
        fields(item, "invoice_code invoice_no")
        unique_add(seen, ticket(item), "历史票据")

    alerts, rows = [], []
    report = dict(title=TITLE, disclaimer=NOTICE, policy=POLICY,
                  tolerance=money(tolerance), approval_threshold=money(threshold),
                  near_ratio=fixed(ratio), contract_id=contract_id,
                  acceptance_id=identifier(receipt["acceptance_id"]),
                  contracted_qty=fixed(ordered), accepted_qty=fixed(accepted),
                  ceiling=money(ceiling), rows=rows, alerts=alerts)

    def flag(code, message, ids, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message, ids=ids))

    if accepted > ordered:
        flag("OVER_CONTRACT_QTY", "验收量超过合同量", [])
    if vendor in blacklist:
        flag("BLOCKED_CONTRACT_VENDOR", "合同税号命中黑名单", [])

    groups = {}
    ids = set()
    for row in records(data["invoices"], "invoices", 1):
        fields(row, "id invoice_code invoice_no invoice_date vendor_tax_id qty unit_price "
                    "pre_tax tax_rate tax_amount total_amount")
        rid = identifier(row["id"])
        unique_add(ids, rid, "发票记录 ID")
        key = ticket(row)
        issued = day(row["invoice_date"])
        seller = identifier(row["vendor_tax_id"])
        qty = number(row["qty"], "qty", 6, True)
        unit = number(row["unit_price"], "unit_price", 6, True)
        base = number(row["pre_tax"], "pre_tax", positive=True)
        rate = number(row["tax_rate"], "tax_rate", 6)
        if rate > 1:
            raise ValueError("tax_rate 不得超过 1")
        tax = number(row["tax_amount"], "tax_amount")
        total = number(row["total_amount"], "total_amount", positive=True)
        exact = base * rate
        gap = abs(exact - tax)
        amount += total
        quantity += qty
        rows.append(dict(id=rid, invoice_code=key[0], invoice_no=key[1], invoice_date=issued,
                         qty=fixed(qty), unit_price=fixed(unit), pre_tax=money(base),
                         tax_rate=fixed(rate), tax_amount=money(tax), total_amount=money(total),
                         expected_tax=money(exact), tax_gap=fixed(gap),
                         cumulative_qty=fixed(quantity), cumulative_amount=money(amount)))
        if base + tax != total:
            flag("TOTAL_MISMATCH", f"价税合计应为 {money(base + tax)} 元", [rid])
        if gap > tolerance:
            flag("VAT_MISMATCH", f"未舍入税差 {fixed(gap)} 元超过容差", [rid])
        if issued < start:
            flag("EARLY_INVOICE", f"早于合同日期 {start}", [rid])
        if qty > accepted:
            flag("OVER_ACCEPTED_QTY", "单票数量超过验收量", [rid])
        if quantity > accepted:
            flag("CUMULATIVE_QTY", "累计开票量超过验收量", [rid])
        if unit != price:
            flag("PRICE_MISMATCH", f"单价与合同单价 {fixed(price)} 不符", [rid])
        if amount > ceiling:
            flag("OVER_CEILING", "累计含税金额超过合同上限", [rid])
        if seller != vendor:
            flag("VENDOR_MISMATCH", "发票与合同税号不符", [rid])
        if seller in blacklist:
            flag("BLOCKED_VENDOR", "发票税号命中黑名单", [rid])
        if key in seen:
            flag("DUPLICATE_INVOICE", "票据代码和号码组合已出现", [rid])
        elif threshold * ratio <= total < threshold:
            groups.setdefault((seller, issued), []).append((rid, total))
        seen.add(key)

    for (_, issued), items in groups.items():
        subtotal = sum((value for _, value in items), ZERO)
        if len(items) >= 2 and subtotal >= threshold:
            flag("POSSIBLE_SPLIT", f"{issued} 同税号临界票合计 {money(subtotal)} 元，疑似拆票",
                 [rid for rid, _ in items], "WARNING")
    return report


def demo():
    def invoice(i, qty):
        return dict(id=f"R{i}", invoice_code="DEMO", invoice_no=f"N{i}",
                    invoice_date="2026-02-02", vendor_tax_id="V-A", qty=qty,
                    unit_price=100, pre_tax=100 * qty, tax_rate="0.10",
                    tax_amount=10 * qty, total_amount=110 * qty)

    return dict(contract=dict(contract_id="C-A", contract_date="2026-02-01",
                              vendor_tax_id="V-A", qty=400, unit_price=100, ceiling=44000),
                acceptance=dict(acceptance_id="A-A", accepted_qty=400),
                invoices=[invoice("A", D(1)), invoice("B", D(90)), invoice("C", D(90)),
                          dict(invoice("D", D(1)), invoice_no="NA", tax_amount=12)])


def markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"参数均为{POLICY}。税差容差 {r['tolerance']} 元，审批线 {r['approval_threshold']} 元，"
             f"临界下限比例 {r['near_ratio']}。", "",
             f"合同 {r['contract_id']} 数量 {r['contracted_qty']}，含税上限 {r['ceiling']} 元。"
             f"验收单 {r['acceptance_id']} 累计验收 {r['accepted_qty']}。", "",
             "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']}（{', '.join(a['ids']) or '合同范围'}）{a['message']}")
    if not r["alerts"]:
        lines.append("未触发核验规则。")
    lines += ["", "## 逐票复算（元，按输入顺序累计）", "",
              "|记录|代码|号码|日期|数量|单价|未税额|税率|税额|含税额|复算税额|绝对税差|累计量|累计额|",
              "|" + "---|" * 14]
    lines.extend("|" + "|".join(row.values()) + "|" for row in r["rows"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(_):
    raise ValueError("不允许非有限数值")


def decimal_token(token):
    if "e" in token.lower():
        raise ValueError("请使用普通十进制表示")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main():
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args()
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=D, parse_float=decimal_token,
            parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
