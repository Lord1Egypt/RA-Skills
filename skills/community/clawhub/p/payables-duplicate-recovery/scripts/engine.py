#!/usr/bin/env python3
"""应付账款重复付款追偿，离线核对审批与流水。"""

import argparse
import json
import re
import sys
import unicodedata
from collections import defaultdict
from datetime import date
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "应付账款重复付款追偿"
POLICY = "拟议 / PENDING_POLICY_PARAM（参考号归一、匹配、逐笔两位舍入及超付阈值 0.00）"
NOTICE = "仅为辅助工具，不构成最终审计结论。追偿前须由专业人员复核审批、付款及冲销凭证。"
ZERO = D("0.00")
CENT = D("0.01")
MONEY_CONTEXT = Context(prec=64, rounding=ROUND_HALF_UP)
KEYS = "supplier_ref currency obligation_id"
# Unicode classifies these invisible fillers as letters, so \w accepts them.
HANGUL_FILLERS = "\u115f\u1160\u3164\uffa0"


def fields(row, names):
    if not isinstance(row, dict) or row.keys() != set(names.split()):
        raise ValueError(f"字段必须恰为 {names}")


def supplier_letter(match):
    """Validate an uppercase expansion only if one letter produces it exactly."""
    sequence = match.group()
    letter = unicodedata.normalize("NFC", sequence.lower())
    if len(letter) == 1 and letter.isalpha() and letter.upper() == sequence:
        return letter
    return sequence


def identifier(value, *, supplier=False):
    if not isinstance(value, str) or not value:
        raise ValueError("标识须为非空字符串")
    # Reject before folding spaces or comparing IDs. Never echo the identifier.
    for c in value:
        if c in HANGUL_FILLERS or unicodedata.category(c) in {"Cc", "Zl", "Zp", "Cf", "Cs"}:
            raise ValueError(f"标识含禁止字符 U+{ord(c):04X}")
    # Check the single-letter form only for validation. Keep the original key.
    checked = re.sub(r"\w[\u0300-\u036f]{1,2}", supplier_letter, value) if supplier else value
    if not re.fullmatch(r"[\w./ -]+", checked) or not any(c.isalnum() for c in checked):
        raise ValueError("标识需含字母或数字，仅允许附加空格和 _./-")
    return value


def exact_id(value):
    value = identifier(value)
    if value != value.strip():
        raise ValueError("流水或义务 ID 两端不得有空格")
    return value


def group_key(row):
    ref = " ".join(identifier(row["supplier_ref"], supplier=True).split()).upper()
    currency = row["currency"]
    if not isinstance(currency, str) or not re.fullmatch("[A-Z]{3}", currency):
        raise ValueError("currency 需为三个大写英文字母")
    return ref, currency, exact_id(row["obligation_id"])


def token(raw):
    if "e" in raw.lower() or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("金额须为普通十进制，整数最多 30 位，小数最多 12 位")
    return D(raw)


def amount(value, *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("金额类型无效")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 30 or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError("金额超出范围")
        n = value
    else:
        n = token(str(value))
    if n < ZERO:
        raise ValueError("金额不能为负")
    with localcontext(MONEY_CONTEXT):
        rounded = n.copy_abs().quantize(CENT, rounding=ROUND_HALF_UP)
    if positive and not rounded:
        raise ValueError("流水舍入后必须大于零")
    return rounded


def ledger(rows):
    seen, payments = set(), {}
    previous = date.min
    for index, row in enumerate(rows, 1):
        reversal = isinstance(row, dict) and row.get("kind") == "reversal"
        fields(row, "id kind date amount " + ("payment_id" if reversal else KEYS + " confirmed"))
        tid = exact_id(row["id"])
        if tid in seen:
            raise ValueError(f"第 {index} 笔流水 ID 重复")
        seen.add(tid)
        day = row["date"]
        if not isinstance(day, str) or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
            raise ValueError("日期须为 YYYY-MM-DD")
        current = date.fromisoformat(day)
        if current < previous:
            raise ValueError(f"第 {index} 笔流水日期倒序")
        previous = current
        value = amount(row["amount"], positive=True)
        if reversal:
            original = payments.get(exact_id(row["payment_id"]))
            if original is None or original["reversed"] + value > original["paid"]:
                raise ValueError(f"第 {index} 笔冲销无对应在先付款或超过原付款")
            original["reversed"] += value
            original["reversal_ids"].append(tid)
        else:
            if row["kind"] != "payment" or type(row["confirmed"]) is not bool:
                raise ValueError("付款须为 payment 且 confirmed 为布尔值")
            payments[tid] = dict(key=group_key(row), confirmed=row["confirmed"],
                                 paid=value, reversed=ZERO, reversal_ids=[])
    return payments


def calculate(data):
    with localcontext(MONEY_CONTEXT):
        return reconcile(data)


def reconcile(data):
    fields(data, "obligations transactions")
    if any(not isinstance(rows, list) or not rows for rows in data.values()):
        raise ValueError("审批与流水均须为非空数组")
    approvals = defaultdict(list)
    for row in data["obligations"]:
        fields(row, KEYS + " approved")
        approvals[group_key(row)].append(amount(row["approved"]))

    groups = {}
    for key, values in approvals.items():
        # Classify the entire key so an early repeat cannot hide a later conflict.
        distinct = sorted(set(values))
        if len(values) > 1 and len(distinct) == 1:
            raise ValueError("同一归一化审批键重复且批准额相同")
        group = dict(paid=ZERO, reversed=ZERO, payment_ids=[], reversal_ids=[])
        if len(distinct) > 1:
            group.update(approved=None, reason="APPROVAL_CONFLICT", approved_values=distinct)
        else:
            group["approved"] = distinct[0]
        groups[key] = group

    uncertain = []
    for tid, payment in ledger(data["transactions"]).items():
        key = payment["key"]
        if key not in groups or not payment["confirmed"]:
            uncertain.append(dict(zip(KEYS.split(), key), payment_id=tid,
                                  reason="NO_APPROVAL_MATCH" if key not in groups else "UNCONFIRMED",
                                  paid=payment["paid"], reversed=payment["reversed"],
                                  net=payment["paid"] - payment["reversed"],
                                  reversal_ids=payment["reversal_ids"]))
            continue
        group = groups[key]
        group["payment_ids"].append(tid)
        group["reversal_ids"].extend(payment["reversal_ids"])
        group["paid"] += payment["paid"]
        group["reversed"] += payment["reversed"]

    totals = defaultdict(lambda: ZERO)
    details = []
    for key, group in sorted(groups.items()):
        supplier, currency, _ = key
        net = group["paid"] - group["reversed"]
        conflict = group["approved"] is None
        excess = None if conflict else max(ZERO, net - group["approved"])
        if excess:
            totals[currency, supplier] += excess
        details.append(dict(zip(KEYS.split(), key), **group, net=net, excess=excess,
                            level="CRITICAL" if conflict or excess else "OK"))
    ranking = []
    last_currency = None
    for (currency, supplier), value in sorted(
        totals.items(), key=lambda item: (item[0][0], -item[1], item[0][1])
    ):
        if currency != last_currency:
            rank = 0
            last_currency = currency
        rank += 1
        ranking.append(dict(currency=currency, rank=rank, supplier_ref=supplier, recoverable=value))
    critical = any(g["level"] == "CRITICAL" for g in details)
    level = "CRITICAL" if critical else "WARNING" if uncertain else "OK"
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, level=level,
                groups=details, uncertain=uncertain, ranking=ranking)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", POLICY, "", f"总体状态 **{report['level']}**",
             "", "## 分币种追偿排名", "", "|币种|序位|供应商|可追偿超额|", "|---|---:|---|---:|"]
    for r in report["ranking"]:
        lines.append(f"|{r['currency']}|{r['rank']}|`{r['supplier_ref']}`|{r['recoverable']}|")
    if not report["ranking"]:
        lines.append("\n无可列入排名的确认超付。")
    lines += ["", "## 审批核对", "", "|供应商|币种|义务|批准|付款|冲销|净付|超付|状态|",
              "|---|---|---|---:|---:|---:|---:|---:|---|"]
    for g in report["groups"]:
        approved, excess = g["approved"], g["excess"]
        if approved is None:
            approved = "审批金额冲突（APPROVAL_CONFLICT） " + " / ".join(map(str, g["approved_values"]))
            excess = "待核"
        lines.append(f"|`{g['supplier_ref']}`|{g['currency']}|`{g['obligation_id']}`|"
                     f"{approved}|{g['paid']}|{g['reversed']}|{g['net']}|{excess}|{g['level']}|")
    lines += ["", "## WARNING 待核流水（不计入排名）" if report["uncertain"] else "## 待核流水", ""]
    for u in report["uncertain"]:
        reason = "审批键未匹配" if u["reason"] == "NO_APPROVAL_MATCH" else "参考号未确认"
        lines.append(f"- `{u['payment_id']}` · `{u['supplier_ref']}` · "
                     f"`{u['obligation_id']}` · 净付 {u['currency']} {u['net']}，{reason}")
    if not report["uncertain"]:
        lines.append("无。")
    return "\n".join(lines)


def build_demo_data():
    def key(ref, oid):
        return dict(supplier_ref=ref, currency="CNY", obligation_id=oid)

    def pay(tid, ref, oid, value, confirmed=True):
        return dict(key(ref, oid), kind="payment", id=tid, date="2026-01-02",
                    amount=value, confirmed=confirmed)

    return dict(obligations=[dict(key("S-A", "O1"), approved=1000),
                             dict(key("S-B", "O2"), approved=500)],
                transactions=[pay("P1", " s-a ", "O1", 600), pay("P2", "S-A", "O1", 400),
                              pay("P3", "S-A", "O1", 400), pay("P4", "S-B", "O2", 500),
                              pay("P5", "S-B", "O2", 500, False),
                              dict(kind="reversal", id="R1", payment_id="P3",
                                   date="2026-01-03", amount=150)])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def loads(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="确认超付或审批金额冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = loads(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
