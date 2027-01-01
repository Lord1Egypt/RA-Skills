#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""小袁AGI 爆款论文投稿防拒稿（审稿人预审）v1.1.0：六维拒稿风险分的本地确定性审计脚本。"""
from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

CENT = Decimal("0.01")
ONE = Decimal("1")

DIMS = [
    ("journal_fit", "期刊匹配与文章类型", "0.25", "论文问题、文章类型与目标期刊读者/范围是否真正匹配？"),
    ("novelty_gap", "新颖性与贡献增量", "0.20", "相对最近似工作，本文可核验的增量是什么？"),
    ("evidence_stats", "证据、统计与对照", "0.20", "核心主张是否有足够样本、对照、效应量与一致性证据？"),
    ("reproducibility", "可复现与透明度", "0.15", "数据、代码、环境、纳入排除与偏差说明是否足以复核？"),
    ("ethics_compliance", "伦理与合规", "0.10", "伦理、知情同意、利益冲突、资助、作者贡献与 AI 声明是否齐全？"),
    ("expression_format", "表达、图表与格式", "0.10", "摘要、图表与格式是否自明、数字一致且符合期刊要求？"),
]
WEIGHTS = {k: Decimal(w) for k, _, w, _ in DIMS}
LABELS = {k: label for k, label, _, _ in DIMS}
QUESTIONS = {k: q for k, _, _, q in DIMS}

MUST_VERIFY = {
    "ethics_approval": "伦理审批/知情同意声明待核对",
    "citation_check": "引用与文献真实性待逐条核验",
    "data_code": "数据/代码可用性声明待核对",
    "dual_submission": "重复投稿/一稿多投状态待核对",
    "author_info_leak": "匿名稿作者/致谢/项目号泄露待清理",
    "ai_disclosure": "AI辅助声明待按期刊政策核对",
}

BANDS = {
    "low": ("低风险", "0–24", "可进入投稿前自查：逐项核对期刊指南、引用、数据代码与匿名版本；分数不预测录用。"),
    "moderate": ("中风险", "25–49", "小修后投稿：优先补最薄弱维度的证据与表述，再提交。"),
    "high": ("高风险", "50–74", "大修/补充证据后投稿：暂缓提交，先处理最大风险驱动并补齐核验项。"),
    "critical": ("极高风险", "75–100", "高拒稿风险暂缓：先解决核心证据/匹配缺口，必要时改投更匹配期刊或重构稿件；不要用包装掩盖缺口。"),
}


def q2(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def int_0_100(raw: str) -> int:
    try:
        value = int(raw)
    except ValueError:
        raise argparse.ArgumentTypeError("必须是 0–100 的整数")
    if value < 0 or value > 100:
        raise argparse.ArgumentTypeError("必须在 0–100 之间")
    return value


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="paper_risk_score.py",
        description="小袁AGI 论文防拒稿 v1.1.0：六维拒稿风险分（0–100，越高越危险）、档位、最大驱动与强制核验门（仅标准库、不联网）。",
    )
    p.add_argument("--journal-fit", required=True, type=int_0_100, help="期刊匹配与文章类型风险 0–100（越高越不利）")
    p.add_argument("--novelty-gap", required=True, type=int_0_100, help="新颖性与贡献增量风险 0–100")
    p.add_argument("--evidence-stats", required=True, type=int_0_100, help="证据、统计与对照风险 0–100")
    p.add_argument("--reproducibility", required=True, type=int_0_100, help="可复现与透明度风险 0–100")
    p.add_argument("--ethics-compliance", required=True, type=int_0_100, help="伦理与合规风险 0–100")
    p.add_argument("--expression-format", required=True, type=int_0_100, help="表达、图表与格式风险 0–100")
    p.add_argument("--must-verify", action="append", default=[], choices=list(MUST_VERIFY), help="可选可重复：投稿前必须人工核销的阻断项（不改分数，只置 submission_gate=verify_first）")
    return p


def band_for(score: int) -> str:
    if score <= 24:
        return "low"
    if score <= 49:
        return "moderate"
    if score <= 74:
        return "high"
    return "critical"


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    raw_inputs = {
        "journal_fit": args.journal_fit,
        "novelty_gap": args.novelty_gap,
        "evidence_stats": args.evidence_stats,
        "reproducibility": args.reproducibility,
        "ethics_compliance": args.ethics_compliance,
        "expression_format": args.expression_format,
    }
    contributions_dec = {k: q2(Decimal(raw_inputs[k]) * WEIGHTS[k]) for k in WEIGHTS}
    raw_dec = q2(sum(contributions_dec.values(), Decimal("0")))
    score_dec = raw_dec.quantize(ONE, rounding=ROUND_HALF_UP)
    risk_score = int(score_dec)
    band = band_for(risk_score)
    label, band_range, advice = BANDS[band]
    max_contrib = max(contributions_dec.values())
    if max_contrib == 0:
        top_driver = "none"
        top_label = "无（六维全 0）"
        top_question = "尚未发现风险驱动；仍需按期刊指南逐项核对。"
    else:
        top_driver = next(k for k, _, _, _ in DIMS if contributions_dec[k] == max_contrib)
        top_label = LABELS[top_driver]
        top_question = QUESTIONS[top_driver]
    items = list(dict.fromkeys(args.must_verify))
    gate = "verify_first" if items else "proceed_to_preflight"
    if items:
        gate_note = "存在必须人工逐项核验的阻断项：先核销清单并留证据，再按风险档决定是否投稿；核销前暂缓提交。"
    else:
        gate_note = "未触发强制核验标记；仍须按目标期刊官方指南、引用原文与数据代码可用性逐项自查，再决定是否投稿。"
    out = {
        "schema": "xiaoyuan.paper_anti_reject.risk.v1",
        "brand": "小袁AGI 爆款论文投稿防拒稿（审稿人预审）v1.1.0",
        "audit_only": True,
        "inputs": raw_inputs,
        "weights": {k: format(WEIGHTS[k], "f") for k in WEIGHTS},
        "contributions": {k: format(contributions_dec[k], "f") for k in contributions_dec},
        "risk_raw": format(raw_dec, "f"),
        "risk_score": risk_score,
        "risk_band": band,
        "risk_label": label,
        "band_range": band_range,
        "action": advice,
        "top_risk_driver": top_driver,
        "top_risk_driver_label": top_label,
        "driver_question": top_question,
        "must_verify_items": items,
        "must_verify_labels": [MUST_VERIFY[x] for x in items],
        "submission_gate": gate,
        "gate_note": gate_note,
        "rounding": "Decimal ROUND_HALF_UP; contributions 2dp; risk_raw 2dp; risk_score integer from risk_raw",
        "guard": {
            "not_acceptance_probability": True,
            "no_outcome_guess": True,
            "does_not_replace_peer_review": True,
            "must_not_fabricate": True,
        },
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
