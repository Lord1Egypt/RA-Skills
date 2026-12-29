#!/usr/bin/env python3
"""递延所得税余额、税率变动与亏损可收回性辅助复核。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "企业所得税递延所得税资产/负债（DTA/DTL）暂时性差异、税率重估与减值复算器"
NOTICE = "仅供财税辅助复核，不构成注册会计师审计签署或最终审计结论。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO, HUNDRED = D("0"), D("100")


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP) or ZERO


def show(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def token(s):
    if "e" in s.lower() or len(s) > 40 or s in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("仅接受普通十进制数字")
    return D(s)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_int=token, parse_float=token,
                      parse_constant=token, object_pairs_hook=unique)


def number(row, key, mode="amount"):
    v = row[key]
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    s = str(v)
    if len(s) > 40 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", s):
        raise ValueError(f"{key} 数字格式错误")
    n = D(s)
    if mode == "year":
        if not D("1") <= n <= D("9999") or n != n.to_integral_value():
            raise ValueError(f"{key} 年份无效")
        return n.to_integral_value()
    rate = mode == "rate"
    limit = HUNDRED if rate else D("1e24")
    if n.as_tuple().exponent < (-6 if rate else -2) or not (
            (-limit if mode == "signed" else ZERO) <= n <= limit):
        raise ValueError(f"{key} 超出范围或精度")
    return n or ZERO


def fields(row, required, optional=""):
    keys = set(required.split())
    if not isinstance(row, dict) or not keys <= row.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def rows(data, key):
    values = data[key]
    if not isinstance(values, list) or len(values) > 10000:
        raise ValueError(f"{key} 须为最多一万行的数组")
    return values


def identifier(row, seen):
    key = row["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,48}", key):
        raise ValueError("id 格式无效")
    if key in seen:
        raise ValueError("id 重复")
    seen.add(key)
    return key


def bridge(data, pnl, alerts):
    profit = number(data, "pretax_profit", "signed")
    statutory = number(data, "statutory_pct", "rate")
    actual = number(data, "reported_tax", "signed")
    cap = number(data, "materiality") if "materiality" in data else ZERO
    base = money(profit * statutory / HUNDRED)
    adjustments = []
    seen = set()
    other = ZERO
    for row in rows(data, "adjustments"):
        fields(row, "id tax")
        key = identifier(row, seen)
        tax = number(row, "tax", "signed")
        other += tax
        adjustments.append(dict(id=key, tax=tax))
    expected = base + other + pnl
    plug = actual - expected
    if abs(plug) > cap:
        alerts.append(dict(level="CRITICAL", code="ETR_PLUG", message=f"未解释税额 {show(plug)} 超限"))
    elif plug:
        alerts.append(dict(level="WARNING", code="ETR_RESIDUAL", message="限内仍有未解释税额"))
    if not profit:
        alerts.append(dict(level="WARNING", code="ZERO_PROFIT", message="税前利润为零，仅核对金额"))

    def pct(amount):
        if not profit:
            return None
        return (amount * HUNDRED / profit).quantize(D("0.000001"), rounding=ROUND_HALF_UP) or ZERO

    return dict(pretax_profit=profit, statutory_pct=statutory, statutory_tax=base,
                adjustments=adjustments, other_tax=other, pnl=pnl, expected_tax=expected,
                reported_tax=actual, plug=plug, materiality=cap, other_pp=pct(other),
                pnl_pp=pct(pnl), expected_pct=pct(expected), etr_pct=pct(actual), plug_pp=pct(plug))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return _audit(data)


def _audit(data):
    fields(data, "standard year items forecast pretax_profit statutory_pct reported_tax adjustments",
           "materiality")
    standard = data["standard"]
    if standard not in ("IAS12", "CAS18", "ASC740"):
        raise ValueError("standard 无效")
    year = number(data, "year", "year")
    forecast = []
    last = year
    for row in rows(data, "forecast"):
        fields(row, "year income")
        current = number(row, "year", "year")
        if current <= last:
            raise ValueError("预测年份必须在报告年后且严格递增")
        income = number(row, "income")
        forecast.append(dict(year=current, income=income, remaining=income))
        last = current

    items = rows(data, "items")
    if not items:
        raise ValueError("items 不能为空")
    prepared = []
    seen = set()
    for row in items:
        if not isinstance(row, dict):
            raise ValueError("项目必须为对象")
        common = "id kind origin old_pct enacted_pct "
        nol = row.get("kind") == "nol"
        fields(row, common + ("loss expiry recognized" if nol else "carrying tax_base"))
        key = identifier(row, seen)
        if row["kind"] not in ("asset", "liability", "nol") or row["origin"] not in ("PL", "OCI"):
            raise ValueError("kind 或 origin 无效")
        expiry = number(row, "expiry", "year") if nol else None
        if nol and (expiry < year or row["origin"] != "PL"):
            raise ValueError("亏损到期年不得早于报告年，来源须为 PL")
        prepared.append((expiry, key, row))

    alerts, details = [], []
    totals = dict.fromkeys("gross_dta allowance booked_dta dtl required_allowance "
                           "overstatement pnl oci".split(), ZERO)
    cursor = 0
    # 先到期先使用，同年按编号排序。每一元预测所得至多使用一次。
    for expiry, key, row in sorted(prepared, key=lambda t: (t[0] or ZERO, t[1])):
        kind = row["kind"]
        old, new = (number(row, k, "rate") for k in ("old_pct", "enacted_pct"))
        detail = dict(id=key, kind=kind, origin=row["origin"], old_pct=old, enacted_pct=new)
        if expiry is not None:
            loss = number(row, "loss")
            recognized = number(row, "recognized")
            if not loss or recognized > loss:
                raise ValueError("亏损须为正，确认基数不得超过亏损")
            diff = -loss
            supported = ZERO
            while cursor < len(forecast) and forecast[cursor]["year"] <= expiry and supported < loss:
                bucket = forecast[cursor]
                used = min(loss - supported, bucket["remaining"])
                supported += used
                bucket["remaining"] -= used
                if not bucket["remaining"]:
                    cursor += 1
            detail.update(loss=loss, expiry=expiry, supported=supported, recognized=recognized)
        else:
            carrying = number(row, "carrying")
            base = number(row, "tax_base")
            diff = carrying - base if kind == "asset" else base - carrying
            recognized = supported = max(-diff, ZERO)
            detail.update(carrying=carrying, tax_base=base)

        tax_base = max(diff, ZERO) - recognized
        before = money(tax_base * old / HUNDRED)
        after = money(tax_base * new / HUNDRED)
        gross = money(max(-diff, ZERO) * new / HUNDRED)
        booked = max(-after, ZERO)
        ceiling = money(supported * new / HUNDRED)
        excess = max(booked - ceiling, ZERO)
        if excess:
            alerts.append(dict(level="CRITICAL", code="NOL_OVERSTATEMENT",
                               message=f"{key} 亏损递延所得税资产高估 {show(excess)}"))
        elif expiry is not None and supported < loss:
            alerts.append(dict(level="WARNING", code="NOL_SHORTFALL",
                               message=f"{key} 到期前无法全额使用亏损，确认额未超限"))
        # ASC 740 按税法变动计入持续经营损益的情形处理。
        oci = standard != "ASC740" and row["origin"] == "OCI"
        change = after - before
        amounts = dict(gross_dta=gross, allowance=gross - booked, booked_dta=booked,
                       dtl=max(after, ZERO), required_allowance=gross - ceiling,
                       overstatement=excess, pnl=ZERO if oci else change, oci=change if oci else ZERO)
        for name, value in amounts.items():
            totals[name] += value
        detail.update(difference=diff, classification="DTL" if diff > ZERO else "DTA" if diff else "NONE",
                      old_net=before, new_net=after, **amounts)
        details.append(detail)
    return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, standard=standard, year=year,
                items=details, forecast=forecast, totals=totals,
                bridge=bridge(data, totals["pnl"], alerts), alerts=alerts)


def build_demo_data():
    return dict(standard="IAS12", year=2026, pretax_profit=1000000, statutory_pct=25,
                reported_tax=259000, materiality=100, adjustments=[dict(id="永久差异", tax=1000)],
                forecast=[dict(year=2027, income=20000)],
                items=[dict(id="折旧", kind="asset", carrying=600000, tax_base=400000,
                            origin="PL", old_pct=15, enacted_pct=25),
                       dict(id="重估", kind="asset", carrying=90000, tax_base=50000,
                            origin="OCI", old_pct=15, enacted_pct=25),
                       dict(id="质保", kind="liability", carrying=30000, tax_base=0,
                            origin="PL", old_pct=15, enacted_pct=25),
                       dict(id="亏损甲", kind="nol", loss=80000, recognized=60000, expiry=2027,
                            origin="PL", old_pct=15, enacted_pct=25),
                       dict(id="亏损乙", kind="nol", loss=10000, recognized=0, expiry=2028,
                            origin="PL", old_pct=25, enacted_pct=25)])


def render_markdown(report):
    r = json.loads(json.dumps(report, default=show))
    b, t = r["bridge"], r["totals"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"{r['year']} 年 · {r['standard']} · 金额单位为元，正数为费用，负数为收益。",
             f"重要性上限 {b['materiality']} 元（{POLICY}）。", "", "## 风险提示", ""]
    for alert in r["alerts"]:
        message = alert["message"]
        if alert["code"] in ("NOL_OVERSTATEMENT", "NOL_SHORTFALL"):
            # 亏损提示以不含空格的编号开头，JSON 保留纯文本。
            key, detail = message.split(" ", 1)
            message = f"`{key}` {detail}"
        lines.append(f"- **{alert['level']}** {alert['code']} {message}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 暂时性差异与税率重估", "",
              "|编号|差异|分类|原税率→新税率|DTA 毛额|已扣减|确认 DTA|DTL|损益|OCI|",
              "|---|---:|---|---|---:|---:|---:|---:|---:|---:|"]
    for i in r["items"]:
        lines.append("|`{id}`|{difference}|{classification}|{old_pct}%→{enacted_pct}%|{gross_dta}|"
                     "{allowance}|{booked_dta}|{dtl}|{pnl}|{oci}|".format(**i))
    lines += ["", "合计确认 DTA {booked_dta}，DTL {dtl}，损益 {pnl}，OCI {oci}。".format(**t),
              "", "## 亏损到期与可收回性", "",
              "需扣减 {required_allowance}，逐项高估合计 {overstatement}。".format(**t), ""]
    for i in r["items"]:
        if i["kind"] == "nol":
            lines.append("- `{id}` 于 {expiry} 年到期，亏损 {loss}，可使用 {supported}，"
                         "确认基数 {recognized}，高估 {overstatement}。".format(**i))
    lines += ["", "## 有效税率调节", "",
              "税前利润 {pretax_profit}，法定税率 {statutory_pct}%，基准税额 {statutory_tax}。"
              "其他调整 {other_tax}，损益重估 {pnl}，应计 {expected_tax}，"
              "列报 {reported_tax}，未解释 {plug}。".format(**b), "",
              "其他调整 {other_pp} 个百分点，损益重估 {pnl_pp} 个百分点，预期税率 {expected_pct}%，"
              "列报 ETR {etr_pct}%，未解释 {plug_pp} 个百分点。".format(**b)
              if b["etr_pct"] is not None else "税前利润为零，ETR 不适用。"]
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
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=show, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
