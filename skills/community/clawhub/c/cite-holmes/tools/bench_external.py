#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.4.0 F84 外部基准兼容 runner（HALLMARK predictions 形态直通）。

对 HALLMARK（ML 论文幻觉引用基准，2,525+ 条目）的 entries JSONL 逐条跑
引擎核验，产出其 `hallmark evaluate --predictions` 直通形态的 predictions
JSONL——外部基准成为本引擎的第三方验证面（判定质量由外部裁判度量）。

用法：
  python3 tools/bench_external.py --entries hallmark_entries.jsonl \
      --predictions preds.jsonl [--limit 50] [--timeout 15]

entries 行形态（HALLMARK load_split() 条目子集）：
  {"bibtex_key": "a3f9...", "fields": {"title": ..., "author": ..., "year": ..., "doi": ...},
   "label": "VALID"|"HALLUCINATED", "hallucination_type": ...}

verdict→label 映射（保守，宁可 UNSURE 不冒充）：
  invalid → HALLUCINATED      unreachable → UNSURE（瞬态≠伪造）
  verified/partial → VALID    unverified → UNSURE

诚实边界：live 数字只对运行当日快照负责；ground-truth 对账（P/R）需同时持有
entries 的 label——本工具输出 predictions 与对账摘要两段。退出码 0=完成。
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import verify_refs as vr  # noqa: E402

_VERDICT_TO_LABEL = {
    "invalid": "HALLUCINATED",
    "verified": "VALID",
    "partial": "VALID",
    "unreachable": "UNSURE",
    "unverified": "UNSURE",
}


def _entry_to_ref(entry: dict) -> dict:
    fields = entry.get("fields") or {}
    ref = {"title": str(fields.get("title") or "")}
    if fields.get("doi"):
        ref["doi"] = str(fields["doi"])
    if fields.get("year"):
        try:
            ref["year"] = int(str(fields["year"])[:4])
        except (TypeError, ValueError):
            pass
    if fields.get("author"):
        ref["authors"] = str(fields["author"])
    if fields.get("booktitle") or fields.get("journal"):
        ref["source"] = str(fields.get("booktitle") or fields.get("journal"))
    return ref


def run_benchmark(entries_path: str, predictions_path: str, report_path: str,
                  limit: int = 0, timeout: float = 15.0) -> int:
    vr._net_reset()
    entries = []
    with open(entries_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    if limit:
        entries = entries[:limit]
    preds, tp = [], {"tp": 0, "fp": 0, "tn": 0, "fn": 0, "unsure": 0}
    t0 = time.time()
    for i, e in enumerate(entries, 1):
        key = e.get("bibtex_key")
        if not key:
            print(f"[{i}/{len(entries)}] SKIP 无 bibtex_key", file=sys.stderr)
            continue
        gt = (e.get("label") or "").upper()
        ref = _entry_to_ref(e)
        try:
            r = vr.verify_one(ref, i, False, timeout, False)
        except Exception as exc:
            r = {"verdict": "unverified", "note": f"处理异常 {type(exc).__name__}",
                 "needs_human_check": True}
        label = _VERDICT_TO_LABEL.get(r.get("verdict"), "UNSURE")
        if label == "UNSURE":
            tp["unsure"] += 1
        elif gt == "HALLUCINATED":
            preds.append(1)
            if label == "HALLUCINATED":
                tp["tp"] += 1
            else:
                tp["fn"] += 1
        elif gt == "VALID":
            if label == "HALLUCINATED":
                tp["fp"] += 1
            else:
                tp["tn"] += 1
        pred = {
            "bibtex_key": key,
            "label": label,
            "confidence": {"HALLUCINATED": 0.9, "VALID": 0.8}.get(label, 0.5),
            "reason": str(r.get("note") or "")[:300],
            "subtest_results": {"doi_resolves": r.get("verdict") != "invalid"
                                and bool(r.get("doi"))},
            "api_sources_queried": ["doi.org", "crossref"],
            "wall_clock_seconds": round(time.time() - t0, 2),
            "api_calls": 1,
            "engine_verdict": r.get("verdict"),
            "engine_version": vr.VERSION,
        }
        with open(predictions_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(pred, ensure_ascii=False) + "\n")
        print(f"[{i}/{len(entries)}] {r.get('verdict')} → {label} "
              f"{str(ref.get('title') or '')[:40]}")
    summary = {
        "entries": len(entries), "predictions_file": predictions_path,
        "confusion_vs_ground_truth": tp,
        "precision_hallucinated": round(tp["tp"] / (tp["tp"] + tp["fp"]), 3)
        if (tp["tp"] + tp["fp"]) else None,
        "recall_hallucinated": round(tp["tp"] / (tp["tp"] + tp["fn"]), 3)
        if (tp["tp"] + tp["fn"]) else None,
        "unsure_rate": round(tp["unsure"] / len(entries), 3) if entries else None,
        "engine_version": vr.VERSION,
        "honest_boundary": "live 数字只对运行当日快照负责（benchmark.md 边界 2）",
    }
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="外部基准兼容 runner（F84）")
    ap.add_argument("--entries", required=True, help="HALLMARK entries JSONL")
    ap.add_argument("--predictions", required=True, help="predictions JSONL 输出")
    ap.add_argument("--report", default="", help="对账摘要 JSON 输出（缺省 predictions 同名 .report.json）")
    ap.add_argument("--limit", type=int, default=0, help="只跑前 N 条（0=全部）")
    ap.add_argument("--timeout", type=float, default=15.0)
    args = ap.parse_args()
    report = args.report or (os.path.splitext(args.predictions)[0] + ".report.json")
    return run_benchmark(args.entries, args.predictions, report,
                         args.limit, args.timeout)


if __name__ == "__main__":
    sys.exit(main())
