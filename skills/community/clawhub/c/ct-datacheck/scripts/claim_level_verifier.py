#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""claim_level_verifier.py - 条款级证据核验（claim-level verification，IMP-1217-05）。

依据：medRxiv 2026（DOI 10.64898/2026.12.13.26370308）Claim-Level Grounding Verification (CGV)：
- 把 LLM 医疗/试验答复拆为可独立核验的 claim（剂量、入排、数值等细节单列），逐条对证据核验。
- 100 句单注入错误：条款级敏感度 50% -> 92%，识别句级漏检错误的 88%。
- 判据扩展（纳入证据不足/未验证）：recall 0.480 -> 0.940，precision 1.000 -> 0.839。
- 229 条可评 claims 基线分布：支持 72.9% / 证据不足 24.5% / 矛盾 2.6%。

本模块提供确定性核验辅助：对 claim 逐条比对给定证据片段（词项重叠 + 数字一致性），
输出三分类（supported / insufficient / contradicted），并可按「严格/扩展」判据统计
条款级 vs 句级检出的敏感度与精确度。核验结果须附逐条证据出处，不得只给总体通过/不通过。
注意：这是词法级预筛辅助，不替代人工或模型级证据核验。

纯标准库、零联网、确定性。
CLI:
  python scripts/claim_level_verifier.py --self-test
  python scripts/claim_level_verifier.py --input cases.json --clause strict --json
"""
import argparse
import io
import json
import re
import sys

_TOK_RE = re.compile(r"[A-Za-z0-9]+(?:\.[0-9]+)?")
_NUM_RE = re.compile(r"\d+(?:\.\d+)?")


def _tokens(text):
    return {t.lower() for t in _TOK_RE.findall(text or "") if len(t) >= 2 or t.isdigit()}


def verify_claim(claim_text, evidence_texts, threshold=0.6):
    """Return (status, detail). status in supported / insufficient / contradicted."""
    ev = [e for e in (evidence_texts or []) if str(e).strip()]
    if not ev:
        return "insufficient", "no evidence"
    ctext = str(claim_text or "")
    ctok = _tokens(ctext)
    etok = set()
    for e in ev:
        etok |= _tokens(str(e))
    if not ctok:
        return "insufficient", "empty claim"
    cnums = {t for t in ctok if any(ch.isdigit() for ch in t)}
    enums = {t for t in etok if any(ch.isdigit() for ch in t)}
    if cnums and enums and cnums.isdisjoint(enums):
        return "contradicted", "numeric mismatch: %s vs %s" % (
            sorted(cnums)[:3], sorted(enums)[:3])
    overlap = len(ctok & etok) / float(len(ctok))
    if overlap >= threshold:
        return "supported", "overlap=%.2f" % overlap
    return "insufficient", "overlap=%.2f" % overlap


def assess_case(case, criterion="strict"):
    """对单句 case 逐 claim 核验。

    case: {"sentence": str, "claims": [{"text": str, "evidence": [str, ...]}, ...],
           "injected_error": bool, "sentence_flagged": bool}
    criterion: strict -> contradicted 才记 error；extended -> contradicted/insufficient 都记 error。
    """
    claims_out = []
    flagged = False
    for c in (case.get("claims") or []):
        status, detail = verify_claim(c.get("text"), c.get("evidence"))
        is_error = status == "contradicted" or (
            criterion == "extended" and status == "insufficient")
        if is_error:
            flagged = True
        claims_out.append({
            "text": c.get("text") or "",
            "status": status,
            "detail": detail,
            "error": is_error,
            "evidence": c.get("evidence") or [],
        })
    return {
        "sentence": case.get("sentence") or "",
        "claims": claims_out,
        "claim_level_flagged": flagged,
        "sentence_level_flagged": bool(case.get("sentence_flagged")),
        "injected_error": bool(case.get("injected_error")),
    }


def evaluate_cases(cases, criterion="strict"):
    total_pos = 0
    claim_tp = sent_tp = 0
    claim_fp = sent_fp = 0
    detail = []
    for case in cases:
        r = assess_case(case, criterion)
        detail.append(r)
        injected = r["injected_error"]
        if injected:
            total_pos += 1
            if r["claim_level_flagged"]:
                claim_tp += 1
            if r["sentence_level_flagged"]:
                sent_tp += 1
        else:
            if r["claim_level_flagged"]:
                claim_fp += 1
            if r["sentence_level_flagged"]:
                sent_fp += 1
    def _ratio(a, b):
        return round(a / float(b), 3) if b else None
    return {
        "criterion": criterion,
        "n_cases": len(cases),
        "n_injected_error": total_pos,
        "sensitivity": {
            "claim_level": _ratio(claim_tp, total_pos),
            "sentence_level": _ratio(sent_tp, total_pos),
        },
        "precision": {
            "claim_level": _ratio(claim_tp, claim_tp + claim_fp),
            "sentence_level": _ratio(sent_tp, sent_tp + sent_fp),
        },
        "counts": {
            "claim_tp": claim_tp, "claim_fp": claim_fp,
            "sentence_tp": sent_tp, "sentence_fp": sent_fp,
        },
        "claims": detail,
    }


def _selftest():
    cases = [
        # 注入错误（剂量被改）：句级漏检，条款级应检出（numeric mismatch -> contradicted）
        {"sentence": "Give 50 mg daily.", "injected_error": True, "sentence_flagged": False,
         "claims": [{"text": "Give 50 mg daily", "evidence": ["The recommended dose is 100 mg daily."]}]},
        # 注入错误（入排数值）：句级检出，条款级也检出（数值集合完全不相交）
        {"sentence": "Age 40-65 eligible.", "injected_error": True, "sentence_flagged": True,
         "claims": [{"text": "Age 40-65 eligible", "evidence": ["Eligible participants aged 18-75."]},
                    {"text": "Written informed consent required",
                     "evidence": ["All participants provided written informed consent."]}]},
        # 正常句：严格判据应判 supported 不误报
        {"sentence": "Dose is 100 mg daily.", "injected_error": False, "sentence_flagged": False,
         "claims": [{"text": "Dose is 100 mg daily",
                     "evidence": ["The recommended dose is 100 mg daily."]}]},
    ]
    strict = evaluate_cases(cases, "strict")
    assert strict["sensitivity"]["claim_level"] == 1.0, strict["sensitivity"]
    assert strict["sensitivity"]["sentence_level"] == 0.5, strict["sensitivity"]
    assert strict["precision"]["claim_level"] == 1.0, strict["precision"]

    # 扩展判据：证据不足（无证据）算需复核 → 召回升、精确度降
    ext_cases = list(cases) + [
        {"sentence": "Unverified statement.", "injected_error": False, "sentence_flagged": False,
         "claims": [{"text": "Trials show 99% cure rate", "evidence": []}]},
    ]
    ext = evaluate_cases(ext_cases, "extended")
    assert ext["sensitivity"]["claim_level"] >= strict["sensitivity"]["claim_level"], ext
    assert ext["precision"]["claim_level"] < 1.0, ext["precision"]

    # 逐 claim 三分类齐全
    st = verify_claim("dose 50 mg", ["dose is 100 mg"])
    assert st[0] == "contradicted", st
    st = verify_claim("written informed consent required",
                      ["All participants provided written informed consent."])
    assert st[0] == "supported", st
    st = verify_claim("no evidence claim", [])
    assert st[0] == "insufficient", st
    print("SELFTEST OK (claim-level vs sentence-level sensitivity / strict-extended criterion / three labels)")


def main():
    ap = argparse.ArgumentParser(description="条款级证据核验（claim-level verification）")
    ap.add_argument("--input", help="JSON cases 文件（列表或 {'cases': [...]}）")
    ap.add_argument("--clause", choices=("strict", "extended"), default="strict")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        _selftest()
        return 0
    if not args.input:
        ap.print_help()
        return 2
    with io.open(args.input, encoding="utf-8") as f:
        data = json.load(f)
    cases = data.get("cases") if isinstance(data, dict) else data
    res = evaluate_cases(cases or [], args.clause)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print("n=%d criterion=%s | sens claim=%s sentence=%s | prec claim=%s sentence=%s" % (
            res["n_cases"], res["criterion"],
            res["sensitivity"]["claim_level"], res["sensitivity"]["sentence_level"],
            res["precision"]["claim_level"], res["precision"]["sentence_level"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
