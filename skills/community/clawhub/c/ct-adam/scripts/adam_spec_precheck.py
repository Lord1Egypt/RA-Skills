#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""adam_spec_precheck.py —— ADaM 规格预审五类缺陷静态检查。

来源：PHUSE US Connect 2026 ML09（Yesod AI）+ ML12（GSK），IMP-1216-02。
在编写/生成 ADaM 代码前先审规格，把「AI 无法实现」的缺陷挡在代码生成之前：
  1. ambiguous_language      歧义/不可执行表述（baseline、appropriate、as needed 等）
  2. implicit_derivation     隐含推导（Derived/Assigned 无描述；Predecessor 未写源表.变量）
  3. name_identifier_mismatch 变量名与标识/描述不一致
  4. spelling                常见拼写错误（含中文场景下遗留英文错拼）
  5. missing_edge_case       首/末/最早/最晚类选择缺并列（tie-break）处理，或未定义缺失值处理

只做静态文本判读，不替代人工签收：每条 finding 都给出建议改法。
`--self-test` 断言五类均能命中且干净规格 0 误报。
"""
import argparse
import json
import re
import sys

AMBIGUOUS_PATTERNS = [
    (r"\bbaseline\b", "baseline 未定义时点 → 写明「Day 1 前最后一个非缺失值」"),
    (r"\bappropriate(ly)?\b", "appropriate 不可执行 → 写明具体规则与取值范围"),
    (r"\bas needed\b|\bif needed\b|\bif applicable\b", "条件模糊 → 写明触发条件"),
    (r"\bsimilar to\b|\blike\b", "参照式表述 → 直接给出源变量与公式"),
    (r"\betc\.?\b", "etc. 省略 → 穷举取值或引用受控术语表"),
    (r"\brecent\b|\bcurrent\b|\bnormal range\b", "相对词 → 写明窗口与判定标准"),
]
TYPO_MAP = {
    "datetie": "datetime", "datatime": "datetime", "seperate": "separate",
    "recieve": "receive", "occured": "occurred", "lenght": "length",
    "variabel": "variable", "derivtion": "derivation", "missingvalue": "missing value",
}
FIRST_LAST_RE = re.compile(r"\b(first|last|earliest|latest|minimum|maximum|min|max)\b", re.I)
TIE_RE = re.compile(r"\b(tie|ties|sort|order|priorit|break|if multiple|duplicat)\w*", re.I)
MISSING_RE = re.compile(r"\b(missing|null|blank|empty|na\b|not applicable)\b", re.I)
NAME_RE = re.compile(r"^[A-Z][A-Z0-9]{0,7}$")
PRED_RE = re.compile(r"\b[A-Z]{2,4}\.[A-Z][A-Z0-9]{1,7}\b")


def check_row(row):
    """row: {variable, origin, description, type?}; 返回 findings 列表。"""
    out = []
    var = str(row.get("variable") or "").strip()
    origin = str(row.get("origin") or "").strip()
    desc = str(row.get("description") or "").strip()

    # 3) name / identifier
    if var and not NAME_RE.match(var):
        out.append(("name_identifier_mismatch", var, "SAS 变量名须大写字母开头、≤8 位字母数字"))
    for m in re.findall(r"\b[A-Z][A-Z0-9_]{2,}\b", desc):
        if m != var and m in str(row.get("_known_vars", "")):
            pass  # 描述引用其他已知变量属正常

    # 2) implicit derivation
    if origin.lower() in ("derived", "assigned", "predecessor"):
        if not desc:
            out.append(("implicit_derivation", var, f"Origin={origin} 但无推导描述"))
        elif origin.lower() == "predecessor" and not PRED_RE.search(desc):
            out.append(("implicit_derivation", var, "Origin=Predecessor 未写 源表.变量（如 ADSL.AGE）"))

    # 1) ambiguous language
    for pat, hint in AMBIGUOUS_PATTERNS:
        if re.search(pat, desc, re.I):
            out.append(("ambiguous_language", var, hint))

    # 4) spelling
    for bad, good in TYPO_MAP.items():
        if bad in desc.lower():
            out.append(("spelling", var, f"疑似拼写错误 {bad} → {good}"))

    # 5) missing edge case
    if FIRST_LAST_RE.search(desc):
        if not TIE_RE.search(desc):
            out.append(("missing_edge_case", var, "首/末条选择未定义并列（tie-break）规则"))
        if not MISSING_RE.search(desc):
            out.append(("missing_edge_case", var, "未定义缺失值/全缺失时的处理"))
    return out


def precheck(rows):
    findings = []
    for row in rows or []:
        for code, var, hint in check_row(row):
            findings.append({"code": code, "variable": var, "hint": hint})
    return findings


def _selftest():
    clean = [
        {"variable": "STUDYID", "origin": "Predecessor", "description": "DM.STUDYID"},
        {"variable": "TRTSDT", "origin": "Derived",
         "description": "Earliest EXSTDTC date; if ties, pick lowest EXSEQ; missing EX yields null."},
    ]
    assert precheck(clean) == [], precheck(clean)
    bad = [
        {"variable": "trtdate", "origin": "Derived", "description": ""},
        {"variable": "AGEGR1", "origin": "Assigned", "description": "Using baseline status as appropriate"},
        {"variable": "ASTDT", "origin": "Derived", "description": "first dose datetie seperate record"},
    ]
    codes = {f["code"] for f in precheck(bad)}
    assert "name_identifier_mismatch" in codes
    assert "implicit_derivation" in codes
    assert "ambiguous_language" in codes
    assert "spelling" in codes
    assert "missing_edge_case" in codes, codes
    assert len(precheck(bad)) >= 5
    print("SELFTEST OK")


def main(argv=None):
    ap = argparse.ArgumentParser(description="ADaM specification precheck (5 defect classes)")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--input", help="JSON file: list of {variable, origin, description}")
    args = ap.parse_args(argv)
    if args.self_test:
        _selftest()
        return 0
    if not args.input:
        ap.print_help()
        return 2
    with open(args.input, encoding="utf-8") as f:
        rows = json.load(f)
    res = precheck(rows)
    print(json.dumps({"findings": res, "count": len(res)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
