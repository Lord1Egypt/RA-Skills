#!/usr/bin/env python3
"""替代采购损失抵减核算。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "替代采购损失抵减核算"
ZERO = D("0")
KINDS = {"incidentals": "附带费用", "savings": "节省", "recoveries": "已获补偿"}


def fields(row, required, optional=""):
    keys = set(required.split())
    if not isinstance(row, dict) or not keys <= row.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def label(s):
    if (not isinstance(s, str) or not s or s.strip() != s
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                   or 0xd800 <= ord(c) <= 0xdfff for c in s)):
        raise ValueError("文本须非空，无首尾空白、控制符、孤立代理码或换行")
    return s


def day(s):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", label(s)):
        raise ValueError("日期须为 YYYY-MM-DD")
    date.fromisoformat(s)
    return s


def number(v, key, places=6, signed=False):
    if isinstance(v, bool) or not isinstance(v, (int, str, D)):
        raise ValueError(f"{key} 须为十进制数")
    if not isinstance(v, D) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", str(v)):
        raise ValueError(f"{key} 格式错误")
    n = D(v)
    if (not n.is_finite() or n.as_tuple().exponent < -places or n.adjusted() >= 24
            or (not signed and n < ZERO) or (key == "quantity" and not n)):
        raise ValueError(f"{key} 超出范围或精度")
    return n if n else ZERO


def plain(n):
    s = format(n, "f") if n else "0"
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    rounded = n.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded or ZERO, ".2f")


def group_lots(data):
    groups = {}
    unit = None
    for row in data["shortfalls"]:
        fields(row, "shortfall_id date unit quantity unit_price")
        sid = label(row["shortfall_id"])
        if sid in groups:
            raise ValueError("缺口编号重复")
        current = label(row["unit"])
        unit = unit or current
        if current != unit:
            raise ValueError("缺口单位不一致")
        groups[sid] = dict(date=day(row["date"]), quantity=number(row["quantity"], "quantity"),
                           price=number(row["unit_price"], "unit_price"), lots=[])
    seen = set()
    for row in data["cover_lots"]:
        fields(row, "lot_id shortfall_id date unit quantity unit_price")
        lid = label(row["lot_id"])
        if lid in seen:
            raise ValueError("批次编号重复")
        seen.add(lid)
        group = groups.get(label(row["shortfall_id"]))
        if group is None or label(row["unit"]) != unit:
            raise ValueError("缺口不存在或批次单位不一致")
        when = day(row["date"])
        if when < group["date"]:
            raise ValueError("采购早于缺口")
        group["lots"].append((when, lid, number(row["quantity"], "quantity"),
                              number(row["unit_price"], "unit_price")))
    return unit, groups


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return reconcile(data)


def reconcile(data):
    fields(data, "shortfalls cover_lots incidentals savings recoveries", "declared_claim")
    if any(not isinstance(data[k], list) for k in ("shortfalls", "cover_lots", *KINDS)):
        raise ValueError("缺口、批次和费用须为数组")
    if not data["shortfalls"]:
        raise ValueError("至少需要一个缺口")
    unit, groups = group_lots(data)
    seen = set()
    totals = {}
    costs = []
    for kind in KINDS:
        total = ZERO
        for row in data[kind]:
            fields(row, "cost_id amount")
            cid = label(row["cost_id"])
            if cid in seen:
                raise ValueError("费用编号重复")
            seen.add(cid)
            amount = number(row["amount"], "amount", 2)
            total += amount
            costs.append(dict(kind=kind, cost_id=cid, amount=money(amount)))
        totals[kind] = total

    alerts = []
    details = []
    spread = ZERO
    for sid, group in sorted(groups.items()):
        left = group["quantity"]
        lots = []
        for when, lid, qty, price in sorted(group["lots"]):
            used = min(left, qty)
            left -= used
            delta = price - group["price"]
            contribution = used * delta
            spread += contribution
            lots.append(dict(lot_id=lid, date=when, quantity=plain(qty), unit_price=plain(price),
                             matched=plain(used), unused=plain(qty - used),
                             unit_spread=plain(delta), exact_spread=plain(contribution)))
        details.append(dict(shortfall_id=sid, date=group["date"], quantity=plain(group["quantity"]),
                            unit_price=plain(group["price"]), matched=plain(group["quantity"] - left),
                            uncovered=plain(left), lots=lots))
        if left:
            alerts.append(dict(level="WARNING", code="UNCOVERED",
                               message=f"缺口 {sid} 尚有 {plain(left)} {unit} 未覆盖，未计价。"))

    claim = money(spread + totals["incidentals"] - totals["savings"] - totals["recoveries"])
    declared = difference = None
    if "declared_claim" in data:
        declared = money(number(data["declared_claim"], "declared_claim", 2, signed=True))
        difference = money(D(declared) - D(claim))
        if D(difference):
            alerts.append(dict(level="CRITICAL", code="CLAIM_CONFLICT", message="申报额与估算额不一致。"))
    return dict(policy="拟议 / PENDING_POLICY_PARAM",
                disclaimer="仅供辅助核算，非最终审计结论或法律意见。未确认限额不参与计算。",
                unit=unit, shortfalls=details, costs=costs, exact_spread=plain(spread),
                **{k: money(v) for k, v in totals.items()}, claim_estimate=claim,
                declared_claim=declared, difference=difference, alerts=alerts)


def escape(text):
    return re.sub(r"([\\|\x60*_{}\[\]()<>!#&~$])", r"\\\1", text)


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"{r['policy']}。{r['disclaimer']}",
             "", f"数量单位为 {escape(r['unit'])}，金额单位为元。", "", "## 缺口与批次"]
    for item in r["shortfalls"]:
        lines += ["", f"### 缺口 {escape(item['shortfall_id'])}（{item['date']}）", "",
                  f"原单价 {item['unit_price']}，缺口 {item['quantity']}，"
                  f"已匹配 {item['matched']}，未覆盖 {item['uncovered']}。"]
        if item["lots"]:
            lines += ["", "|批次|日期|数量|替代单价|匹配|剩余|单价差|精确价差额|",
                      "|---|---|---:|---:|---:|---:|---:|---:|"]
            for lot in item["lots"]:
                lines.append("|" + "|".join(escape(v) for v in lot.values()) + "|")
    lines += ["", "## 费用与抵减", ""]
    for cost in r["costs"]:
        lines.append(f"- {KINDS[cost['kind']]} {escape(cost['cost_id'])}　{cost['amount']}")
    lines += ["", f"精确价差额 {r['exact_spread']}，加附带费用 {r['incidentals']}，"
              f"减节省 {r['savings']}，减已获补偿 {r['recoveries']}。", "",
              f"**索赔估算额 {r['claim_estimate']} 元**"]
    if r["declared_claim"] is not None:
        lines += ["", f"申报额 {r['declared_claim']}，申报减估算 {r['difference']}。"]
    lines += ["", "## 核对提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']}　{escape(a['message'])}")
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def build_demo_data():
    return dict(shortfalls=[
        dict(shortfall_id="A", date="2025-03-01", unit="箱", quantity=10, unit_price=50),
        dict(shortfall_id="B", date="2025-03-02", unit="箱", quantity=6, unit_price=48)],
        cover_lots=[
            dict(shortfall_id="A", lot_id="L2", date="2025-03-05", unit="箱", quantity=7, unit_price=49),
            dict(shortfall_id="A", lot_id="L1", date="2025-03-03", unit="箱", quantity=8, unit_price=55),
            dict(shortfall_id="B", lot_id="L3", date="2025-03-04", unit="箱", quantity=4, unit_price=51)],
        incidentals=[dict(cost_id="F", amount=15)], savings=[dict(cost_id="S", amount=5)],
        recoveries=[dict(cost_id="R", amount=10)], declared_claim=60)


def raw_number(token):
    if "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数或非有限数")
    return D(token)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def parse_json(text):
    return json.loads(text, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="申报冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
