#!/usr/bin/env python3
"""搜索排序与推荐系统离线评测。"""
import argparse
import json
import sys
from collections import Counter
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, ROUND_CEILING, localcontext
from fractions import Fraction
from itertools import combinations
from pathlib import Path

TITLE = "搜索排序与推荐系统离线指标评测器（MAP / NDCG / 多样性 / 覆盖率 / 头部马太基尼系数）"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供离线辅助分析，不构成最终审计结论。"
DEFAULTS = dict(gini_warn=D("0.4"), gini_critical=D("0.6"), coverage_min_pct=D("20"))
ZERO, ONE, HUNDRED = D(0), D(1), D(100)
LABELS = dict(map_at_k="MAP@K", ndcg_at_k="NDCG@K", mrr="MRR",
              recall_at_k="Recall@K", ild="列表内多样性 ILD", coverage_pct="目录覆盖率",
              new_exposure_pct="新品曝光占比", gini="曝光基尼系数", top_1_pct_share="头部 1% 曝光占比")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, optional=()):
    require(isinstance(obj, dict) and set(required) <= obj.keys() <= set(required).union(optional),
            "对象字段缺失或多余，应包含 " + " ".join(required))


def identifier(value):
    require(isinstance(value, str) and value and value.strip() == value and value.isprintable(),
            "标识须为非空可打印字符串且首尾无空白")
    return value


def ids(values, allow_empty=False):
    require(isinstance(values, list) and (values or allow_empty), "标识列表无效")
    require(len({identifier(v) for v in values}) == len(values), "列表标识重复")
    return values


def thresholds(obj):
    fields(obj, (), DEFAULTS)
    result = DEFAULTS.copy()
    for key, value in obj.items():
        require(not isinstance(value, bool) and isinstance(value, (D, int)), "阈值须为数字")
        n = D(value)
        limit = HUNDRED if key == "coverage_min_pct" else ONE
        require(n.is_finite() and ZERO <= n <= limit and n.as_tuple().exponent >= -6,
                "阈值越界或超过六位小数")
        result[key] = abs(n)
    require(result["gini_warn"] < result["gini_critical"], "基尼预警阈值须低于严重阈值")
    return result


def fixed(n):
    rounded = n.quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else abs(rounded), "f")


def macro_mean(terms, query_count):
    # Group integer counts by divisor, then combine them without rounding 1/rank.
    total = sum((Fraction(n, d) for d, n in terms.items()), Fraction())
    # All scores are nonnegative. Keep the seventh digit exactly for fixed()'s
    # six-place HALF_UP, even when the mean is arbitrarily close to a tie.
    scaled = D(total.numerator * 10**7) // D(total.denominator * query_count)
    return scaled.scaleb(-7)


def accumulate_query(ranking, labels, k, attrs, discounts, terms):
    head = ranking[:k]
    positives = sum(g > 0 for g in labels.values())
    hits = 0
    dcg = ZERO
    for rank, item in enumerate(ranking, 1):
        if rank > k and hits:
            break
        grade = labels.get(item, 0)
        if not grade:
            continue
        if not hits:
            terms["mrr"][rank] += 1
        if rank > k:
            break
        hits += 1
        terms["map_at_k"][rank * min(positives, k)] += hits
        dcg += (D(2) ** grade - ONE) * discounts[rank]
    if hits:
        terms["recall_at_k"][positives] += hits
        ideal = sum(((D(2) ** g - ONE) * discounts[i]
                     for i, g in enumerate(sorted(labels.values(), reverse=True)[:k], 1)), ZERO)
        numerator, divisor = (dcg / ideal).as_integer_ratio()
        terms["ndcg_at_k"][divisor] += numerator
    pairs = len(head) * (len(head) - 1) // 2
    for a, b in combinations(head, 2):
        left, right = attrs[a], attrs[b]
        terms["ild"][pairs * len(left | right)] += len(left ^ right)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, ("k", "catalog", "queries"), ("thresholds",))
    k = data["k"]
    require(type(k) is int and k > 0, "k 须为正整数")
    limits = thresholds(data.get("thresholds", {}))
    for key in ("catalog", "queries"):
        require(isinstance(data[key], list) and data[key], key + " 须为非空数组")
    attrs, new = {}, set()
    for item in data["catalog"]:
        fields(item, ("id", "attributes", "is_new"))
        name = identifier(item["id"])
        require(name not in attrs, "目录 ID 重复")
        attrs[name] = set(ids(item["attributes"]))
        require(type(item["is_new"]) is bool, "is_new 须为布尔值")
        if item["is_new"]:
            new.add(name)

    seen, counts = set(), Counter()
    terms = {key: Counter() for key in ("map_at_k", "ndcg_at_k", "mrr", "recall_at_k", "ild")}
    discounts = {}
    log_two = D(2).ln()
    for query in data["queries"]:
        fields(query, ("id", "ranking", "labels"))
        name = identifier(query["id"])
        require(name not in seen, "查询 ID 重复")
        seen.add(name)
        ranking, labels = ids(query["ranking"], True), query["labels"]
        require(isinstance(labels, dict) and labels.keys() <= attrs.keys()
                and all(x in attrs for x in ranking), "排序或标签引用目录外物品，或标签格式错误")
        require(all(type(g) is int and 0 <= g <= 3 for g in labels.values()), "等级须为 0 至 3 的整数")
        for rank in range(len(discounts) + 1, min(k, max(len(ranking), len(labels))) + 1):
            discounts[rank] = log_two / D(rank + 1).ln()
        accumulate_query(ranking, labels, k, attrs, discounts, terms)
        counts.update(ranking[:k])

    metrics = {key: macro_mean(values, len(seen)) for key, values in terms.items()}
    freq = sorted(D(v) for v in counts.values())
    n, impressions, catalog_size = D(len(freq)), sum(freq, ZERO), D(len(attrs))
    numerator = sum(((D(2) * D(i) - n - ONE) * f for i, f in enumerate(freq, 1)), ZERO)
    denominator = n * impressions
    top = int((n / HUNDRED).to_integral_value(rounding=ROUND_CEILING))
    new_count = sum((D(counts[x]) for x in new), ZERO)
    metrics.update(coverage_pct=n * HUNDRED / catalog_size,
                   new_exposure_pct=new_count * HUNDRED / impressions if impressions else ZERO,
                   gini=numerator / denominator if denominator else ZERO,
                   top_1_pct_share=sum(freq[-top:], ZERO) * HUNDRED / impressions if impressions else ZERO)
    alerts = []
    # Cross multiplication keeps strict comparisons independent of display rounding.
    if numerator > limits["gini_warn"] * denominator:
        severe = numerator > limits["gini_critical"] * denominator
        alerts.append(dict(level="CRITICAL" if severe else "WARN", code="GINI_HIGH",
                           message="曝光集中度超过拟议阈值"))
    if not impressions or n * HUNDRED < limits["coverage_min_pct"] * catalog_size:
        alerts.append(dict(level="CRITICAL" if not impressions else "WARN", code="CATALOG_STARVATION",
                           message="无曝光" if not impressions else "目录覆盖率低于拟议下限"))
    return dict(policy=POLICY, disclaimer=NOTICE, k=k, query_count=len(seen), catalog_size=len(attrs),
                impressions=int(impressions), unique_items=len(freq), top_item_count=top,
                thresholds={key: fixed(v) for key, v in limits.items()},
                metrics={key: fixed(v) for key, v in metrics.items()}, alerts=alerts)


def build_demo_data():
    return dict(k=2, catalog=[dict(id=f"I{i}", attributes=[f"T{i % 3}"], is_new=i >= 3)
                              for i in range(30)],
                queries=[dict(id=f"Q{i}", ranking=["I0"] + ([f"I{i}"] if i <= 4 else []),
                              labels={"I0": 2, f"I{i}": 3}) for i in range(1, 21)])


def render_markdown(r):
    t = r["thresholds"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"K = {r['k']}，共 {r['query_count']} 个查询，{r['impressions']} 次曝光，"
             f"覆盖 {r['unique_items']} / {r['catalog_size']} 个物品，头部取 {r['top_item_count']} 个。",
             "", "|指标|结果|", "|---|---:|"]
    for key, title in LABELS.items():
        unit = "%" if "pct" in key else ""
        lines.append(f"|{title}|{r['metrics'][key]}{unit}|")
    lines += ["", "## 风险提示", "", f"阈值为{r['policy']}。基尼预警线 {t['gini_warn']}，"
              f"严重线 {t['gini_critical']}，覆盖率下限 {t['coverage_min_pct']}%。", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 含重复字段")
    return obj


def invalid_constant(_):
    raise ValueError("JSON 含非有限数")


def parse_decimal(token):
    require("e" not in token.lower(), "JSON 数字不接受科学计数法")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_decimal,
            parse_constant=invalid_constant, object_pairs_hook=unique_object)
        report = calculate(data)
        output = json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(output)
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
