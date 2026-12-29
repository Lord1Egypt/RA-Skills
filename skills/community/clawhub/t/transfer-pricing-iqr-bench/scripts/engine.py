#!/usr/bin/env python3
"""跨国集团关联交易转让定价四分位区间辅助预检。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from functools import cmp_to_key
from pathlib import Path

TITLE = "跨国集团关联交易转让定价（Transfer Pricing）加价率四分位区间（IQR）合规对标审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供税务合规辅助预检，不构成最终审计结论、预约定价安排（APA）或税务意见。"
METRICS = ("NCP", "OM", "Berry", "ROA")
DOCS = {"local_file": "本地文档", "master_file": "主体文档", "cbcr": "国别报告"}
ZERO = D(0)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required}，可选 {optional or '无'}")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,2})?", raw):
        raise ValueError(f"{key} 格式错误，整数最多24位，小数最多2位")
    n = D(raw)
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


def token(raw):
    if "e" in raw.lower():
        raise ValueError("禁止科学计数法")
    return number(raw, "JSON 数值")


def parse_year(value):
    # JSON 数值由 token 转为 Decimal，保留小数位，须在转为整数前检查。
    if not isinstance(value, (str, int, D)) or not re.fullmatch(r"[1-9][0-9]{3}", str(value)):
        raise ValueError("年份须为四位整数")
    return int(value)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=token,
                      parse_int=token, parse_constant=token, object_pairs_hook=unique)


def fixed(value, places="0.01"):
    v = value.quantize(D(places), rounding=ROUND_HALF_UP)
    return format(v if v else abs(v), "f")


def ratio(pair):
    return fixed(pair[0] / pair[1], "0.000000000001")


def compare(a, b):
    # 交叉相乘避免循环小数在边界比较前舍入。
    return a[0] * b[1] - b[0] * a[1]


def percentile(ordered, p):
    rank = D(len(ordered) - 1) * p
    i = int(rank)
    w = rank - D(i)
    if not w:
        return ordered[i]
    a, b = ordered[i]
    c, d = ordered[i + 1]
    return (D(1) - w) * a * d + w * c * b, b * d


def party(obj, seen, tested=False):
    fields(obj, "id years")
    key = obj["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", key):
        raise ValueError("id 格式错误")
    if key in seen:
        raise ValueError("企业 id 重复")
    seen.add(key)
    rows = obj["years"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= (1 if tested else 20):
        raise ValueError("受测方需单年，可比企业需1至20年")
    years = []
    sales = cost = expense = assets = ZERO
    for row in rows:
        fields(row, "year revenue cogs opex assets")
        y = parse_year(row["year"])
        if years and y <= years[-1]:
            raise ValueError("年份须严格递增")
        years.append(y)
        r, c, e, a = (number(row[k], k) for k in ("revenue", "cogs", "opex", "assets"))
        if not r or not e or not a:
            raise ValueError("收入、营业费用和资产必须为正")
        sales += r
        cost += c
        expense += e
        assets += a
    gross = sales - cost
    profit = gross - expense
    pairs = dict(NCP=(profit, cost + expense), OM=(profit, sales),
                 Berry=(gross, expense), ROA=(profit, assets))
    return dict(id=key, years=years, ratios={k: ratio(v) for k, v in pairs.items()}), pairs


def documentation(data, alerts):
    fields(data, "entity_revenue group_revenue thresholds")
    limits = data["thresholds"]
    fields(limits, " ".join(DOCS))
    results = {}
    for key, label in DOCS.items():
        basis = "entity_revenue" if key == "local_file" else "group_revenue"
        revenue = number(data[basis], basis)
        threshold = number(limits[key], key)
        if not threshold:
            raise ValueError("文档门槛必须为正")
        hit = revenue >= threshold
        results[key] = dict(basis=basis, revenue=fixed(revenue),
                            threshold=fixed(threshold), triggered=hit)
        if hit:
            alerts.append(dict(level="WARNING", code=key, message=f"{label}达到拟议门槛，请核实申报义务"))
    return results


def calculate(data):
    with localcontext() as ctx:
        # 每个累计金额至多28位有效数字，插值及调整分子最多三个金额相乘。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "pli tested comparables documentation", "target")
    metric = data["pli"]
    mode = data.get("target", "median")
    if metric not in METRICS or mode not in ("median", "boundary"):
        raise ValueError("pli 或 target 无效")
    peers = data["comparables"]
    if not isinstance(peers, list) or not 2 <= len(peers) <= 1000:
        raise ValueError("需要2至1000家可比企业")
    seen = set()
    tested, actual = party(data["tested"], seen, True)
    sample = []
    values = {k: [] for k in METRICS}
    for obj in peers:
        peer, pairs = party(obj, seen)
        if peer["years"][-1] > tested["years"][0] or (sample and peer["years"] != sample[0]["years"]):
            raise ValueError("可比年份需一致且不得晚于受测年度")
        sample.append(peer)
        for k in METRICS:
            values[k].append(pairs[k])

    quartiles = {}
    for k, items in values.items():
        ordered = sorted(items, key=cmp_to_key(compare))
        quartiles[k] = [percentile(ordered, D(p)) for p in ("0.25", "0.5", "0.75")]
    low, median, high = quartiles[metric]
    current = actual[metric]
    position = "BELOW" if compare(current, low) < 0 else "ABOVE" if compare(current, high) > 0 else "IN"
    alerts = []
    goal = None
    delta = ZERO
    if position != "IN":
        alerts.append(dict(level="CRITICAL", code=position, message=f"{metric} 超出四分位区间，存在调整风险"))
        goal = median if mode == "median" else (low if position == "BELOW" else high)
        # 收入变动同步改变营业利润和毛利，OM 的收入分母也变动。
        divisor = goal[1] - goal[0] if metric == "OM" else goal[1]
        delta = compare(goal, current) / divisor
        if actual["OM"][1] + D(fixed(delta)) <= ZERO:
            raise ValueError("调整后收入非正，收入调整模型不适用")
    docs = documentation(data["documentation"], alerts)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, currency="USD", pli=metric,
                target=mode, tested=tested, comparables=sample, count=len(sample),
                iqr={k: dict(zip(("q1", "q2", "q3"), map(ratio, v))) for k, v in quartiles.items()},
                position=position, target_ratio=ratio(goal) if goal else None,
                adjustment=fixed(delta), documentation=docs, alerts=alerts)


def build_demo_data():
    def company(key, years, markup):
        return dict(id=key, years=[dict(year=y, revenue=(100 + markup) * scale,
                    cogs=80 * scale, opex=20 * scale, assets=150 * scale)
                    for y, scale in years])
    return dict(pli="NCP", tested=company("受测", [(2025, 10000)], 1),
                comparables=[company(f"样本{i}", [(2023, 8000), (2024, 10000)], m)
                             for i, m in enumerate((3, 5, 7, 9))],
                documentation=dict(entity_revenue=1010000, group_revenue=90000000,
                    thresholds=dict(local_file=1000000, master_file=50000000, cbcr=800000000)))


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"区间、调整策略和文档门槛均为{POLICY}。金额单位 USD，比率用小数表示。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 年末调整", "", f"受测指标 {r['pli']}，位置 {r['position']}，策略 {r['target']}，"
              f"目标比率 {r['target_ratio'] or '无需调整'}，收入调整额 **{r['adjustment']}**（正增负减）。",
              "", f"## 四分位区间（{r['count']} 家）", "", "|指标|Q1|中位数|Q3|", "|---|---:|---:|---:|"]
    for k, q in r["iqr"].items():
        lines.append(f"|{k}|{q['q1']}|{q['q2']}|{q['q3']}|")
    lines += ["", "## 多年加权指标", "", "|角色|代号|年度|NCP|OM|Berry|ROA|", "|---|---|---|---:|---:|---:|---:|"]
    for i, row in enumerate([r["tested"], *r["comparables"]]):
        cells = ["受测" if not i else "可比", f"`{row['id']}`", ",".join(map(str, row["years"])), *row["ratios"].values()]
        lines.append("|" + "|".join(cells) + "|")
    lines += ["", "## 文档预检", "", "|文档|口径|收入|拟议门槛|触发|", "|---|---|---:|---:|---|"]
    for k, d in r["documentation"].items():
        lines.append(f"|{DOCS[k]}|{d['basis']}|{d['revenue']}|{d['threshold']}|{'是' if d['triggered'] else '否'}|")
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
        r = calculate(build_demo_data() if args.demo else load_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(r, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(r))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in r["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
