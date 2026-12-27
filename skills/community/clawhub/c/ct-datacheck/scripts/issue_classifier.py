#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""issue_classifier.py — 质控问题文本二级指标分类（RBQM 分级分类辅助脚本）。

B 档·本地·零联网。定位（对齐 quality_issue_classification_pipeline.md）：
  - 本脚本是**确定性关键词分类器**，不是本地训练模型。论文中「Bert encode-only
    最优」是选型参考，本技能零依赖约束下不做训练、不引入推理库。
  - 分类结果为**候选**（finding_class=gap），须人工复核；每条带命中关键词与
    review.status=PENDING，落盘为 CSV，供人工裁决后闭环。
  - 若用户自备本地/云端 LLM，可自行接 `--emit-prompt` 导出的提示词在合规环境
    推理；本脚本**不发起任何联网调用**，不替用户决定数据是否出域。

输入：机构质控问题文本 CSV（至少含 issue_id/text 两列，列名可配置）
输出：<out>/issue_classification.csv
  issue_id, text, level1, level2_hint, matched_keywords, confidence,
  finding_class, review.status, review.reviewer, review.decidedAt, note

用法：
  python issue_classifier.py --input issues.csv --out out/qc
  python issue_classifier.py --input issues.csv --emit-prompt out/prompt.md
"""
import argparse
import csv
import json
import os
import sys
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
TAXONOMY_PATH = os.path.join(HERE, "..", "references", "issue_classification_taxonomy.json")


def load_taxonomy(path=None):
    p = path or TAXONOMY_PATH
    with open(p, encoding="utf-8") as f:
        doc = json.load(f)
    cats = doc.get("categories", [])
    if not cats:
        raise ValueError("分类表 categories 为空")
    return cats


def classify_text(text, categories):
    """确定性关键词匹配。返回 (level1, level2_hint, matched, confidence)。

    置信度 = 命中关键词数 / 该类别关键词总数，仅反映**关键词覆盖度**，
    不是分类准确率（论文 §「分数纪律」：不得作验收阈值）。
    """
    s = str(text or "")
    best = None
    for c in categories:
        kws = c.get("keywords", [])
        hits = [k for k in kws if k.lower() in s.lower()]
        if not hits:
            continue
        conf = len(hits) / max(1, len(kws))
        if best is None or conf > best[3]:
            best = (c["level1"], c.get("level2_hint", ""), ";".join(hits), conf)
    if best is None:
        return ("other", "未分类（无关键词命中）", "", 0.0)
    return best


def classify_csv(input_path, categories, id_col="issue_id", text_col="text"):
    with open(input_path, encoding="utf-8-sig", newline="") as f:
        rdr = csv.DictReader(f)
        rows = list(rdr)
    out = []
    for i, r in enumerate(rows, start=1):
        iid = r.get(id_col) or f"ROW-{i:04d}"
        text = r.get(text_col, "")
        l1, l2, hits, conf = classify_text(text, categories)
        out.append({
            "issue_id": iid,
            "text": text,
            "level1": l1,
            "level2_hint": l2,
            "matched_keywords": hits,
            "confidence": f"{conf:.4f}",
            "finding_class": "gap",  # 启发式候选，非确定性判定
            "review.status": "PENDING",
            "review.reviewer": "",
            "review.decidedAt": "",
            "note": "confidence 为关键词覆盖度，非准确率；须人工复核",
        })
    return out


def emit_prompt(path, categories):
    """导出提示词供用户在合规环境自备 LLM 推理（本脚本不联网）。"""
    lines = [
        "# 质控问题二级指标分类提示词", "",
        "你是临床试验质控专家。请把每条问题文本归入下列一级指标之一，"
        "并给出二级指标建议。仅输出 JSON 数组，字段：issue_id, level1, level2, reason。", "",
        "## 一级指标与二级提示",
    ]
    for c in categories:
        lines.append(f"- {c['level1']}：{c.get('level2_hint','')}")
    lines += ["", "## 纪律", "- 不确定时归 other，不猜测。",
              "- 此为候选分类，须人工复核后方可作为依据。", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main(argv=None):
    ap = argparse.ArgumentParser(description="质控问题二级指标分类（B 档·本地零联网）")
    ap.add_argument("--input", required=True, help="质控问题文本 CSV")
    ap.add_argument("--out", default="out/qc", help="输出目录")
    ap.add_argument("--taxonomy", help="自定义分类表 JSON（默认 references/issue_classification_taxonomy.json）")
    ap.add_argument("--id-col", default="issue_id", help="ID 列名（默认 issue_id）")
    ap.add_argument("--text-col", default="text", help="文本列名（默认 text）")
    ap.add_argument("--emit-prompt", help="导出自备 LLM 提示词到指定路径（不联网）")
    args = ap.parse_args(argv)
    try:
        cats = load_taxonomy(args.taxonomy)
        rows = classify_csv(args.input, cats, args.id_col, args.text_col)
    except (OSError, ValueError) as e:
        sys.stderr.write(f"[issue_classifier] 失败：{e!r}\n")
        return 2

    os.makedirs(args.out, exist_ok=True)
    fields = ["issue_id", "text", "level1", "level2_hint", "matched_keywords",
              "confidence", "finding_class", "review.status", "review.reviewer",
              "review.decidedAt", "note"]
    out_csv = os.path.join(args.out, "issue_classification.csv")
    with open(out_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"[issue_classifier] 已分类 {len(rows)} 条 → {out_csv} "
          f"（未分类 {sum(1 for r in rows if r['level1']=='other')} 条，均须人工复核）")

    if args.emit_prompt:
        try:
            emit_prompt(args.emit_prompt, cats)
            print(f"[issue_classifier] 提示词已导出（不联网）：{args.emit_prompt}")
        except OSError as e:
            sys.stderr.write(f"[issue_classifier] 提示词导出失败：{e!r}\n")
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
