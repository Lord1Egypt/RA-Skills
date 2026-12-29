#!/usr/bin/env python3
"""B2B 客户健康度、续约风险与增购留白测算。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "B2B 客户健康度多维量化评分、续约风险预警与交叉/增购留白（Whitespace）测算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "仅供经营分析的辅助工具，不构成最终审计结论或续约承诺。"
ZERO, FULL = D("0"), D("100")
RED, GREEN, WINDOW, SEAT_GATE = map(D, ("50", "75", "90", "85"))
P1, P2 = D("25"), D("10")
RATES = {"Red": D("30"), "Yellow": D("70"), "Green": D("95")}
DIMENSIONS = "usage seats support satisfaction sponsor"
AMOUNTS = "arr at_risk_arr forecast_arr gap_arr seat_arr module_arr expansion_arr".split()


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段须恰为 {names}")


def number(value, key, low=ZERO, high=FULL, whole=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,2})?", str(value)):
        raise ValueError(f"{key} 格式错误，最多两位小数")
    n = D(value)
    if not low <= n <= high or (whole and n != n.to_integral_value()):
        raise ValueError(f"{key} 超出范围或须为整数")
    return n or ZERO


def money(value, key):
    return number(value, key, high=D("999999999999999.99"))


def count(row, key):
    return number(row[key], key, high=D("999999999"), whole=True)


def cents(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", value):
        raise ValueError("客户或模块代号无效")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def score_account(row, as_of, weights, modules):
    fields(row, "id renewal arr usage_pct seats_pct p1 p2 sponsor_pct extra_seats "
                "seat_price owned " + ("nps" if isinstance(row, dict) and "nps" in row else "csat_pct"))
    customer = identifier(row["id"])
    renewal = day(row["renewal"])
    days = D((renewal - as_of).days)
    if days < ZERO:
        raise ValueError("续约日早于基准日")
    quarter = f"{renewal.year:04d}-Q{(D(renewal.month) - 1) // D(3) + 1}"
    arr = cents(money(row["arr"], "arr"))
    if not arr:
        raise ValueError("arr 必须为正")
    owned = row["owned"]
    if not isinstance(owned, list):
        raise ValueError("owned 须为数组")
    known = {identifier(code) for code in owned}
    if len(known) != len(owned) or not known <= modules.keys():
        raise ValueError("owned 含重复或未知模块")
    seats = number(row["seats_pct"], "seats_pct")
    extra = count(row, "extra_seats")
    price = money(row["seat_price"], "seat_price")
    if extra and not price:
        raise ValueError("拟增席位须有正年单价")
    support = max(ZERO, FULL - P1 * count(row, "p1") - P2 * count(row, "p2"))
    satisfaction = ((number(row["nps"], "nps", -FULL) + FULL) / D("2")
                    if "nps" in row else number(row["csat_pct"], "csat_pct"))
    parts = dict(usage=number(row["usage_pct"], "usage_pct"), seats=seats,
                 support=support, satisfaction=satisfaction,
                 sponsor=number(row["sponsor_pct"], "sponsor_pct"))
    score = sum((parts[k] * weights[k] for k in parts), ZERO) / FULL
    tier = "Red" if score < RED else "Yellow" if score < GREEN else "Green"
    alert = None
    if days <= WINDOW and tier != "Green":
        alert = "CRITICAL" if tier == "Red" else "WARN"
    forecast = cents(arr * RATES[tier] / FULL)
    eligible = tier == "Green"
    missing = sorted(modules.keys() - known) if eligible else []
    seat_arr = cents(extra * price if eligible and seats >= SEAT_GATE else ZERO)
    module_arr = cents(sum((modules[k] for k in missing), ZERO))
    return dict(id=customer, renewal=row["renewal"], quarter=quarter, days=days,
                parts=parts, score=score, tier=tier, alert=alert, arr=arr,
                at_risk_arr=cents(ZERO) if eligible else arr,
                forecast_arr=forecast, gap_arr=arr - forecast, missing=missing,
                seat_arr=seat_arr, module_arr=module_arr, expansion_arr=seat_arr + module_arr)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        fields(data, "as_of weights modules accounts")
        as_of = day(data["as_of"])
        fields(data["weights"], DIMENSIONS)
        weights = {k: number(data["weights"][k], k) for k in DIMENSIONS.split()}
        if sum(weights.values(), ZERO) != FULL:
            raise ValueError("权重合计须精确等于 100.00%")
        if not isinstance(data["modules"], dict):
            raise ValueError("modules 须为对象")
        modules = {identifier(k): money(v, k) for k, v in data["modules"].items()}
        if any(not price for price in modules.values()):
            raise ValueError("模块年价须为正")
        if not isinstance(data["accounts"], list) or not data["accounts"]:
            raise ValueError("accounts 须为非空数组")
        accounts, groups = {}, {}
        totals = dict.fromkeys(AMOUNTS, cents(ZERO))
        for row in data["accounts"]:
            item = score_account(row, as_of, weights, modules)
            if item["id"] in accounts:
                raise ValueError("客户代号重复")
            accounts[item["id"]] = item
            key = item["quarter"], item["tier"]
            if key not in groups:
                groups[key] = dict(quarter=key[0], tier=key[1], **dict.fromkeys(AMOUNTS, cents(ZERO)))
            for field in AMOUNTS:
                groups[key][field] += item[field]
                totals[field] += item[field]
        risks = sorted((a for a in accounts.values() if a["at_risk_arr"]),
                       key=lambda a: (-a["arr"], a["renewal"], a["id"]))
        return dict(title=TITLE, policy=POLICY, disclaimer=DISCLAIMER, as_of=data["as_of"],
                    weights=weights, renewal_pct=RATES, red_below=RED, green_from=GREEN,
                    window_days=WINDOW, seats_from=SEAT_GATE, p1_penalty=P1, p2_penalty=P2,
                    totals=totals, waterfall=[groups[k] for k in sorted(groups)],
                    top10=[a["id"] for a in risks[:10]], accounts=list(accounts.values()))


def build_demo_data():
    base = dict(p1=0, p2=1, seat_price=600, extra_seats=10, owned=["Audit"])
    return dict(as_of="2026-01-01", weights=dict(usage=25, seats=25, support=20,
                satisfaction=15, sponsor=15), modules=dict(Audit=2400, Insights=3600),
                accounts=[
                    dict(base, id="A", renewal="2026-02-01", arr=80000, usage_pct=20,
                         seats_pct=35, nps=-40, sponsor_pct=10, p1=3),
                    dict(base, id="B", renewal="2026-04-01", arr=50000, usage_pct=60,
                         seats_pct=65, csat_pct=70, sponsor_pct=50),
                    dict(base, id="C", renewal="2026-06-30", arr=96000, usage_pct=88,
                         seats_pct=90, nps=80, sponsor_pct=85)])


def fixed(n):
    return format(n, "f")


def render_markdown(r):
    t = r["totals"]
    lines = [f"# {TITLE}", "", DISCLAIMER, "",
             f"基准日 {r['as_of']}，金额单位为元。全部评分规则、权重及概率均为{POLICY}。",
             f"红档低于 {RED} 分，绿档从 {GREEN} 分起，其余黄档。预警期 {WINDOW} 天，增席门槛 {SEAT_GATE}%。",
             f"P1/P2 每单扣 {P1}/{P2} 分。五项权重（使用、席位、支持、满意、赞助）为 "
             + " / ".join(f"{x}%" for x in r["weights"].values()) + "。",
             "续约概率为 " + "、".join(f"{k} {v}%" for k, v in RATES.items()) + "。",
             "", f"总 ARR {t['arr']}，风险 ARR {t['at_risk_arr']}，加权续约 {t['forecast_arr']}，"
             f"缺口 {t['gap_arr']}。增购留白 {t['expansion_arr']}（席位 {t['seat_arr']}，模块 {t['module_arr']}）。",
             "", "## 风险客户 Top 10（按 ARR）", ""]
    index = {a["id"]: a for a in r["accounts"]}
    lines.extend(f"- {k}　{index[k]['arr']} 元，{index[k]['tier']}，{index[k]['renewal']} 到期"
                 for k in r["top10"])
    if not r["top10"]:
        lines.append("无风险客户。")
    lines += ["", "## 季度续约瀑布", "", "|季度|档位|ARR|风险 ARR|加权续约|缺口|增席|模块|留白|",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for g in r["waterfall"]:
        lines.append(f"|{g['quarter']}|{g['tier']}|" + "|".join(fixed(g[k]) for k in AMOUNTS) + "|")
    lines += ["", "## 客户预警与增购机会", "",
              "|客户|续约日|剩余天数|健康分|档位|预警|ARR|加权续约|增席|待购模块|模块金额|留白|",
              "|---|---|---:|---:|---|---|---:|---:|---:|---|---:|---:|"]
    for a in r["accounts"]:
        lines.append(f"|{a['id']}|{a['renewal']}|{a['days']}|{fixed(a['score'])}|{a['tier']}|"
                     f"{a['alert'] or '—'}|{a['arr']}|{a['forecast_arr']}|{a['seat_arr']}|"
                     f"{'、'.join(a['missing']) or '—'}|{a['module_arr']}|{a['expansion_arr']}|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if "e" in token.lower():
        raise ValueError("请使用普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_number,
            parse_int=parse_number, parse_constant=parse_number, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=fixed, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["alert"] == "CRITICAL" for a in report["accounts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
