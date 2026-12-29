#!/usr/bin/env python3
"""工程量变更、独立签证与结算复核。"""
import argparse
from collections import Counter
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys

TITLE = "工程量清单变更签证复算、±15% 综合单价调价红线与竣工结算超概算审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助复核，不构成最终审计结论。存在严重告警时结算仅为暂估。"
ZERO, HUNDRED = D("0"), D("100")
DEFAULTS = {"variance_pct": "15", "change_limit_pct": "10", "retention_pct": "3"}
ROLES = ("contractor", "supervisor", "owner")


def money(n):
    result = n.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return result if result else D("0.00")


def fixed(n):
    return format(n, "f")


def percent(delta, base):
    result = (delta * HUNDRED / base).quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    return result if result else ZERO


def number(value, key, places=2, *, signed=False, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 格式无效")
    n = D(value)
    if (not n.is_finite() or n.copy_abs() > D("1000000000000000")
            or n.as_tuple().exponent < -places or (not signed and n < ZERO)
            or (positive and n <= ZERO)):
        raise ValueError(f"{key} 数值越界或精度无效")
    return n if n else ZERO


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段错误，必填 {required or '无'}，可选 {optional or '无'}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,39}", value):
        raise ValueError("编号须为字母开头的短代码")
    return value.upper()


def price_item(row, threshold, alerts):
    fields(row, "item_id contract_qty actual_qty unit_price", "adjusted_price")
    key = identifier(row["item_id"])
    base = number(row["contract_qty"], "contract_qty", 6, positive=True)
    actual = number(row["actual_qty"], "actual_qty", 6)
    price = number(row["unit_price"], "unit_price", positive=True)
    adjusted = (number(row["adjusted_price"], "adjusted_price", positive=True)
                if "adjusted_price" in row else None)
    delta = actual - base
    band = base * threshold / HUNDRED
    mode, special = "NORMAL", ZERO
    if delta > band:
        mode, special = "EXCESS", delta - band
    elif delta < -band:
        mode, special = "REDUCED", actual

    rate = price
    if special:
        if adjusted is None or (mode == "EXCESS" and adjusted >= price):
            alerts.append(dict(level="CRITICAL", code="PRICE_CONFLICT", ref=key,
                               message="缺少有效调价单价，增量超限须低于原价。暂按原价估算。"))
        else:
            rate = adjusted
            alerts.append(dict(level="WARNING", code="REPRICED", ref=key,
                               message="工程量越界，已按拟议调价单价复算。"))
    elif mode == "REDUCED":
        alerts.append(dict(level="WARNING", code="ZERO_QUANTITY", ref=key,
                           message="实际量为零，无剩余量计价。"))
    normal = actual - special
    original = money(base * price)
    amount = money(normal * price + special * rate)
    return dict(item_id=key, contract_qty=base, actual_qty=actual, variance_pct=percent(delta, base),
                mode=mode, regular_qty=normal, unit_price=money(price), adjusted_qty=special,
                adjusted_price=money(adjusted) if adjusted is not None else None,
                applied_price=money(rate) if special else None, contract_amount=original,
                amount=amount, difference=amount - original)


def check_order(row):
    fields(row, "change_id amount approvals", "submitted_on approved_on")
    key = identifier(row["change_id"])
    amount = number(row["amount"], "amount", signed=True)
    approvals = row["approvals"]
    fields(approvals, "", " ".join(ROLES))
    if any(type(v) is not bool for v in approvals.values()):
        raise ValueError("审批状态必须为布尔值")
    dates = []
    for name in ("submitted_on", "approved_on"):
        if name in row:
            value = row[name]
            if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
                raise ValueError("日期须为 YYYY-MM-DD")
            dates.append(date.fromisoformat(value))
    if "approved_on" in row and (len(dates) != 2 or dates[1] < dates[0]):
        raise ValueError("审批日期缺少提交日期或早于提交日期")
    return dict(change_id=key, amount=money(amount),
                missing_roles=[role for role in ROLES if not approvals.get(role)])


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "contract_price budget items changes", "policy")
    contract = money(number(data["contract_price"], "contract_price", positive=True))
    budget = money(number(data["budget"], "budget", positive=True))
    config = data.get("policy", {})
    fields(config, "", " ".join(DEFAULTS))
    policy = {k: number(config.get(k, v), k, 6) for k, v in DEFAULTS.items()}
    if max(policy.values()) > HUNDRED or not ZERO < policy["variance_pct"] < HUNDRED:
        raise ValueError("政策百分数越界")
    for key in ("items", "changes"):
        rows = data[key]
        if not isinstance(rows, list) or len(rows) > 10000 or (key == "items" and not rows):
            raise ValueError(f"{key} 数组长度无效")
    alerts = []
    items = [price_item(row, policy["variance_pct"], alerts) for row in data["items"]]
    if len({i["item_id"] for i in items}) != len(items):
        raise ValueError("清单编号重复")
    if sum((i["contract_amount"] for i in items), ZERO) > contract:
        raise ValueError("清单原合价之和超过合同价")
    difference = sum((i["difference"] for i in items), ZERO)
    changes = [check_order(row) for row in data["changes"]]
    counts = Counter(c["change_id"] for c in changes)
    gross = net = ZERO
    for order in changes:
        key = order["change_id"]
        duplicate = counts[key] > 1
        missing = order["missing_roles"]
        if duplicate:
            alerts.append(dict(level="CRITICAL", code="DUPLICATE_CHANGE", ref=key,
                               message="签证编号重复，整组暂不计入。"))
        else:
            gross += abs(order["amount"])
        if missing:
            alerts.append(dict(level="CRITICAL", code="MISSING_APPROVAL", ref=key,
                               message="缺少审批 " + "、".join(missing)))
        order.update(duplicate=duplicate, included=not duplicate and not missing)
        if order["included"]:
            net += order["amount"]
    if gross * HUNDRED > contract * policy["change_limit_pct"]:
        alerts.append(dict(level="CRITICAL", code="CHANGE_LIMIT", ref=None,
                           message="非重复签证绝对额累计比例超限。"))
    total = contract + difference + net
    if total < ZERO:
        raise ValueError("结算总额不能为负")
    if total > budget:
        alerts.append(dict(level="CRITICAL", code="OVER_BUDGET", ref=None,
                           message="扣质保金前结算超过批准概算。"))
    retention = money(total * policy["retention_pct"] / HUNDRED)
    return dict(policy_status=POLICY, disclaimer=NOTICE, policy=policy, contract_price=contract,
                budget=budget, items=items, changes=changes, alerts=alerts, boq_delta=difference,
                gross_changes=money(gross), change_ratio_pct=percent(gross, contract),
                included_changes=money(net), settlement=total, over_budget=money(max(ZERO, total - budget)),
                retention=retention, payable=total - retention)


def build_demo_data():
    return dict(contract_price=100000, budget=110000,
                items=[dict(item_id=key, contract_qty=100, actual_qty=qty, unit_price=price,
                            adjusted_price=adj) for key, qty, price, adj in
                       [("A", 130, 500, 450), ("B", 80, 300, 320), ("C", 115, 200, 180)]],
                changes=[dict(change_id="V-A", amount=5000, approvals=dict.fromkeys(ROLES, True)),
                         dict(change_id="V-B", amount=6000, approvals={"contractor": True})])


def render_markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"参数均为{POLICY}。偏差 ±{fixed(p['variance_pct'])}%，签证上限 {fixed(p['change_limit_pct'])}%，"
             f"质保金率 {fixed(p['retention_pct'])}%。金额单位为元。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['ref'] or '项目'}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 清单复算", "", "|编号|合同量|实际量|偏差%|原价量|原价|调价量|该段实用单价|原合价|复算额|差额|",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for item in r["items"]:
        keys = "contract_qty actual_qty variance_pct regular_qty unit_price adjusted_qty applied_price contract_amount amount difference"
        lines.append("|" + item["item_id"] + "|" + "|".join(
            fixed(item[k]) if item[k] is not None else "—" for k in keys.split()) + "|")
    lines += ["", "## 独立签证", ""]
    for c in r["changes"]:
        lines.append(f"- {c['change_id']}　{c['amount']} 元，{'计入' if c['included'] else '暂不计入'}。")
    lines += ["", f"非重复申报绝对额 {r['gross_changes']}，占合同价 {fixed(r['change_ratio_pct'])}%。",
              "", "## 竣工结算", "",
              f"合同价 {r['contract_price']} + 清单差额 {r['boq_delta']} + 计入签证净额 {r['included_changes']} "
              f"= 结算总额 **{r['settlement']}**。", "",
              f"批准概算 {r['budget']}，超概算 {r['over_budget']}，质保金 {r['retention']}，扣留后应付 {r['payable']}。"]
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_numeric(token):
    if len(token) > 24 or "e" in token.lower() or not token[-1].isdigit():
        raise ValueError("仅支持有限普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_numeric,
            parse_int=parse_numeric, parse_constant=parse_numeric, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=fixed, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
