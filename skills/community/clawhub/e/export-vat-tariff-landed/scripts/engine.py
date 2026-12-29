#!/usr/bin/env python3
"""跨境报价与出口税负情景测算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "跨境外贸出口退税（免抵退）、海关关税完税价与 Incoterms 贸易落地成本核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供贸易财务辅助测算，不作为正式报关、退税申报或最终审计依据。"
TERMS = ("EXW", "FOB", "CFR", "CIF", "DDP")
RATES = "tariff_rate import_vat_rate excise_rate vat_rate"
AMOUNTS = "quote inland port freight insurance delivery cost_cny credit_cny"
REQUIRED = ("id term mode quantity specific spot forward " + AMOUNTS + " " + RATES).split()
ONE = D("1")
ZERO = D("0")


def numeric(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError(f"{key} 格式错误")
    n = D(value)
    places = 2 if key in AMOUNTS.split() or key == "purchase_cny" else 8
    limit = ONE if key.endswith("_rate") else D("1000000000000")
    if not n.is_finite() or not ZERO <= n <= limit or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 超出范围或精度")
    if (key in ("quantity", "quote", "spot", "forward") and not n) or (
            key == "excise_rate" and n == ONE):
        raise ValueError(f"{key} 边界无效")
    return n if n else ZERO


def fixed(n, unit="0.01"):
    rounded = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else rounded.copy_abs(), "f")


def missing(value):
    return value is None or isinstance(value, str) and not value.strip()


def validate(row):
    if not isinstance(row, dict) or not set(REQUIRED) <= row.keys() or (
            row.keys() - set(REQUIRED) - {"hs", "refund_rate", "purchase_cny"}):
        raise ValueError("报价字段缺失或多余")
    # Reject controls before whitespace-only optional fields become missing.
    if any(isinstance(v, str) and re.search(r"[\x00-\x1f\x7f-\x9f]", v) for v in row.values()):
        raise ValueError("报价字段不能包含控制字符")
    if not isinstance(row["id"], str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", row["id"]):
        raise ValueError("id 格式错误")
    if row["term"] not in TERMS or row["mode"] not in ("免抵退", "免退"):
        raise ValueError("term 或 mode 无效")
    if ("purchase_cny" in row) != (row["mode"] == "免退"):
        raise ValueError("仅免退模式必须提供 purchase_cny")
    hs = row.get("hs")
    if not missing(hs) and (not isinstance(hs, str) or not re.fullmatch(r"[0-9]{6}(?:[0-9]{2}){0,2}", hs)):
        raise ValueError("hs 需要六、八或十位数字字符串")
    values = {k: numeric(v, k) for k, v in row.items()
              if k not in ("id", "term", "mode", "hs", "refund_rate")}
    if "purchase_cny" in values and not values["purchase_cny"]:
        raise ValueError("purchase_cny 必须为正")
    if not missing(row.get("refund_rate")):
        values["refund_rate"] = numeric(row["refund_rate"], "refund_rate")
    return values


def valuation(term, v):
    # Keep a common denominator through DDP inversion and subsequent tie rounding.
    origin = v["inland"] + v["port"]
    onward = v["freight"] + v["insurance"]
    specific = v["quantity"] * v["specific"]
    duty_factor = ONE + v["tariff_rate"]
    vat_factor = ONE + v["import_vat_rate"]
    remainder = ONE - v["excise_rate"]
    if term == "DDP":
        denominator = duty_factor * vat_factor
        cif = (v["quote"] - v["delivery"]) * remainder - specific * vat_factor
    else:
        denominator = ONE
        cif = v["quote"] + {"EXW": origin + onward, "FOB": onward,
                            "CFR": v["insurance"], "CIF": ZERO}[term]
    fob = cif - onward * denominator
    exw = fob - origin * denominator
    if exw <= ZERO:
        raise ValueError("报价不足以覆盖费用和正出厂价")
    duty = cif * v["tariff_rate"] + specific * denominator
    base = cif + duty
    divisor = denominator * remainder
    prices = {"EXW": exw, "FOB": fob, "CFR": cif - v["insurance"] * denominator,
              "CIF": cif, "ad_valorem": cif * v["tariff_rate"],
              "specific_duty": specific * denominator, "tariff": duty}
    costs = {k: fixed(n / denominator) for k, n in prices.items()}
    costs.update(excise=fixed(base * v["excise_rate"] / divisor),
                 import_vat=fixed(base * v["import_vat_rate"] / divisor),
                 DDP=fixed((base * vat_factor + v["delivery"] * divisor) / divisor))
    return costs, fob, exw, denominator


def scenario(v, fx, fob, exw, den, alert, label, cost_conflict):
    revenue = fob * fx
    result = dict(fx=format(fx, "f"), fob_cny=fixed(revenue / den),
                  tax_base_cny=None, non_refundable_cny=None, theoretical_cny=None,
                  cash_cny=None, offset_cny=None, profit_cny=None, margin_pct=None)
    rate = v.get("refund_rate")
    if rate is None or rate > v["vat_rate"]:
        if exw * fx < v["cost_cny"] * den:
            alert("NEGATIVE_MARGIN", label + "未计征退差已亏损")
        return result
    trading = "purchase_cny" in v
    base = v["purchase_cny"] * den if trading else revenue
    loss = base * (v["vat_rate"] - rate)
    theoretical = D(fixed(base * rate / den))
    cash = theoretical if trading else min(theoretical, v["credit_cny"])
    profit = exw * fx - v["cost_cny"] * den - loss
    result.update(tax_base_cny=fixed(base / den), non_refundable_cny=fixed(loss / den),
                  theoretical_cny=fixed(theoretical), cash_cny=fixed(cash),
                  offset_cny=fixed(theoretical - cash))
    if not cost_conflict:
        result.update(profit_cny=fixed(profit / den),
                      margin_pct=fixed(profit * D("100") / revenue, "0.000001"))
    if profit < ZERO:
        alert("NEGATIVE_MARGIN", label + "净利润为负")
    return result


def calculate(data):
    if (not isinstance(data, dict) or set(data) != {"quotes"} or
            not isinstance(data["quotes"], list) or not 1 <= len(data["quotes"]) <= 1000):
        raise ValueError("需要包含 1 至 1000 项的 quotes 数组")
    seen, alerts, rows = set(), [], []
    with localcontext() as ctx:
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        for row in data["quotes"]:
            v = validate(row)
            key = row["id"]
            if key in seen:
                raise ValueError("报价 id 重复")
            seen.add(key)

            def alert(code, message):
                alerts.append(dict(id=key, level="CRITICAL", code=code, message=message))

            if missing(row.get("hs")):
                alert("MISSING_HS", "缺少 HS 编码")
            if "refund_rate" not in v:
                alert("MISSING_REFUND_RATE", "缺少退税率")
            elif v["refund_rate"] > v["vat_rate"]:
                alert("RATE_CONFLICT", "退税率高于征税率")
            cost_conflict = v.get("purchase_cny", ZERO) > v["cost_cny"]
            if cost_conflict:
                gap = fixed(v["purchase_cny"] - v["cost_cny"])
                alert("PURCHASE_COST_CONFLICT",
                      f"可退税采购额 purchase_cny 超出总成本 cost_cny {gap} 元，请核对两项金额。"
                      "退税仅按填报采购额试算，净利润和净利率待核。")
            costs, fob, exw, den = valuation(row["term"], v)
            result = dict(id=key, term=row["term"], mode=row["mode"], costs=costs)
            for name, label in (("spot", "即期"), ("forward", "远期")):
                result[name] = scenario(v, v[name], fob, exw, den, alert, label, cost_conflict)
            rows.append(result)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, quotes=rows, alerts=alerts)


def build_demo_data():
    normal = dict(id="A", term="FOB", mode="免抵退", hs="000000", quote=10000,
                  quantity=100, inland=200, port=100, freight=500, insurance=50,
                  delivery=80, specific=2, tariff_rate="0.05", import_vat_rate="0.1",
                  excise_rate="0.05", vat_rate="0.13", refund_rate="0.09",
                  credit_cny=3000, cost_cny=54000, spot="7.2", forward="7.0")
    return {"quotes": [normal, dict(normal, id="B", mode="免退", purchase_cny=65000,
                                    cost_cny=66000, hs=None)]}


def render_markdown(report):
    lines = ["# " + TITLE, "", NOTICE, "", "税率与预警阈值均为" + POLICY, "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** `{a['id']}` {a['code']} {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    for row in report["quotes"]:
        c = row["costs"]
        lines += ["", f"## `{row['id']}` · {row['term']} · {row['mode']}", "",
                  "报价币种总额（CIF 为模拟完税价）", "",
                  "|EXW|FOB|CFR|CIF|DDP|", "|---:|---:|---:|---:|---:|",
                  "|" + "|".join(c[k] for k in TERMS) + "|", "",
                  f"从价 {c['ad_valorem']}，从量 {c['specific_duty']}，关税合计 {c['tariff']}，"
                  f"消费税 {c['excise']}，进口增值税 {c['import_vat']}。", "",
                  "出口测算（人民币元，— 表示待核）", "",
                  "|情景|汇率|FOB|退税基数|不得免征和抵扣|理论退税|现金退税|免抵税额|净利润|净利率 %|",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for name, label in (("spot", "即期"), ("forward", "远期")):
            lines.append("|" + label + "|" + "|".join(x or "—" for x in row[name].values()) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(token):
    raise ValueError("非法 JSON 数值")


def parse_decimal(token):
    if "e" in token or "E" in token:
        raise ValueError("JSON 数值不能使用指数形式")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数错误，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_decimal, parse_int=D,
            parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
