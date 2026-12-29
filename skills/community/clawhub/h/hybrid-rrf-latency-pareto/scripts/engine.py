#!/usr/bin/env python3
"""离线混合检索融合评测。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from functools import cmp_to_key
from math import lcm
from pathlib import Path

TITLE = "混合检索（BM25 + 稠密向量）RRF 融合权重网格寻优与延迟-召回帕累托前沿评测器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线评测辅助工具，不构成最终审计或上线结论。"
ZERO, ONE = D(0), D(1)
BASES = ("sparse", "dense")
METRIC_PLACES = 12


def plain(x):
    if not x:
        return "0"
    s = format(x, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def metric(x):
    return plain(x.quantize(ONE.scaleb(-METRIC_PLACES), rounding=ROUND_HALF_UP))


def ratio_metric(units, total):
    # 整数计数先精确放大，Decimal 整除向零截断。保留第 13 位即可判定 HALF_UP，
    # 即使分母很大或召回差为负，也不会先把中点附近的值舍入到中点。
    places = METRIC_PLACES + 1
    digits = D(units * 10**places) // D(total)
    return metric(digits.scaleb(-places))


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(x, name, high=D("1000000000")):
    if isinstance(x, bool) or not isinstance(x, (str, int, D)):
        raise ValueError(f"{name} 必须为十进制数")
    if isinstance(x, str) and not re.fullmatch(r"-?[0-9]{1,10}(?:[.][0-9]{1,9})?", x):
        raise ValueError(f"{name} 十进制格式错误")
    n = D(x)
    if not n.is_finite() or not ZERO <= n <= high or n.as_tuple().exponent < -9:
        raise ValueError(f"{name} 越界或超过九位小数")
    return n or ZERO


def integer(x):
    if type(x) is not int or not 1 <= x <= 10000:
        raise ValueError("top_k 与 RRF k 须为 1 至 10000 的整数")
    return x


def array(xs, limit=1000):
    if not isinstance(xs, list) or not 1 <= len(xs) <= limit:
        raise ValueError(f"数组长度须在 1 至 {limit} 之间")
    return xs


def identifier(x, seen):
    if not isinstance(x, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", x) or x in seen:
        raise ValueError("标识不合法或重复")
    return x


def channel(items):
    scores = {}
    for item in array(items):
        fields(item, "id score")
        doc = identifier(item["id"], scores)
        score = number(item["score"], "score")
        if scores and score > previous:
            raise ValueError("分数须降序排列")
        scores[doc] = previous = score
    low = previous
    span = next(iter(scores.values())) - low
    # 归一化分子与公共分母，常量列表中的命中文档按 1 处理。
    normalized = {doc: value - low if span else ONE for doc, value in scores.items()}
    ranks = {doc: D(i) for i, doc in enumerate(scores, 1)}
    return ranks, normalized, span or ONE


def configurations(data):
    def grid(key, default, parse):
        values = [parse(v) for v in array(data.get(key, default), 20)]
        if len(set(values)) != len(values):
            raise ValueError(f"{key} 重复网格点")
        return sorted(values)

    ks = grid("rrf_k", [20, 40, 60, 100], integer)
    weights = grid("dense_weights", ["0.5"], lambda x: number(x, "dense_weights", ONE))
    if ZERO in weights or ONE in weights:
        raise ValueError("RRF 稠密权重须在开区间 (0,1)")
    alphas = grid("alphas", [D(i) / 10 for i in range(11)], lambda x: number(x, "alphas", ONE))
    configs = [(name, None, None) for name in BASES]
    configs.extend((f"rrf/{k}/{plain(w)}", k, w) for k in ks for w in weights)
    configs.extend((f"linear/{plain(a)}", None, a) for a in alphas)
    return configs


def ranking(sparse, dense, k, weight):
    sr, sn, sd = sparse
    dr, dn, dd = dense
    docs = sr.keys() | dr.keys()
    if k is None:
        # 所有候选共享分母 sd * dd。
        def linear(doc):
            return (ONE - weight) * sn.get(doc, ZERO) * dd + weight * dn.get(doc, ZERO) * sd
        return sorted(docs, key=lambda doc: (-linear(doc), doc))

    # RRF 两项通分后交叉比较，避免循环小数截断破坏同分。
    ratios = {}
    for doc in docs:
        a = k + sr[doc] if doc in sr else ONE
        b = k + dr[doc] if doc in dr else ONE
        left = (ONE - weight) * b if doc in sr else ZERO
        right = weight * a if doc in dr else ZERO
        ratios[doc] = left + right, a * b

    def compare(x, y):
        a, b = ratios[x]
        c, d = ratios[y]
        return (c * b - a * d) or ((x > y) - (x < y))

    return sorted(docs, key=cmp_to_key(compare))


def p95(samples):
    return sorted(samples)[int((D(len(samples)) * D("0.95")).to_integral_value(rounding="ROUND_CEILING")) - 1]


def sign_test(hits, baseline, comparisons):
    wins = sum(x > y for x, y in zip(hits, baseline))
    losses = sum(x < y for x, y in zip(hits, baseline))
    n = wins + losses
    # P(X >= wins) = P(X <= losses)。分母为 2**n，校正概率最多 n 位小数，完整输出。
    with localcontext() as ctx:
        ctx.prec = n + 32
        term = tail = ONE
        for j in range(1, losses + 1):
            term = term * (n - j + 1) / j
            tail += term
        adjusted = min(ONE, tail * comparisons / (D(2) ** n))
    return dict(wins=wins, losses=losses, ties=len(hits) - n, adjusted_p=plain(adjusted))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return evaluate(data)


def evaluate(data):
    fields(data, "top_k sla_ms queries", "rrf_k dense_weights alphas significance")
    cutoff = integer(data["top_k"])
    sla = number(data["sla_ms"], "sla_ms")
    sig = number(data.get("significance", "0.05"), "significance", ONE)
    if not ZERO < sig < ONE:
        raise ValueError("significance 须在开区间 (0,1)")
    configs = configurations(data)
    queries = array(data["queries"])
    seen, prepared = set(), []
    discounts = []
    ln2 = D(2).ln()
    for q in queries:
        fields(q, "id relevant sparse dense sparse_ms dense_ms hybrid_ms", "rerank_ms")
        seen.add(identifier(q["id"], seen))
        labels = set()
        for doc in array(q["relevant"]):
            labels.add(identifier(doc, labels))
        times = {key: number(q[key + "_ms"], key + "_ms") for key in (*BASES, "hybrid")}
        rerank = number(q.get("rerank_ms", 0), "rerank_ms")
        times = {key: value + rerank for key, value in times.items()}
        while len(discounts) < min(cutoff, len(labels)):
            discounts.append(ln2 / D(len(discounts) + 2).ln())
        ideal = sum(discounts[:min(cutoff, len(labels))], ZERO)
        prepared.append((labels, channel(q["sparse"]), channel(q["dense"]), times, ideal))

    # 用最小公倍数通分，召回、差值和支配比较均基于精确的整数计数。
    count = len(queries)
    scale = lcm(*(len(q[0]) for q in prepared))
    units = [scale // len(q[0]) for q in prepared]
    denominator = scale * count
    comparisons = 2 * sum(w is not None and ZERO < w < ONE for _, _, w in configs)
    rows, baselines = [], {}
    for name, k, w in configs:
        path = name if w is None else "sparse" if w == ZERO else "dense" if w == ONE else "hybrid"
        hits, samples, first_hits = [], [], []
        ndcg = ZERO
        for labels, sparse, dense, times, ideal in prepared:
            if path == "hybrid":
                order = ranking(sparse, dense, k, w)
            else:
                order = list((sparse if path == "sparse" else dense)[0])
            positions = [i for i, doc in enumerate(order, 1) if doc in labels]
            if positions:
                first_hits.append(positions[0])
            top = [i for i in positions if i <= cutoff]
            hits.append(len(top))
            while top and len(discounts) < top[-1]:
                discounts.append(ln2 / D(len(discounts) + 2).ln())
            ndcg += sum((discounts[i - 1] for i in top), ZERO) / ideal
            samples.append(times[path])
        recall = sum(unit * hit for unit, hit in zip(units, hits))
        # 未命中仍计入查询总数；全未命中时 lcm() 为 1。
        rank_scale = lcm(*first_hits)
        rank_units = sum(rank_scale // rank for rank in first_hits)
        mrr = ratio_metric(rank_units, rank_scale * count)
        latency = p95(samples)
        tests = {}
        if name in BASES:
            baselines[name] = hits, recall
        if path == "hybrid":
            for base, (other, total) in baselines.items():
                test = sign_test(hits, other, comparisons)
                test["delta_recall"] = ratio_metric(recall - total, denominator)
                tests[base] = test
        gain = all(D(t["adjusted_p"]) <= sig and recall > baselines[base][1]
                   for base, t in tests.items()) if tests else None
        rows.append(dict(id=name, recall=recall, mrr=mrr,
                         ndcg=metric(ndcg / count), p95_ms=latency,
                         status="CRITICAL" if latency > sla else "OK",
                         tests=tests, beats_both=gain))

    frontier = []
    for row in rows:
        if not any(other["recall"] >= row["recall"] and other["p95_ms"] <= row["p95_ms"]
                   and (other["recall"] > row["recall"] or other["p95_ms"] < row["p95_ms"])
                   for other in rows):
            frontier.append(row["id"])
    for row in rows:
        row["recall"] = ratio_metric(row["recall"], denominator)
        row["p95_ms"] = plain(row["p95_ms"])
    return dict(policy=POLICY, disclaimer=NOTICE, top_k=cutoff, query_count=len(queries),
                sla_ms=plain(sla), significance=plain(sig), comparisons=comparisons,
                configs=rows, frontier=frontier)


def build_demo_data():
    def docs(*ids):
        return [dict(id=doc, score=score) for doc, score in zip(ids, (10, 9, 1))]
    return dict(top_k=1, sla_ms=50, rrf_k=[20], dense_weights=["0.02", "0.5"],
                alphas=[0, "0.5", 1], queries=[
                    dict(id=f"Q{i}", relevant=["R"], sparse=docs("A", "R", "B"),
                         dense=docs("C", "R", "D"), sparse_ms=15, dense_ms=45,
                         hybrid_ms=46, rerank_ms=5) for i in range(8)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"查询数 {r['query_count']}，K={r['top_k']}。{POLICY}：P95 上限 {r['sla_ms']} ms，"
             f"显著性水平 {r['significance']}，共 {r['comparisons']} 次比较。", "",
             "## 评测与延迟预警", "", "|配置|Recall@K|MRR|NDCG@K|P95 ms|SLA|显著胜双基线|",
             "|---|---:|---:|---:|---:|---|---|"]
    for c in r["configs"]:
        result = {None: "不适用", True: "是", False: "证据不足"}[c["beats_both"]]
        lines.append(f"|{c['id']}|{c['recall']}|{c['mrr']}|{c['ndcg']}|{c['p95_ms']}|{c['status']}|{result}|")
    lines += ["", "## 延迟与召回前沿（含超限项）", "", "、".join(r["frontier"]),
              "", "## 单侧配对符号检验", "", "|配置|基线|胜/负/平|召回差|校正 p|", "|---|---|---|---:|---:|"]
    for c in r["configs"]:
        for base, t in c["tests"].items():
            lines.append(f"|{c['id']}|{base}|{t['wins']}/{t['losses']}/{t['ties']}|"
                         f"{t['delta_recall']}|{t['adjusted_p']}|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def reject_constant(_):
    raise ValueError("非法数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=lambda s: number(s, "JSON"),
            parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(c["status"] == "CRITICAL" for c in report["configs"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
