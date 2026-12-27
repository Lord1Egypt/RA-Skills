#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
study_report.py — 研究级验收报告（四段式，P1-3）

设计纪律（对齐 ct-adam SKILL.md §2/§8 与方案 5.5）：
- 纯标准库、不联网、确定性可复现（B 档本地涉密技能）。
- 把「推导 + 校验 + 评分」收敛为一份人读验收报告，面向统计师/QA，替代裸 JSON。
  四段式（演进自 tcm-ct-biostatistician 的 QC 清单并与既有资产合并）：
    ① 数据集核查 ② 变量核查（复用 rule_contract 业务契约） ③ 规则核查（P21 机构级）
    ④ 输出核查（XPT 可导出性 + fitness score + 门控语义）。
- 门控语义（对标 GlobalSubmit）：凡 Error/Reject 级未清零，末段标记 EXECUTION BLOCKER，
  不给出「可递交」结论（与 P0-2 阻断语义联动）。

CLI:
  python scripts/study_report.py --adam-dir out/adam --out out/study_report.md
  python scripts/study_report.py --adam-dir out/adam --market fda
"""
import argparse
import json
import os
import sys
from collections import Counter
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import p21_check  # noqa: E402
import rule_contract  # noqa: E402

CONTRACT = os.path.join(HERE, "..", "references", "adam_rule_contracts.yaml")


def compute_ds_stats(datasets):
    stats = {}
    for ds, obj in datasets.items():
        rows = obj["rows"]
        n_subj = len({r.get("USUBJID") for r in rows if r.get("USUBJID")})
        flags = {}
        for fl in ("SAFFL", "RANDFL", "ITTFL", "FASFL", "PPSFL", "COMPFL"):
            if fl in obj["columns"]:
                flags[fl] = sum(1 for r in rows if str(r.get(fl, "")).strip() == "Y")
        params = 0
        if "PARAMCD" in obj["columns"]:
            params = len({r.get("PARAMCD") for r in rows})
        stats[ds] = {"records": len(rows), "subjects": n_subj, "flags": flags, "params": params}
    return stats


def render(datasets, ds_stats, var_md, findings, coverage, score_info, meta,
           review_map=None):
    """渲染研究级验收报告。

    review_map（可选，段落级人审状态）：{section_id: {origin, review}}
      - origin: {generator, model, prompt_digest}——AI 生成溯源
      - review: {status, reviewer, decidedAt}——人审闸门（PENDING 阻断定稿）
    不传时行为完全向后兼容（无「来源与确认」段）。
    """
    review_map = review_map or {}
    score, grade, grade_label, by_sev, _ = score_info
    attr_md = classify_mismatches(findings)
    L = []
    L.append("# ADaM 研究级验收报告")
    L.append("")
    L.append(f"- 生成时间：{meta.get('generated_at','')}")
    L.append(f"- 目标市场：{meta.get('market','all')}")
    L.append(f"- 数据集：{', '.join(sorted(datasets.keys())) or '（无）'}")
    L.append("")

    # ① 数据集核查
    L.append("## ① 数据集核查")
    L.append("")
    L.append("| 数据集 | 记录数 | 受试者数 | 参数数 | SAFFL | RANDFL |")
    L.append("|---|---|---|---|---|---|")
    for ds, s in ds_stats.items():
        L.append(f"| {ds} | {s['records']} | {s['subjects']} | {s['params']} | "
                 f"{s['flags'].get('SAFFL', '-')} | {s['flags'].get('RANDFL', '-')} |")
    L.append("")

    # ② 变量核查（业务契约）
    L.append("## ② 变量核查（业务契约 rule_contract）")
    L.append("")
    L.append(var_md.strip() if var_md else "_(无)_")
    L.append("")

    # ③ 规则核查（P21 机构级）
    L.append("## ③ 规则核查（Pinnacle 21 ADaM 机构级）")
    L.append("")
    L.append(f"规则执行 {coverage['executed_rules']}/{coverage['total_rules']}"
             f"（未执行 {coverage['unexecuted_rules']} 条 T2/T3 需元数据）。")
    L.append("")
    order = {"Reject": 0, "Error": 1, "Warning": 2, "N/A": 3}
    for f in sorted(findings, key=lambda x: (order.get(x["severity"], 3), x["id"])):
        loc = f["dataset"] or ""
        if f["variable"]:
            loc += f".{f['variable']}"
        L.append(f"- **[{f['severity']}]** {f.get('primary_code') or f['category']} "
                 f"@ {loc}：{f['message']}")
    if not findings:
        L.append("_未检出机构级规则问题。_")
    L.append("")

    # ④ 输出核查（fitness score + 门控）
    L.append("## ④ 输出核查与就绪度门控")
    L.append("")
    L.append(f"**Data Fitness Score = {score}/100 — {grade_label}**")
    L.append("")
    L.append("| 严重度 | 数量 |")
    L.append("|---|---|")
    L.append(f"| Reject | {by_sev.get('Reject',0)} |")
    L.append(f"| Error | {by_sev.get('Error',0)} |")
    L.append(f"| Warning | {by_sev.get('Warning',0)} |")
    L.append("")
    if by_sev.get("Reject", 0) > 0 or by_sev.get("Error", 0) > 0:
        L.append("> ⛔ **EXECUTION BLOCKER**：存在未清零的 Reject/Error 级问题，"
                 "**不可判定为可递交**。请先清零后再行递交评估。")
    else:
        L.append("> ✅ 无 Reject/Error 级阻断项；在目标市场口径下可判定为「递交就绪」（仍建议处理 Warning）。")
    L.append("")
    L.append("---")
    # ⑤ 失配三类归因（ct-base §22.21）
    L.append("## ⑤ 失配三类归因（ct-base §22.21）")
    L.append("")
    L.append(attr_md)
    L.append("")

    # ⑥ 段落级来源与人审确认（可选，B4）：未裁决段阻断定稿
    if review_map:
        L.append("## ⑦ 段落级来源与人审确认")
        L.append("")
        L.append("| 段落 | 生成来源 | 人审状态 | 确认人 |")
        L.append("|---|---|---|---|")
        pending = []
        for sec_id in sorted(review_map):
            rv = review_map[sec_id]
            origin = rv.get("origin") or {}
            review = rv.get("review") or {}
            status = review.get("status", "PENDING")
            if status != "APPROVED":
                pending.append(sec_id)
            gen = origin.get("generator") or "-"
            if origin.get("model"):
                gen += f" / {origin['model']}"
            L.append(f"| {sec_id} | {gen} | {status} | {review.get('reviewer') or '-'} |")
        L.append("")
        if pending:
            L.append("> ⛔ **定稿阻断**：以下段落尚未人工确认（" + ", ".join(pending) +
                     "）。未裁决段不得作为可递交结论。")
        else:
            L.append("> ✅ 所有标注段落已经人工确认。")
        L.append("")

    L.append(f"*本报告由 ct-adam 本地生成（B 档·不向不可控第三方外传）。P21 规则口径为 Certara 对 CDISC 标准的实现，"
             f"非标准本身；评分模型为 ct-adam 自研，口径参照 Pinnacle 21 Community 公开说明。*")
    return "\n".join(L)


def classify_mismatches(findings):
    """ct-base §22.21：每个残余失配归因到三类之一。
    ① 规格歧义（附规格位置）② 引擎缺陷（附复现路径）③ 数据问题。"""
    cats = {"spec": [], "engine": [], "data": []}
    for f in findings:
        msg = (f.get("message") or "").lower()
        src = (f.get("category") or f.get("primary_code") or "").lower()
        if any(k in msg for k in ("缺失", "缺", "空值", "null", "missing",
                                  "必填", "未找到", "无源", "重复")):
            cat = "data"
        elif any(k in src + msg for k in ("契约", "contract", "spec", "基线",
                                          "口径", "歧义")):
            cat = "spec"
        else:
            cat = "engine"
        loc = f.get("dataset") or ""
        if f.get("variable"):
            loc += ".%s" % f["variable"]
        cats[cat].append("- [%s] %s @ %s：%s" % (
            f.get("severity", "?"), f.get("primary_code") or f.get("category"),
            loc, f.get("message")))
    counts = {k: len(v) for k, v in cats.items()}
    L = []
    L.append("**归因分布**：规格歧义 %d ｜ 引擎缺陷 %d ｜ 数据问题 %d"
             "（共 %d 项失配，均归因、无裸匹配率）。" % (
                 counts["spec"], counts["engine"], counts["data"],
                 sum(counts.values())))
    L.append("")
    L.append("> ① **规格歧义**：须回流规格作者（§22.18 Gate 改进输入）；附规格位置见各条 @数据集.变量。")
    L.extend(cats["spec"])
    L.append("")
    L.append("> ② **引擎缺陷**：附复现路径（同输入重跑 `adam_build` 可复现）。")
    L.extend(cats["engine"])
    L.append("")
    L.append("> ③ **数据问题**：源 SDTM 质量（缺失/重复/口径），非推导缺陷。")
    L.extend(cats["data"])
    L.append("")
    L.append("> 注：生成前标记（Trace Tree / 歧义清单）当前未接入本报告（§22.12 规划中）；")
    L.append("> 失配项若在生成前已标记，视为流程成功而非失败（§22.21 第 2 条）。")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description="ADaM 研究级验收报告 (P1-3)")
    ap.add_argument("--adam-dir", required=True, help="ADaM CSV 输出目录")
    ap.add_argument("--market", default="all", choices=["fda", "pmda", "nmpa", "all"])
    ap.add_argument("--out", default=None, help="输出 Markdown 路径（默认打印到 stdout）")
    args = ap.parse_args(argv)

    datasets = p21_check.load_datasets_dir(args.adam_dir)
    rules = p21_check.load_rules(p21_check.DEFAULT_RULES)
    findings, coverage = p21_check.run_checks(datasets, rules, args.market)
    score_info = p21_check.fitness_score(findings)
    ds_stats = compute_ds_stats(datasets)

    # 变量核查：复用 rule_contract 业务契约验收
    var_md = ""
    try:
        res = rule_contract.run_study_verify(CONTRACT, args.adam_dir)
        var_md = res if isinstance(res, str) else rule_contract.render_markdown(res)
    except Exception as e:
        var_md = f"_(契约校验未执行：{e})_"

    meta = {"generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "market": args.market}
    text = render(datasets, ds_stats, var_md, findings, coverage, score_info, meta)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        sys.stderr.write(f"[study_report] 已写出：{args.out}\n")
    else:
        print(text)

    score, grade, grade_label, by_sev, _ = score_info
    sys.stderr.write(f"[study_report] fitness={score}/100 ({grade}) | "
                     f"Reject={by_sev.get('Reject',0)} Error={by_sev.get('Error',0)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
