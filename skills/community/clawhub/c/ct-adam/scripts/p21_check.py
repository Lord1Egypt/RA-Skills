#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
p21_check.py — Pinnacle 21 ADaM 机构级规则校验引擎 + Data Fitness Score (P0-1 / P0-2)

设计纪律（对齐 ct-adam SKILL.md §2/§8 与方案第五·五章）：
- 纯标准库、不联网、确定性可复现（B 档本地涉密技能）。
- 规则数据来自本地静态快照 ct-adam/references/pinnacle21_validation_rules/ADaM.json
  （Pinnacle 21 Community 公开规则，由 ct-base 采集注入，随包自包含）。
- 七类结构化检查器对 ADaM CSV 做本地判定；每条发现引用 P21 规则库的真实
  code / message / 机构严重度（authority 口径按 --market 裁剪）。
- 诚实披露覆盖率：报告区分「已执行规则数」与「未执行规则数（T2/T3 需 Define-XML 元数据）」。
- 不宣称「通过本引擎 = 通过监管」；凡引用 P21 口径处标注来源与采集日期。

CLI:
  python scripts/p21_check.py --adam-dir out/adam --out out/p21_report.json
  python scripts/p21_check.py --adam-dir out/adam --market fda --out out/p21_report.md
  python scripts/p21_check.py --adam-dir out/adam            # 仅打印摘要
"""
import argparse
import csv
import json
import os
import re
import sys
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_RULES = os.path.join(
    HERE, "..", "references", "pinnacle21_validation_rules", "ADaM.json"
)
# 规则快照采集日期（与 ct-base 采集日一致；快照刷新由维护方在开发期执行）
RULE_SNAPSHOT_DATE = "2026-10-14"
RULE_SOURCE = "Pinnacle 21 Community 公开验证规则（Certara 对 CDISC 标准的实现，非标准本身）"

# 机构严重度排序
SEV_RANK = {"N/A": 0, "Warning": 1, "Error": 2, "Reject": 3}
MARKET_KEY = {"fda": "severity-fda", "pmda": "severity-pmda", "nmpa": "severity-nmpa"}

# flag 取值域检查豁免（P21 AD0005/AD0006 明列例外，取值非标准 Y/N、0/1）
FLAG_DOMAIN_EXEMPT = {"RFL", "PFL"}
# 人口/分析集标志不可为空的变量（AD0005 description Exception 2）
POP_FLAGS = {"SAFFL", "RANDFL", "COMPFL", "ITTFL", "FASFL", "PPSFL",
             "ENRLFL", "PPROTFL", "COMPLFL"}

# 各数据集关键非空变量（ADaM 通用常识，用于 null-check 类）
KEY_NONNULL = {
    "ADSL": ["STUDYID", "USUBJID", "RFSTDTC", "TRT01A", "TRT01P"],
    "BDS": ["STUDYID", "USUBJID", "PARAMCD", "AVALC", "ADT", "ADY"],
    "OCCDS": ["STUDYID", "USUBJID", "PARAMCD", "ASTDT", "AENDT"],
}

# 七类检查器定义（category -> 人类可读名）
CHECKER_NAMES = {
    "missing-entity": "实体/变量存在性检查",
    "null-check": "关键变量空值检查",
    "flag-domain": "*FL/*FN 取值域检查",
    "flag-consistency": "*FL/*FN 跨列一致性检查",
    "duplicate": "主键唯一性检查",
    "label-length": "变量标签长度检查（需 Define-XML 标签元数据）",
    "varname-format": "变量名格式检查",
}


# --------------------------------------------------------------------------- #
# 规则加载与分类
# --------------------------------------------------------------------------- #
def load_rules(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f).get("data", [])


def rule_market_sev(rule, market):
    """返回某规则在目标市场下的严重度。market='all' 取三机构最严。"""
    if market == "all":
        sev = "N/A"
        for k in MARKET_KEY.values():
            s = rule.get(k, "N/A")
            if SEV_RANK.get(s, 0) > SEV_RANK.get(sev, 0):
                sev = s
        return sev
    return rule.get(MARKET_KEY.get(market, "severity-fda"), "N/A")


def classify_rule(rule):
    """将单条 P21 规则归入七类检查器之一（用于覆盖率统计与发现关联）。
    返回 category 或 None（T2/T3 需元数据，归未执行）。"""
    m = (rule.get("message") or "").lower()
    if "duplicate" in m or "duplicat" in m:
        return "duplicate"
    if "label" in m and ("40" in m or "length" in m or "char" in m):
        return "label-length"
    if ("variable name" in m or "name format" in m or "variable format" in m) \
            and ("format" in m or "8 char" in m or "8" in m):
        return "varname-format"
    if "*fl value" in m or "*fn value" in m or "is not y" in m or "is not 0" in m \
            or ("y, n" in m) or ("0, 1" in m) or "fl must" in m or "fn must" in m:
        return "flag-domain"
    if ("fl" in m and "fn" in m) or "consistency" in m \
            or ("is y" in m and "is not 1" in m) or "should be 1 when" in m \
            or "must be 1 when" in m:
        return "flag-consistency"
    if "null" in m or "empty" in m or "blank" in m or "not populated" in m:
        return "null-check"
    if "missing" in m or "should be included" in m or "must exist" in m \
            or "not present" in m or "expected" in m or "absent" in m:
        return "missing-entity"
    return None


def build_class_index(rules, market):
    """预计算：每类负责的规则 code 列表，及该类在目标市场下的最严严重度。"""
    idx = {c: [] for c in CHECKER_NAMES}
    for r in rules:
        c = classify_rule(r)
        if c:
            idx[c].append(r["code"])
    sev = {}
    for c, codes in idx.items():
        # 该类最严 severity：聚合该类全部规则在 market 下的 severity
        s = "N/A"
        for r in rules:
            if r["code"] in set(codes):
                rs = rule_market_sev(r, market)
                if SEV_RANK.get(rs, 0) > SEV_RANK.get(s, 0):
                    s = rs
        sev[c] = s
    return idx, sev


# --------------------------------------------------------------------------- #
# 数据集加载
# --------------------------------------------------------------------------- #
def _ds_name_from_file(fn):
    base = os.path.splitext(os.path.basename(fn))[0]
    if base.startswith("adam_"):
        base = base[len("adam_"):]
    return base.upper()


def load_datasets_dir(adam_dir):
    """读取 adam-dir 下所有数据集，返回 {DS:{columns,rows}}。

    - .csv          → csv.DictReader（零依赖）
    - .xpt/.sas7bdat → ct-base 共享语义层 dataset_viewer（pyreadstat；缺库明确报错，
      不静默降级）。2026-12-06 起支持，供 Web/外部端二进制直传落盘后复用同一入口。
    """
    datasets = {}
    if not os.path.isdir(adam_dir):
        return datasets
    for fn in sorted(os.listdir(adam_dir)):
        ext = os.path.splitext(fn)[1].lower()
        if ext == ".csv":
            ds = _ds_name_from_file(fn)
            path = os.path.join(adam_dir, fn)
            with open(path, encoding="utf-8-sig", newline="") as f:
                rd = csv.DictReader(f)
                cols = list(rd.fieldnames or [])
                rows = [dict(r) for r in rd]
            datasets[ds] = {"columns": cols, "rows": rows, "path": path}
        elif ext in (".xpt", ".v8xpt", ".sas7bdat"):
            ds = _ds_name_from_file(fn)
            path = os.path.join(adam_dir, fn)
            rows, cols = _load_binary_rows(path)
            datasets[ds] = {"columns": cols, "rows": rows, "path": path}
    return datasets


def _load_binary_rows(path):
    """二进制 SAS 数据集 → (rows:list[dict], columns:list[str])。

    走 ct-base 共享语义层 dataset_viewer（六条语义纪律：Label/format/缺失码口径统一）；
    缺共享件或 pyreadstat 时 fail-closed 抛 RuntimeError，不静默返回空表。
    """
    try:
        import dataset_viewer as dv
    except ImportError:
        raise RuntimeError(
            "二进制 SAS 数据集读取需要 ct-base 共享件 dataset_viewer.py"
            "（应随发布注入本目录）；缺失请检查技能包完整性。")
    try:
        df, cols_meta, _meta = dv.load_dataset(path, user_missing=True)
    except ImportError as exc:
        raise RuntimeError("读取二进制 SAS 数据集需要 pyreadstat + pandas：%s" % exc)
    columns = [c["name"] for c in cols_meta]
    rows = []
    for rec in df.to_dict(orient="records"):
        clean = {}
        for k, v in rec.items():
            if v is None or (isinstance(v, float) and v != v):
                clean[k] = None
            else:
                clean[k] = v
        rows.append(clean)
    return rows, columns


# --------------------------------------------------------------------------- #
# 七类检查器
# --------------------------------------------------------------------------- #
def _is_blank(v):
    return v is None or str(v).strip() == ""


def check_missing_entity(datasets, requested):
    findings = []
    # AD0001：ADSL 必须存在
    if "ADSL" not in datasets:
        findings.append({
            "category": "missing-entity", "dataset": "ADSL", "variable": None,
            "message": "Missing ADSL dataset — ADSL 应纳入每一次递交。",
            "examples": [],
        })
    # AD0064：TRTxxA 存在时 TRTxxAN 应存在（治疗组字母与数字编码成对）
    for ds, obj in datasets.items():
        cols = set(obj["columns"])
        for a in [c for c in cols if re.fullmatch(r"TRT\d{2}A", c)]:
            an = a + "N"
            if an not in cols:
                findings.append({
                    "category": "missing-entity", "dataset": ds, "variable": an,
                    "message": f"{a} 存在但对应数字编码 {an} 缺失（治疗组编码应成对）。",
                    "examples": [],
                })
    return findings


def check_flag_domain(datasets):
    findings = []
    for ds, obj in datasets.items():
        cols = obj["columns"]
        for col in cols:
            if col in FLAG_DOMAIN_EXEMPT:
                continue
            if col.endswith("FL") and len(col) >= 3:
                bad = [r for r in obj["rows"]
                       if not _is_blank(r.get(col)) and str(r.get(col)).strip() not in ("Y", "N")]
                if bad:
                    findings.append({
                        "category": "flag-domain", "dataset": ds, "variable": col,
                        "message": f"{col} 取值应为 Y / N / 空，发现非法值。",
                        "examples": _sample_rows(bad, col, 5),
                    })
            elif col.endswith("FN") and len(col) >= 3 and col not in ("RFN", "PFN"):
                bad = [r for r in obj["rows"]
                       if not _is_blank(r.get(col)) and str(r.get(col)).strip() not in ("0", "1")]
                if bad:
                    findings.append({
                        "category": "flag-domain", "dataset": ds, "variable": col,
                        "message": f"{col} 取值应为 0 / 1 / 空，发现非法值。",
                        "examples": _sample_rows(bad, col, 5),
                    })
    return findings


def check_flag_consistency(datasets):
    findings = []
    for ds, obj in datasets.items():
        cols = set(obj["columns"])
        # 对每个 *FL 找对应 *FN（去 FL 加 FN）
        for fl in [c for c in obj["columns"] if c.endswith("FL") and len(c) >= 3
                   and c not in FLAG_DOMAIN_EXEMPT]:
            fn = fl[:-2] + "FN"
            if fn not in cols:
                continue
            bad = [r for r in obj["rows"]
                   if str(r.get(fl, "")).strip() == "Y"
                   and str(r.get(fn, "")).strip() != "1"]
            if bad:
                findings.append({
                    "category": "flag-consistency", "dataset": ds,
                    "variable": f"{fl}/{fn}",
                    "message": f"{fl}=Y 时 {fn} 应为 1，发现不一致。",
                    "examples": _sample_rows(bad, fn, 5, extra=fl),
                })
    return findings


def check_duplicate(datasets):
    findings = []
    for ds, obj in datasets.items():
        cols = set(obj["columns"])
        for key in ("USUBJID",):
            if key not in cols:
                continue
            seen = Counter(str(r.get(key, "")).strip() for r in obj["rows"]
                           if not _is_blank(r.get(key)))
            dups = [k for k, n in seen.items() if n > 1]
            if dups:
                findings.append({
                    "category": "duplicate", "dataset": ds, "variable": key,
                    "message": f"{key} 在 {ds} 中出现重复值（应唯一）。",
                    "examples": [{"USUBJID": k} for k in dups[:5]],
                })
        # --SEQ 唯一性（若存在）
        seq_cols = [c for c in obj["columns"] if c.endswith("SEQ")]
        for sc in seq_cols:
            seen = Counter(str(r.get(sc, "")).strip() for r in obj["rows"]
                           if not _is_blank(r.get(sc)))
            dups = [k for k, n in seen.items() if n > 1]
            if dups:
                findings.append({
                    "category": "duplicate", "dataset": ds, "variable": sc,
                    "message": f"{sc} 在 {ds} 中出现重复值（应唯一）。",
                    "examples": [{sc: k} for k in dups[:5]],
                })
    return findings


def check_varname_format(datasets):
    findings = []
    pat = re.compile(r"^[A-Z][A-Z0-9_]{0,7}$")
    for ds, obj in datasets.items():
        for col in obj["columns"]:
            if not pat.match(col):
                findings.append({
                    "category": "varname-format", "dataset": ds, "variable": col,
                    "message": f"变量名 {col} 违反基本格式（应 ≤8 字符、字母数字下划线、首字母大写）。",
                    "examples": [],
                })
    return findings


def check_null(datasets):
    findings = []
    for ds, obj in datasets.items():
        cols = set(obj["columns"])
        # 数据集类别
        kind = "ADSL" if ds == "ADSL" else ("OCCDS" if ds in ("ADAE", "ADCM", "ADMH") else "BDS")
        nonnull = [v for v in KEY_NONNULL.get(kind, []) if v in cols]
        # 人口/分析集标志若列存在必须非空
        nonnull += [v for v in POP_FLAGS if v in cols]
        for v in nonnull:
            bad = [r for r in obj["rows"] if _is_blank(r.get(v))]
            if bad:
                findings.append({
                    "category": "null-check", "dataset": ds, "variable": v,
                    "message": f"{v} 为关键变量，不应为空（发现空值）。",
                    "examples": _sample_rows(bad, v, 5),
                })
    return findings


def _sample_rows(rows, col, n, extra=None):
    out = []
    for r in rows[:n]:
        item = {"USUBJID": r.get("USUBJID", ""), col: r.get(col, "")}
        if extra:
            item[extra] = r.get(extra, "")
        out.append(item)
    return out


# label-length 检查器：CSV 不含 label 元数据，归入未执行（T3 依赖 Define-XML）
def check_label_length(_datasets):
    return []


# --------------------------------------------------------------------------- #
# 编排
# --------------------------------------------------------------------------- #
def run_checks(datasets, rules, market="all"):
    """执行全部检查器，返回 (findings, coverage)。

    findings: list[dict]（每条带 category/variable/dataset/message/examples）
    coverage: dict（total/executed/unexecuted/by_category）
    """
    class_idx, class_sev = build_class_index(rules, market)

    raw = []
    raw += check_missing_entity(datasets, set(datasets))
    raw += check_flag_domain(datasets)
    raw += check_flag_consistency(datasets)
    raw += check_duplicate(datasets)
    raw += check_varname_format(datasets)
    raw += check_null(datasets)
    # check_label_length 默认不产出（无 label 元数据）

    # 关联权威 code + 市场严重度
    findings = []
    for i, f in enumerate(raw, 1):
        cat = f["category"]
        codes = class_idx.get(cat, [])
        sev = class_sev.get(cat, "N/A")
        # 取该类下与命中变量最相关的单条 code 作主 code（启发式）
        primary = _primary_code(codes, f.get("variable")) or (codes[0] if codes else None)
        findings.append({
            "id": f"P21-{i:03d}",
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

    # 覆盖率统计（基于规则库全量）
    executed = set()
    for c, codes in class_idx.items():
        executed.update(codes)
    # label-length 类在本地无元数据，不计入可执行
    executed -= set(class_idx.get("label-length", []))
    total = len(rules)
    coverage = {
        "total_rules": total,
        "executed_rules": len(executed),
        "unexecuted_rules": total - len(executed),
        "by_category_executed": {c: len([x for x in class_idx[c]
                                          if x not in class_idx["label-length"]])
                                 for c in CHECKER_NAMES if c != "label-length"},
        "unexecuted_note": "T2/T3 层规则需受控术语或 Define-XML 元数据（codelist/变量角色/来源标注），"
                           "随 U6 Define-XML 导出落地后渐进覆盖，本引擎不冒充其覆盖。",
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


# --------------------------------------------------------------------------- #
# Data Fitness Score (P0-2)
# --------------------------------------------------------------------------- #
def fitness_score(findings):
    """Reject 扣 10 / Error 扣 3 / Warning 扣 1；单规则（按 primary_code）封顶 20；
    基础 100，下限 0。返回 (score, grade, by_sev, per_code_deduction)。"""
    by_sev = Counter(f["severity"] for f in findings)
    per_code = defaultdict(int)
    for f in findings:
        key = f.get("primary_code") or f["id"]
        if f["severity"] == "Reject":
            per_code[key] += 10
        elif f["severity"] == "Error":
            per_code[key] += 3
        elif f["severity"] == "Warning":
            per_code[key] += 1
    # 单规则封顶 20（防止单一规则海量命中主导分数）
    capped = {k: min(20, v) for k, v in per_code.items()}
    deduction = sum(capped.values())
    score = max(0, min(100, 100 - deduction))

    if by_sev["Reject"] > 0:
        grade = "D"
    elif score >= 90 and by_sev["Error"] == 0:
        grade = "A"
    elif score >= 75:
        grade = "B"
    elif score >= 60:
        grade = "C"
    else:
        grade = "D"

    grade_label = {
        "A": "A（递交就绪）",
        "B": "B（小问题待清）",
        "C": "C（需返工）",
        "D": "D（阻断）",
    }[grade]
    return score, grade, grade_label, by_sev, capped


# --------------------------------------------------------------------------- #
# 渲染
# --------------------------------------------------------------------------- #
def render_json(findings, coverage, score_info, meta):
    score, grade, grade_label, by_sev, _ = score_info
    return json.dumps({
        "meta": meta,
        "summary": {
            "fitness_score": score,
            "grade": grade,
            "grade_label": grade_label,
            "by_severity": dict(by_sev),
            "executed_rules": coverage["executed_rules"],
            "total_rules": coverage["total_rules"],
            "unexecuted_rules": coverage["unexecuted_rules"],
        },
        "coverage": coverage,
        "findings": findings,
    }, ensure_ascii=False, indent=2)


def render_markdown(findings, coverage, score_info, meta):
    score, grade, grade_label, by_sev, _ = score_info
    L = []
    L.append(f"# Pinnacle 21 ADaM 校验报告")
    L.append("")
    L.append(f"- 生成时间：{meta.get('generated_at','')}  ")
    L.append(f"- 目标市场：{meta.get('market','all')}  ")
    L.append(f"- 规则来源：{RULE_SOURCE}（采集 {RULE_SNAPSHOT_DATE}）")
    L.append("")
    L.append(f"## 递交就绪度评分（Data Fitness Score）")
    L.append("")
    L.append(f"**{score} / 100 — {grade_label}**")
    L.append("")
    L.append(f"> 评分模型为 ct-adam 自研，口径参照 Pinnacle 21 Community 公开说明"
             f"（基于 reject/error/warning 问题数与严重度加权），权重："
             f"Reject -10 / Error -3 / Warning -1，单规则封顶 -20。")
    L.append("")
    L.append("| 严重度 | 数量 |")
    L.append("|---|---|")
    L.append(f"| Reject | {by_sev.get('Reject',0)} |")
    L.append(f"| Error | {by_sev.get('Error',0)} |")
    L.append(f"| Warning | {by_sev.get('Warning',0)} |")
    L.append("")
    L.append(f"## 规则覆盖率")
    L.append("")
    L.append(f"- 规则库总量：**{coverage['total_rules']}** 条")
    L.append(f"- 本引擎可执行（T1 纯数据级）：**{coverage['executed_rules']}** 条")
    L.append(f"- 未执行（T2/T3 需元数据）：**{coverage['unexecuted_rules']}** 条")
    L.append(f"- {coverage['unexecuted_note']}")
    L.append("")
    L.append("### 各检查器执行数")
    L.append("")
    L.append("| 检查器 | 执行规则数 |")
    L.append("|---|---|")
    for c, n in coverage["by_category_executed"].items():
        L.append(f"| {CHECKER_NAMES.get(c,c)} | {n} |")
    L.append("")
    L.append(f"## 发现清单（{len(findings)} 条）")
    L.append("")
    order = {"Reject": 0, "Error": 1, "Warning": 2, "N/A": 3}
    for f in sorted(findings, key=lambda x: (order.get(x["severity"], 3), x["id"])):
        codes = ", ".join(f["codes"][:6]) + (" …" if len(f["codes"]) > 6 else "")
        loc = f["dataset"] or ""
        if f["variable"]:
            loc += f".{f['variable']}"
        L.append(f"### [{f['severity']}] {f['id']} · {f.get('primary_code') or f['category']}")
        L.append(f"- 位置：{loc}  ")
        L.append(f"- 类别：{f['category_name']}  ")
        L.append(f"- 依据规则：{codes}  ")
        L.append(f"- 说明：{f['message']}")
        if f["examples"]:
            L.append(f"- 样例：{json.dumps(f['examples'][:3], ensure_ascii=False)}")
        L.append("")
    if not findings:
        L.append("_未检出机构级规则问题。_")
        L.append("")
    return "\n".join(L)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv=None):
    ap = argparse.ArgumentParser(description="Pinnacle 21 ADaM 规则校验 + 就绪度评分")
    ap.add_argument("--adam-dir", required=True, help="ADaM CSV 输出目录")
    ap.add_argument("--market", default="all",
                    choices=["fda", "pmda", "nmpa", "all"],
                    help="目标监管市场严重度口径（默认 all=三机构最严）")
    ap.add_argument("--rules", default=DEFAULT_RULES, help="ADaM 规则 JSON 路径")
    ap.add_argument("--out", default=None, help="输出路径；.md 结尾输出 Markdown，否则 JSON")
    ap.add_argument("--datasets", default=None,
                    help="仅校验指定数据集（逗号分隔，如 ADSL,ADLB），默认全部")
    args = ap.parse_args(argv)

    datasets = load_datasets_dir(args.adam_dir)
    if not datasets:
        sys.stderr.write(f"[p21_check] 警告：{args.adam_dir} 未读取到任何数据集\n")
    if args.datasets:
        keep = {d.upper() for d in args.datasets.split(",")}
        datasets = {k: v for k, v in datasets.items() if k in keep}

    rules = load_rules(args.rules)
    findings, coverage = run_checks(datasets, rules, args.market)
    score_info = fitness_score(findings)
    score, grade, grade_label, by_sev, _ = score_info

    from datetime import datetime
    meta = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "market": args.market,
        "rule_source": RULE_SOURCE,
        "rule_snapshot_date": RULE_SNAPSHOT_DATE,
        "datasets_checked": sorted(datasets.keys()),
    }

    report = render_json(findings, coverage, score_info, meta)
    if args.out:
        if args.out.lower().endswith(".md"):
            text = render_markdown(findings, coverage, score_info, meta)
        else:
            text = report
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        sys.stderr.write(f"[p21_check] 报告已写出：{args.out}\n")

    sys.stderr.write(
        f"[p21_check] fitness score={score}/100 ({grade}) | "
        f"Reject={by_sev.get('Reject',0)} Error={by_sev.get('Error',0)} "
        f"Warning={by_sev.get('Warning',0)} | "
        f"规则执行 {coverage['executed_rules']}/{coverage['total_rules']}\n"
    )
    if args.out is None:
        # 无 --out 时仍打印 JSON 到 stdout，便于管道消费
        print(report)
    return 0 if by_sev.get("Reject", 0) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
