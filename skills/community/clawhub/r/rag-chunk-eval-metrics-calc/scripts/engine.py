#!/usr/bin/env python3
"""离线 RAG 排名与引用标注核验。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "企业 RAG 知识库检索质量（Recall@K / MRR / NDCG / 引用溯源率）确定性评测核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核验，不构成最终审计或验收结论。引用可溯源仅表示文档 ID 在册。"
ZERO, ONE = D(0), D(1)
DEFAULTS = {"recall": "0.85", "mrr": "0.70", "unsupported_rate": "0.05"}
LABELS = {"precision": "Precision@K", "recall": "Recall@K", "hit_rate": "HitRate@K",
          "mrr": "MRR", "ndcg": "NDCG@K", "unsupported_rate": "无支撑率",
          "broken_rate": "引用失效率", "trace_rate": "引用溯源率",
          "duplicate_rate": "重复块率@K"}
LOWER = {"unsupported_rate", "broken_rate", "duplicate_rate"}


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required or '无'}，可选 {optional or '无'}")


def array(value, name, allow_empty=False):
    if not isinstance(value, list) or (not allow_empty and not value):
        raise ValueError(f"{name} 数组无效")
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise ValueError("ID 格式无效")
    return value


def unique_ids(values, name):
    ids = {identifier(v) for v in array(values, name)}
    if len(ids) != len(values):
        raise ValueError(f"{name} 存在重复 ID")
    return ids


def threshold(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("阈值类型无效")
    if isinstance(value, str) and not re.fullmatch(r"-?[01](?:\.[0-9]{1,12})?", value):
        raise ValueError("阈值文本无效")
    n = D(value)
    if not n.is_finite() or not ZERO <= n <= ONE or n.as_tuple().exponent < -12:
        raise ValueError("阈值须在 0 至 1，最多 12 位小数")
    return n or ZERO


def fixed(n):
    return format(n or ZERO, "f")


def audit_claims(claims, docs):
    unsupported, missing, unknown = [], [], []
    for index, claim in enumerate(array(claims, "claims"), 1):
        fields(claim, "supported", "doc_id")
        if type(claim["supported"]) is not bool:
            raise ValueError("supported 必须为布尔值")
        if not claim["supported"]:
            unsupported.append(index)
        doc = claim.get("doc_id")
        if doc is None or doc == "":
            missing.append(index)
        elif identifier(doc) not in docs:
            unknown.append(index)
    return dict(unsupported=unsupported, missing=missing, unknown=unknown)


def evaluate(row, docs, k, discount):
    relevant = unique_ids(row["relevant"], "relevant")
    ranked = array(row["retrieved"], "retrieved", allow_empty=True)
    seen, duplicates = set(), []
    rr = dcg = hits = ZERO
    for rank, chunk in enumerate(ranked, 1):
        identifier(chunk)
        if not rr and chunk in relevant:
            rr = ONE / D(rank)
        if rank > k:
            continue
        if chunk in seen:
            duplicates.append(rank)
        elif chunk in relevant:
            hits += ONE
            dcg += discount(rank)
        seen.add(chunk)
    ideal = sum((discount(i) for i in range(1, min(k, len(relevant)) + 1)), ZERO)
    issues = audit_claims(row["claims"], docs)
    counts = dict(claims=D(len(row["claims"])), unsupported=D(len(issues["unsupported"])),
                  broken=D(len(issues["missing"])) + D(len(issues["unknown"])),
                  slots=D(min(k, len(ranked))), duplicates=D(len(duplicates)))
    scores = dict(precision=hits / D(k), recall=hits / D(len(relevant)),
                  hit_rate=ONE if hits else ZERO, mrr=rr, ndcg=dcg / ideal)
    return dict(id=row["id"], scores=scores, counts=counts, missed=sorted(relevant - seen),
                duplicate_ranks=duplicates, **issues)


def rates(c):
    return dict(unsupported_rate=c["unsupported"] / c["claims"],
                broken_rate=c["broken"] / c["claims"],
                trace_rate=(c["claims"] - c["broken"]) / c["claims"],
                duplicate_rate=c["duplicates"] / c["slots"] if c["slots"] else ZERO)


def classify(result, limits):
    scores = result["scores"]
    scores.update(rates(result["counts"]))
    # 留出保护位，避免循环小数求和的尾差改变等号判定。
    for key, value in scores.items():
        scores[key] = value.quantize(D("1e-30"), rounding=ROUND_HALF_UP).normalize()
    result["failed"] = [key for key, limit in limits.items()
                        if (scores[key] > limit if key in LOWER else scores[key] < limit)]
    result["scores"] = {key: fixed(value) for key, value in scores.items()}
    result["counts"] = {key: int(value) for key, value in result["counts"].items()}


def calculate(data):
    fields(data, "doc_ids queries", "k thresholds")
    k = data.get("k", 5)
    if type(k) is not int or not 1 <= k <= 10000:
        raise ValueError("k 须为 1 至 10000 的整数")
    docs = unique_ids(data["doc_ids"], "doc_ids")
    overrides = data.get("thresholds", {})
    fields(overrides, "", " ".join(LABELS))
    with localcontext(Context(prec=50, rounding=ROUND_HALF_UP)):
        params = {**DEFAULTS, **overrides}
        limits = {key: threshold(params[key]) for key in LABELS if key in params}
        log_two = D(2).ln()
        discounts = {}

        def discount(rank):
            if rank not in discounts:
                discounts[rank] = ONE / ((D(rank) + ONE).ln() / log_two)
            return discounts[rank]

        rows, ids = [], set()
        for row in array(data["queries"], "queries"):
            fields(row, "id relevant retrieved claims")
            qid = identifier(row["id"])
            if qid in ids:
                raise ValueError("查询 ID 重复")
            ids.add(qid)
            rows.append(evaluate(row, docs, k, discount))

        totals = {key: sum((r["counts"][key] for r in rows), ZERO)
                  for key in rows[0]["counts"]}
        means = {key: sum((r["scores"][key] for r in rows), ZERO) / D(len(rows))
                 for key in rows[0]["scores"]}
        summary = dict(scores=means, counts=totals)
        classify(summary, limits)
        for row in rows:
            classify(row, limits)
        warning = any(r["failed"] or r["missing"] or r["unknown"] or
                      r["unsupported"] or r["duplicate_ranks"] for r in rows)
        status = "CRITICAL" if summary["failed"] else "WARNING" if warning else "OK"
        return dict(policy=POLICY, disclaimer=NOTICE, k=k, status=status,
                    thresholds={key: fixed(n) for key, n in limits.items()},
                    summary=summary, queries=rows)


def build_demo_data():
    return dict(doc_ids=["guide", "manual"], queries=[
        dict(id="Q1", relevant=["A"], retrieved=["A", "B"],
             claims=[dict(supported=True, doc_id="guide")]),
        dict(id="Q2", relevant=["B", "C"], retrieved=["A", "A", "B"],
             claims=[dict(supported=False), dict(supported=True, doc_id="old")])])


def render_markdown(report):
    summary = report["summary"]
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"## 整批结果 {report['status']}（K={report['k']}）", "",
             f"全部阈值均为{report['policy']}。", "",
             "|指标|实测|阈值|结论|", "|---|---:|---:|---|"]
    for key, label in LABELS.items():
        limit = report["thresholds"].get(key)
        rule = ("≤" if key in LOWER else "≥") + limit if limit is not None else "—"
        verdict = "未达标" if key in summary["failed"] else "通过" if limit is not None else "观察"
        lines.append(f"|{label}|{summary['scores'][key]}|{rule}|{verdict}|")
    lines += ["", "## 逐题诊断", ""]
    for row in report["queries"]:
        lines.append(f"### {row['id']}")
        lines.append("")
        lines.append("，".join(f"{LABELS[key]} {n}" for key, n in row["scores"].items()))
        lines.append("")
        lines.append("- 未达标项 " + ("、".join(LABELS[key] for key in row["failed"]) or "无"))
        for key, label in (("missed", "未召回块"), ("duplicate_ranks", "重复排名"),
                           ("unsupported", "无支撑断言序号"), ("missing", "缺引用断言序号"),
                           ("unknown", "引用未在册断言序号")):
            if row[key]:
                lines.append(f"- {label} " + "、".join(map(str, row[key])))
        lines.append("")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def invalid_constant(_):
    raise ValueError("禁止非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="整批未达标时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D,
            parse_constant=invalid_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
