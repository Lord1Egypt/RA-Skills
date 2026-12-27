#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sdtm_preflight.py — SDTM 输入侧预检 (P1-2 / I-3 输入断言门控)

设计纪律（对齐 ct-adam SKILL.md §2/§8 与方案 5.4）：
- 纯标准库、不联网、确定性可复现（B 档本地涉密技能）；CSV 输入零依赖，
  二进制输入（.xpt/.sas7bdat）走家族共享 dataset_viewer（pandas/pyreadstat）。
- SDTM 是 ct-adam 的输入；输入质量问题（缺 sdtm_dm、--SEQ 重复、日期格式非法、
  必需变量空值）目前只在推导后期混乱暴露。本预检器在 adam_build 启动前先检后推，
  收敛 L3 自检门控的输入断言一半。
- 规则数据来自本地静态快照 ct-adam/references/pinnacle21_validation_rules/SDTM.json
  （Pinnacle 21 Community 公开规则，ct-base 采集注入）。
- Error 级问题直接失败（退出码 1）并给出规则 code；不冒充 T3 层覆盖。

CLI:
  python scripts/sdtm_preflight.py --sdtm out/sdtm --out out/preflight_report.json
  python scripts/sdtm_preflight.py --sdtm out/sdtm            # 仅打印摘要
"""
import argparse
import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_RULES = os.path.join(
    HERE, "..", "references", "pinnacle21_validation_rules", "SDTM.json"
)
RULE_SNAPSHOT_DATE = "2026-10-14"
RULE_SOURCE = "Pinnacle 21 Community 公开验证规则（SDTM，Certara 对 CDISC 标准的实现）"

SEV_RANK = {"N/A": 0, "Warning": 1, "Error": 2, "Reject": 3}
MARKET_KEY = {"fda": "severity-fda", "pmda": "severity-pmda", "nmpa": "severity-nmpa"}

# ISO 8601 宽松模式：YYYY / YYYY-MM / YYYY-MM-DD / YYYY-MM-DDThh:mm:ss(.fff)(Z|±hh:mm)
ISO_RE = re.compile(
    r"^(?:\d{4}(?:-\d{2}(?:-\d{2})?)?"
    r"(?:T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})?)?"
    r"|UNKNOWN|NULL|)$"
)

CHECKER_NAMES = {
    "missing-source": "必需源数据集存在性检查",
    "seq-unique": "--SEQ 唯一性检查",
    "iso-date": "ISO 8601 日期格式检查",
    "required-nonnull": "必需变量空值检查",
}


def load_rules(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f).get("data", [])


def rule_market_sev(rule, market):
    if market == "all":
        sev = "N/A"
        for k in MARKET_KEY.values():
            s = rule.get(k, "N/A")
            if SEV_RANK.get(s, 0) > SEV_RANK.get(sev, 0):
                sev = s
        return sev
    return rule.get(MARKET_KEY.get(market, "severity-fda"), "N/A")


def classify_rule(rule):
    m = (rule.get("message") or "").lower()
    if "duplicate" in m or "unique" in m or "sequence" in m:
        return "seq-unique"
    if "date" in m and ("format" in m or "iso" in m or "8601" in m):
        return "iso-date"
    if "missing" in m or "not present" in m or "should be included" in m:
        return "missing-source"
    if "null" in m or "empty" in m or "required" in m:
        return "required-nonnull"
    return None


def build_class_index(rules, market):
    idx = {c: [] for c in CHECKER_NAMES}
    for r in rules:
        c = classify_rule(r)
        if c:
            idx[c].append(r["code"])
    sev = {}
    for c, codes in idx.items():
        s = "N/A"
        for r in rules:
            if r["code"] in set(codes):
                rs = rule_market_sev(r, market)
                if SEV_RANK.get(rs, 0) > SEV_RANK.get(s, 0):
                    s = rs
        sev[c] = s
    return idx, sev


def _is_blank(v):
    return v is None or str(v).strip() == ""


def load_sdtm_dir(sdtm_dir):
    """读取 sdtm-dir 下所有 sdtm_* 数据集（.csv/.xpt/.sas7bdat），返回 {DOMAIN: {columns, rows}}。

    统一走家族共享 dataset_viewer.list_input_files / load_rows（CSV 分支零依赖，
    二进制分支走 pyreadstat 与家族编码 / 日期 format 口径），杜绝各脚本自建分叉。
    """
    out = {}
    if not os.path.isdir(sdtm_dir):
        return out
    import dataset_viewer as dv
    for dom, path in dv.list_input_files(sdtm_dir, "sdtm_").items():
        rows = dv.load_rows(path)
        cols = list(rows[0].keys()) if rows else [
            c["name"] for c in dv.inspect_dataset(path).get("columns", [])
        ]
        out[dom] = {"columns": cols, "rows": rows}
    return out


def check_missing_source(datasets):
    findings = []
    if "DM" not in datasets:
        findings.append({
            "category": "missing-source", "dataset": "DM", "variable": None,
            "message": "缺少 sdtm_dm 数据集（.csv/.txt/.xpt/.v8xpt/.sas7bdat；"
                       "DM 是 SDTM 必需核心域，缺则无法推导 ADSL）。",
            "examples": [],
        })
    return findings


def check_seq_unique(datasets):
    findings = []
    for dom, obj in datasets.items():
        seq_cols = [c for c in obj["columns"] if c.endswith("SEQ")]
        for sc in seq_cols:
            seen = Counter(str(r.get(sc, "")).strip() for r in obj["rows"]
                           if not _is_blank(r.get(sc)))
            dups = [k for k, n in seen.items() if n > 1]
            if dups:
                findings.append({
                    "category": "seq-unique", "dataset": dom, "variable": sc,
                    "message": f"{sc} 在 {dom} 中出现重复值（应唯一）。",
                    "examples": [{sc: k} for k in dups[:5]],
                })
    return findings


def check_iso_date(datasets):
    findings = []
    for dom, obj in datasets.items():
        date_cols = [c for c in obj["columns"]
                     if c.endswith("DTC") or c.endswith("DT")]
        for dc in date_cols:
            bad = [r for r in obj["rows"]
                   if not _is_blank(r.get(dc)) and not ISO_RE.match(str(r.get(dc)).strip())]
            if bad:
                findings.append({
                    "category": "iso-date", "dataset": dom, "variable": dc,
                    "message": f"{dc} 不符合 ISO 8601 部分/完整日期格式。",
                    "examples": _sample(bad, dc, 5),
                })
    return findings


def check_required_nonnull(datasets):
    findings = []
    for dom, obj in datasets.items():
        cols = set(obj["columns"])
        for v in ("USUBJID", "STUDYID"):
            if v in cols:
                bad = [r for r in obj["rows"] if _is_blank(r.get(v))]
                if bad:
                    findings.append({
                        "category": "required-nonnull", "dataset": dom, "variable": v,
                        "message": f"{v} 为必需变量，不应为空（发现空值）。",
                        "examples": _sample(bad, v, 5),
                    })
    return findings


def _sample(rows, col, n):
    return [{"USUBJID": r.get("USUBJID", ""), col: r.get(col, "")} for r in rows[:n]]


def run_checks(datasets, rules, market="all"):
    class_idx, class_sev = build_class_index(rules, market)
    raw = []
    raw += check_missing_source(datasets)
    raw += check_seq_unique(datasets)
    raw += check_iso_date(datasets)
    raw += check_required_nonnull(datasets)

    findings = []
    for i, f in enumerate(raw, 1):
        cat = f["category"]
        codes = class_idx.get(cat, [])
        sev = class_sev.get(cat, "N/A")
        primary = _primary_code(codes, f.get("variable")) or (codes[0] if codes else None)
        findings.append({
            "id": f"PRE-{i:03d}",
            "category": cat,
            "category_name": CHECKER_NAMES.get(cat, cat),
            "codes": codes,
            "primary_code": primary,
            "severity": sev,
            "dataset": f.get("dataset"),
            "variable": f.get("variable"),
            "message": f.get("message"),
            "examples": f.get("examples", []),
            "rule_source": RULE_SOURCE,
        })

    executed = set()
    for c in CHECKER_NAMES:
        executed.update(class_idx.get(c, []))
    total = len(rules)
    coverage = {
        "total_rules": total,
        "executed_rules": len(executed),
        "unexecuted_rules": total - len(executed),
        "unexecuted_note": "T2/T3 层 SDTM 规则需受控术语或 Define-XML 元数据，本预检只覆盖"
                           "T1 纯数据级（源存在性/SEQ 唯一/日期格式/必需变量空值），不冒充全量。",
    }
    return findings, coverage


def _primary_code(codes, variable):
    if not variable or not codes:
        return None
    v = variable.upper()
    for c in codes:
        if v in c:
            return c
    return None


def render_json(findings, coverage, meta):
    by_sev = Counter(f["severity"] for f in findings)
    return json.dumps({
        "meta": meta,
        "summary": {"by_severity": dict(by_sev),
                    "executed_rules": coverage["executed_rules"],
                    "total_rules": coverage["total_rules"]},
        "coverage": coverage,
        "findings": findings,
    }, ensure_ascii=False, indent=2)


def render_markdown(findings, coverage, meta):
    by_sev = Counter(f["severity"] for f in findings)
    L = [f"# SDTM 输入预检报告", ""]
    L.append(f"- 目标目录：{meta.get('sdtm_dir','')}  ")
    L.append(f"- 规则来源：{RULE_SOURCE}（采集 {RULE_SNAPSHOT_DATE}）")
    L.append("")
    L.append(f"## 结果：{'通过' if by_sev.get('Error',0)==0 and by_sev.get('Reject',0)==0 else '存在问题'}")
    L.append("")
    L.append("| 严重度 | 数量 |")
    L.append("|---|---|")
    L.append(f"| Reject | {by_sev.get('Reject',0)} |")
    L.append(f"| Error | {by_sev.get('Error',0)} |")
    L.append(f"| Warning | {by_sev.get('Warning',0)} |")
    L.append("")
    L.append(f"规则执行 {coverage['executed_rules']}/{coverage['total_rules']}"
             f"（未执行 {coverage['unexecuted_rules']} 条 T2/T3 需元数据）")
    L.append("")
    if findings:
        L.append("## 发现清单")
        L.append("")
        order = {"Reject": 0, "Error": 1, "Warning": 2, "N/A": 3}
        for f in sorted(findings, key=lambda x: (order.get(x["severity"], 3), x["id"])):
            loc = f["dataset"] or ""
            if f["variable"]:
                loc += f".{f['variable']}"
            L.append(f"### [{f['severity']}] {f['id']} · {f.get('primary_code') or f['category']}")
            L.append(f"- 位置：{loc}")
            L.append(f"- 说明：{f['message']}")
            if f["examples"]:
                L.append(f"- 样例：{json.dumps(f['examples'][:3], ensure_ascii=False)}")
            L.append("")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description="SDTM 输入侧预检 (P1-2)")
    ap.add_argument("--sdtm", required=True,
                    help="SDTM 目录（含 sdtm_dm 等，支持 .csv/.txt/.xpt/.v8xpt/.sas7bdat；同名多格式 CSV 优先）")
    ap.add_argument("--market", default="all", choices=["fda", "pmda", "nmpa", "all"])
    ap.add_argument("--rules", default=DEFAULT_RULES)
    ap.add_argument("--out", default=None, help="输出路径；.md 结尾输出 Markdown，否则 JSON")
    args = ap.parse_args(argv)

    datasets = load_sdtm_dir(args.sdtm)
    if not datasets:
        sys.stderr.write(f"[preflight] 警告：{args.sdtm} 未读取到任何 sdtm_* 数据集"
                         f"（.csv/.txt/.xpt/.v8xpt/.sas7bdat）\n")
    rules = load_rules(args.rules)
    findings, coverage = run_checks(datasets, rules, args.market)
    by_sev = Counter(f["severity"] for f in findings)

    from datetime import datetime
    meta = {"sdtm_dir": args.sdtm, "market": args.market,
            "rule_source": RULE_SOURCE, "rule_snapshot_date": RULE_SNAPSHOT_DATE,
            "datasets_checked": sorted(datasets.keys()),
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

    if args.out:
        text = render_markdown(findings, coverage, meta) if args.out.lower().endswith(".md") \
            else render_json(findings, coverage, meta)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        sys.stderr.write(f"[preflight] 报告已写出：{args.out}\n")

    sys.stderr.write(
        f"[preflight] Error={by_sev.get('Error',0)} Warning={by_sev.get('Warning',0)} | "
        f"规则执行 {coverage['executed_rules']}/{coverage['total_rules']}\n"
    )
    # Error/Reject 级未清零 → 输入不合格，阻断推导
    if by_sev.get("Error", 0) > 0 or by_sev.get("Reject", 0) > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
