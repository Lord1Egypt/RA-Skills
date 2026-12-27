#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sdtm_ct_gate.py — ADaM 导入期 SDTM 受控术语/合规门禁（ct-adam · F 项 · 纯本地不联网）

用途：在 adam_build.py 吃 SDTM 之前做前置校验钩子（--gate 语义）：
  - 必备变量存在性（对齐 ct-datacheck DC.001 / P21 SD0056 语义）
  - 关键唯一性（USUBJID / USUBJID+--SEQ）
  - ISO 8601 日期格式（*DTC，SD0003 语义）
  - 受控术语（内置 NY/SEX 等保守子集，--rules JSON 可覆盖/扩充）
规则语义对齐 ct-datacheck（DC 系列）与 Pinnacle 21 公开规则库，避免上游脏数据污染 ADaM。

CLI:
  python scripts/sdtm_ct_gate.py --sdtm <dir>              # 门禁：Error→退出码 1
  python scripts/sdtm_ct_gate.py --sdtm <dir> --report out/gate.json
  python scripts/sdtm_ct_gate.py --sdtm <dir> --rules ct_rules.json --warn-only

--rules JSON 形如：{"DM": {"SEX": ["F","M","U"]}, "AE": {"AEOUT": [...]}}
退出码：0=PASS；1=存在 Error（门禁拦截）；2=参数/IO 错误。
"""
import argparse
import csv
import json
import os
import re
import sys

# ---- 内置必备变量（REQ 级，保守子集；与 SDTMIG v3.4 对齐，⚠官方核实） ----
REQUIRED_VARS = {
    "DM": ["STUDYID", "DOMAIN", "USUBJID", "SUBJID", "RFSTDTC", "RFENDTC"],
    "AE": ["STUDYID", "DOMAIN", "USUBJID", "AESEQ", "AETERM", "AESTDTC", "AEENDTC"],
    "CM": ["STUDYID", "DOMAIN", "USUBJID", "CMSEQ", "CMTRT", "CMSTDTC"],
    "DS": ["STUDYID", "DOMAIN", "USUBJID", "DSSEQ", "DSTERM", "DSDECOD"],
    "EX": ["STUDYID", "DOMAIN", "USUBJID", "EXSEQ", "EXTRT", "EXSTDTC", "EXENDTC"],
    "LB": ["STUDYID", "DOMAIN", "USUBJID", "LBSEQ", "LBTESTCD", "LBSTRESN"],
    "SV": ["STUDYID", "DOMAIN", "USUBJID", "VISIT", "SVSTDTC", "SVENDTC"],
    "VS": ["STUDYID", "DOMAIN", "USUBJID", "VSTESTCD", "VSORRES"],
    "MH": ["STUDYID", "DOMAIN", "USUBJID", "MHTERM"],
}
SEQ_VAR = {"AE": "AESEQ", "CM": "CMSEQ", "DS": "DSSEQ", "EX": "EXSEQ",
           "LB": "LBSEQ", "VS": "VSSEQ", "SV": "SVSEQ", "MH": "MHSEQ"}

# ---- 内置受控术语（保守子集；NY/SEX 为不可扩展 CT，⚠官方核实随 CT 包更新） ----
BUILTIN_CT = {
    "DM": {"SEX": ["F", "M", "U", "UNDIFFERENTIATED"]},
    "AE": {"AESDTH": ["Y", "N"], "AEACN": ["DOSE NOT CHANGED", "DOSE REDUCED",
                                            "DOSE INCREASED", "DRUG WITHDRAWN",
                                            "NOT APPLICABLE", "UNKNOWN"]},
    "DS": {"DSDECOD": ["COMPLETED", "DEATH", "ADVERSE EVENT", "WITHDRAWAL BY SUBJECT",
                       "LOST TO FOLLOW-UP", "STUDY TERMINATED BY SPONSOR"]},
}

ISO_RE = re.compile(r"^\d{4}(-\d{2}(-\d{2}(T\d{2}:\d{2}(:\d{2})?)?)?)?$")


def _read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rdr = csv.reader(f)
        header = next(rdr, None) or []
        rows = [dict(zip(header, r + [""] * (len(header) - len(r)))) for r in rdr]
    return [h.upper() for h in header], rows


def load_sdtm_dir(sdtm_dir, domains=None):
    """读 sdtm_*.csv → {DOM: (header, rows)}；未找到的域跳过并记录。"""
    out, missing = {}, []
    for fn in sorted(os.listdir(sdtm_dir)):
        m = re.match(r"sdtm_([a-z]{2})\.csv$", fn.lower())
        if not m:
            continue
        dom = m.group(1).upper()
        if domains and dom not in domains:
            continue
        out[dom] = _read_csv(os.path.join(sdtm_dir, fn))
    if domains:
        missing = [d for d in domains if d not in out]
    return out, missing


def check_required(dom, header):
    return [v for v in REQUIRED_VARS.get(dom, []) if v not in header]


def check_key_unique(dom, header, rows):
    key = SEQ_VAR.get(dom)
    cols = ["USUBJID"] + ([key] if key and key in header else [])
    seen, dup = set(), 0
    for r in rows:
        k = tuple(str(r.get(c, "")) for c in cols)
        if k in seen:
            dup += 1
        seen.add(k)
    return dup, "+".join(cols)


def check_iso(dom, header, rows, max_report=20):
    bad, n = [], 0
    for r in rows:
        for c in header:
            if c.endswith("DTC"):
                v = str(r.get(c, "")).strip()
                if v and not ISO_RE.match(v):
                    n += 1
                    if len(bad) < max_report:
                        bad.append({"usubjid": r.get("USUBJID", ""), "var": c, "value": v})
    return n, bad


def check_ct(dom, header, rows, ctdom, max_report=20):
    """受控术语违规：值非空且不在允许集合（内置 ∪ --rules 覆盖）。"""
    bad, n = [], 0
    for var, allowed in ctdom.items():
        if var not in header:
            continue
        aset = set(allowed)
        for r in rows:
            v = str(r.get(var, "")).strip()
            if v and v not in aset:
                n += 1
                if len(bad) < max_report:
                    bad.append({"usubjid": r.get("USUBJID", ""), "var": var,
                                "value": v, "allowed": sorted(aset)[:8]})
    return n, bad


def run_gate(sdtm_dir, rules=None, domains=None, max_report=20):
    datasets, missing = load_sdtm_dir(sdtm_dir, domains)
    findings = []
    for dom in sorted(datasets):
        header, rows = datasets[dom]
        for v in check_required(dom, header):
            findings.append({"domain": dom, "rule": "GATE.001", "severity": "Error",
                             "message": f"必备变量缺失: {v}"})
        dup, key = check_key_unique(dom, header, rows)
        if dup:
            findings.append({"domain": dom, "rule": "GATE.002", "severity": "Error",
                             "message": f"键 {key} 重复 {dup} 条"})
        n, bad = check_iso(dom, header, rows, max_report)
        if n:
            findings.append({"domain": dom, "rule": "GATE.003", "severity": "Error",
                             "message": f"ISO 8601 非法 {n} 处", "samples": bad})
        ctmap = dict(BUILTIN_CT.get(dom, {}))
        ctmap.update((rules or {}).get(dom, {}))
        n, bad = check_ct(dom, header, rows, ctmap, max_report)
        if n:
            findings.append({"domain": dom, "rule": "GATE.004", "severity": "Error",
                             "message": f"受控术语违规 {n} 处", "samples": bad})
    for dom in missing:
        findings.append({"domain": dom, "rule": "GATE.000", "severity": "Warning",
                         "message": "请求的域未找到（跳过）"})
    return findings, len(datasets)


def main(argv=None):
    ap = argparse.ArgumentParser(description="ADaM 导入期 SDTM 受控术语/合规门禁（本地）")
    ap.add_argument("--sdtm", required=True, help="SDTM 目录（sdtm_*.csv）")
    ap.add_argument("--domains", help="限定域，逗号分隔（默认全部发现的域）")
    ap.add_argument("--rules", help="受控术语覆盖/扩充 JSON：{域:{变量:[允许值]}}")
    ap.add_argument("--report", help="findings JSON 输出路径（可选）")
    ap.add_argument("--warn-only", action="store_true", help="只警告，退出码恒 0")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.sdtm):
        print(f"ERROR --sdtm 目录不存在: {args.sdtm}", file=sys.stderr)
        return 2
    rules = {}
    if args.rules:
        try:
            with open(args.rules, encoding="utf-8") as f:
                rules = json.load(f)
        except Exception as e:
            print(f"ERROR --rules 读取失败: {e}", file=sys.stderr)
            return 2
    domains = [d.strip().upper() for d in (args.domains or "").split(",") if d.strip()] or None

    findings, n_dom = run_gate(args.sdtm, rules, domains)
    errors = [f for f in findings if f["severity"] == "Error"]
    print(f"[gate] SDTM 目录: {args.sdtm}（{n_dom} 个域）")
    for f in findings:
        print(f"  [{f['severity']}] {f['domain']} {f['rule']}: {f['message']}")
    print(f"[gate] 结论: {'PASS' if not errors else 'FAIL'}"
          f"（Error {len(errors)} / 全部 {len(findings)}）")
    if args.report:
        os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
        with open(args.report, "w", encoding="utf-8") as fo:
            json.dump({"sdtm_dir": args.sdtm, "pass": not errors,
                       "findings": findings}, fo, ensure_ascii=False, indent=2)
        print(f"[gate] 报告已写出: {args.report}")
    if errors and not args.warn_only:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
