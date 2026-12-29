#!/usr/bin/env python3
"""离线复核评测集重叠、采样通过率和配对差异。"""
import argparse
import hashlib
import json
import random
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from math import comb
from pathlib import Path

TITLE = "大模型评测集基准污染（N-gram 重叠）检测、无偏 pass@k 与置信区间精确核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论。重叠不证明训练泄漏，统计显著不证明因果。"
Z = D("1.959963984540054")
CUTOFF = D("3.841458820" "694124")


def fixed(x):
    x = x.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    return format(x, "f").rstrip("0").rstrip(".") if x else "0"


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required}，可选 {optional or '无'}")


def integer(x, name, low, high):
    if type(x) is not int or not low <= x <= high:
        raise ValueError(f"{name} 须为 {low} 至 {high} 的整数")
    return x


def unit(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, str, D)) or not re.fullmatch(
            r"-?[01](?:\.[0-9]{1,12})?", str(x) if not isinstance(x, D) else format(x, "f")):
        raise ValueError(f"{name} 须为普通小数，最多 12 位小数")
    value = D(x)
    if not 0 <= value <= 1:
        raise ValueError(f"{name} 超出 [0,1]")
    return value or D(0)


def normalize(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 20000:
        raise ValueError("文本须为非空字符串，最多 20000 字符")
    text.encode("utf-8")
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def grams(text, mode, size):
    tokens = text if mode == "char" else text.split()
    return {tokens[i:i+size] if mode == "char" else tuple(tokens[i:i+size])
            for i in range(len(tokens) - size + 1)}


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).digest()


def pass_k(n, c, k):
    if n < k:
        return None
    total = comb(n, k)
    # 先做整数差，避免接近零时的消减误差。
    return D(total - comb(n-c, k)) / D(total)


def accuracy(hits, count):
    n = D(count)
    p = D(hits) / n
    square = Z * Z
    center = hits + square / 2
    radius = Z * (hits * (1-p) + square / 4).sqrt()
    return dict(correct=hits, accuracy=fixed(p),
                wilson95=[fixed(max(D(0), (center-radius)/(n+square))),
                          fixed(min(D(1), (center+radius)/(n+square)))])


def bootstrap(deltas, seed, rounds):
    rng = random.Random(seed)
    n = len(deltas)
    totals = sorted(sum((deltas[rng.randrange(n)] for _ in range(n)), D(0))
                    for _ in range(rounds))

    def percentile(q):
        pos = D(q) * (rounds-1)
        i = int(pos)
        value = totals[i] + (pos-i) * (totals[i+1]-totals[i])
        return value / n

    return percentile("0.025"), percentile("0.975")


def paired(rows, seed, rounds):
    a = b = only_a = only_b = 0
    deltas = []
    custom = "score_a" in rows[0]
    for row in rows:
        x = integer(row["a"], "a", 0, 1)
        y = integer(row["b"], "b", 0, 1)
        a += x
        b += y
        only_a += x * (1-y)
        only_b += y * (1-x)
        if ("score_a" in row) != custom or ("score_b" in row) != custom:
            raise ValueError("所有题须统一提供或省略两列分数")
        deltas.append(unit(row.get("score_b", y), "score_b") -
                      unit(row.get("score_a", x), "score_a"))
    n = len(rows)
    discord = only_a + only_b
    chi = D(max(0, abs(only_b-only_a)-1)) ** 2 / discord if discord else D(0)
    lo, hi = bootstrap(deltas, seed, rounds)
    return dict(count=n, model_a=accuracy(a, n), model_b=accuracy(b, n),
                score_source="scores" if custom else "binary",
                mean_delta=fixed(sum(deltas, D(0))/n),
                bootstrap95=[fixed(lo), fixed(hi)], positive_ci=lo > 0,
                mcnemar=dict(a_only=only_a, b_only=only_b, chi2=fixed(chi),
                             significant=chi > CUTOFF, b_gain=chi > CUTOFF and b > a))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "tasks corpus k", "mode gram threshold seed rounds claim_b_accuracy_gain")
    rows, corpus = data["tasks"], data["corpus"]
    for items in (rows, corpus):
        if not isinstance(items, list) or not 1 <= len(items) <= 5000:
            raise ValueError("tasks 和 corpus 各须有 1 至 5000 条")
    mode = data.get("mode", "char")
    claim = data.get("claim_b_accuracy_gain", False)
    if mode not in ("char", "word") or type(claim) is not bool:
        raise ValueError("mode 须为 char 或 word，增益声明须为布尔值")
    size = integer(data.get("gram", 8), "gram", 1, 64)
    k = integer(data["k"], "k", 1, 10000)
    seed = integer(data.get("seed", 42), "seed", 0, 999999999)
    rounds = integer(data.get("rounds", 2000), "rounds", 100, 10000)
    threshold = unit(data.get("threshold", "0.05"), "threshold")
    if not threshold or rounds * len(rows) > 10000000:
        raise ValueError("阈值须大于零，重采样总抽取数不得超过一千万")
    seen, prompts = set(), []
    for row in rows:
        fields(row, "id prompt n c a b", "score_a score_b")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", key):
            raise ValueError("题号格式无效")
        if key in seen:
            raise ValueError("重复题号")
        seen.add(key)
        n = integer(row["n"], "n", 1, 10000)
        integer(row["c"], "c", 0, n)
        prompts.append(normalize(row["prompt"]))
    refs = [normalize(t) for t in corpus]
    if sum(map(len, prompts + refs)) > 500000:
        raise ValueError("规范化文本合计超过 500000 字符")
    hashes, index = set(), set()
    for ref in refs:
        hashes.add(digest(ref))
        index.update(grams(ref, mode, size))

    results, alerts, estimates = [], [], []

    def alert(level, code, key=None):
        alerts.append(dict(level=level, code=code, id=key))

    for row, prompt in zip(rows, prompts):
        key, n, c = row["id"], row["n"], row["c"]
        value = pass_k(n, c, k)
        if value is None:
            alert("WARNING", "N_LT_K", key)
        else:
            estimates.append(value)
        tokens = grams(prompt, mode, size)
        hits, total = len(tokens & index), len(tokens)
        duplicate = digest(prompt) in hashes
        if duplicate:
            alert("CRITICAL", "EXACT_DUPLICATE", key)
        elif not total:
            alert("WARNING", "SHORT_PROMPT", key)
        elif hits >= threshold * total:
            alert("CRITICAL", "OVERLAP", key)
        results.append(dict(id=key, n=n, c=c, pass_at_k=None if value is None else fixed(value),
                            matched=hits, grams=total, overlap=fixed(D(hits)/total) if total else None,
                            duplicate=duplicate))

    comparison = paired(rows, seed, rounds)
    test = comparison["mcnemar"]
    if test["a_only"] + test["b_only"] < 25:
        alert("WARNING", "SPARSE_DISCORDANCE")
    if claim and not test["b_gain"]:
        alert("CRITICAL", "UNSUPPORTED_GAIN")
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                config=dict(k=k, mode=mode, gram=size, threshold=fixed(threshold),
                            seed=seed, rounds=rounds, claim_b_accuracy_gain=claim,
                            chi2_cutoff=format(CUTOFF, "f"), sparse_below=25),
                tasks=results, eligible=len(estimates),
                mean_pass_at_k=fixed(sum(estimates, D(0))/len(estimates)) if estimates else None,
                comparison=comparison, alerts=alerts)


MESSAGES = {
    "N_LT_K": "样本数小于 k，跳过该题通过率。",
    "SHORT_PROMPT": "题面过短，无法计算重叠率。",
    "EXACT_DUPLICATE": "规范化全文与语料重复。",
    "OVERLAP": "重叠率达到拟议阈值。",
    "SPARSE_DISCORDANCE": "不一致对少于 25，卡方近似须谨慎解读。",
    "UNSUPPORTED_GAIN": "配对检验未支持所声明的 B 正确率显著提升。",
}


def render_markdown(r):
    cfg, comp = r["config"], r["comparison"]
    test = comp["mcnemar"]

    def show(x):
        return "不可估计" if x is None else x

    lines = [f"# {TITLE}", "", NOTICE, "", f"规则为{POLICY}。{cfg['mode']} {cfg['gram']}-gram，"
             f"重叠率阈值 ≥ {cfg['threshold']}，卡方临界值 {cfg['chi2_cutoff']}。",
             "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['id'] or '整体'} {a['code']} {MESSAGES[a['code']]}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 通过率与语料重叠", "",
              f"pass@{cfg['k']} 均值 {show(r['mean_pass_at_k'])}，有效题数 {r['eligible']}/{comp['count']}。",
              "", "|题号|n|c|pass@k|命中/总数|重叠率|全文重复|", "|---|---:|---:|---:|---:|---:|---|"]
    for t in r["tasks"]:
        lines.append(f"|{t['id']}|{t['n']}|{t['c']}|{show(t['pass_at_k'])}|{t['matched']}/{t['grams']}|"
                     f"{show(t['overlap'])}|{'是' if t['duplicate'] else '否'}|")
    lines += ["", "## 配对比较", ""]
    for key in ("a", "b"):
        m = comp["model_" + key]
        lines.append(f"- {key.upper()} 答对 {m['correct']} 题，正确率 {m['accuracy']}，"
                     f"Wilson 95% 区间 [{', '.join(m['wilson95'])}]。")
    lines += [f"- B−A 平均分差 {comp['mean_delta']}（{comp['score_source']}），"
              f"Bootstrap 95% 区间 [{', '.join(comp['bootstrap95'])}]，"
              f"种子 {cfg['seed']}，重采样 {cfg['rounds']} 次。",
              f"- McNemar 仅 A 正确 {test['a_only']}，仅 B 正确 {test['b_only']}，"
              f"χ² = {test['chi2']}，{'显著' if test['significant'] else '未达显著'}。"
              f"{'支持' if test['b_gain'] else '未支持'} B 正确率显著提升。"]
    return "\n".join(lines)


def build_demo_data():
    return dict(k=2, corpus=["返回序列中最小的正整数", "计算给定数组的元素总和"],
                tasks=[dict(id="T1", prompt="返回序列中最小的正整数", n=5, c=2, a=0, b=1),
                       dict(id="T2", prompt="推导两个集合交集的大小", n=4, c=0, a=1, b=1),
                       dict(id="T3", prompt="计算给定数组的元素均值", n=1, c=1, a=1, b=0)])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def decimal_literal(token):
    if not re.fullmatch(r"-?[0-9]+\.[0-9]{1,12}", token):
        raise ValueError("请使用普通有限小数，最多 12 位小数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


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
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_literal,
            parse_constant=decimal_literal, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException, OverflowError):
        print("[ERROR] 无法读取文件或解析输入", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
