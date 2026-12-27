#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ct-datacheck 离线 CORE 校验（Advisory）——ADaM 数据集的零依赖本地体检。

用途
----
在不访问 CDISC Library API、不需要 API key 的前提下，对 ADaM 数据集做一层
**离线 advisory 校验**，产出 `core-report.md` 风格的 Markdown 报告。
定位是"本地体检 + 提示"，**不等于** cdisc-rules-engine 的正式 CORE 校验结果，
也不能替代递交前的官方引擎运行。

参考来源
--------
- Appsilon/cdisc-case-3（对标发现日期 2026-10-12）：该项目把 ADaM CORE 校验改为
  **离线 advisory** 模式——cdisc-rules-engine v0.16.0 自带离线规则缓存，无需
  CDISC Library API key，产出 `core-report.md`。
- 本脚本为上述思路的**纯本地、零依赖**复刻：规则内置在 `OFFLINE_RULES` /
  `REQUIRED_VARS` 常量中，不读取任何外部规则库、不联网。

输入输出契约
------------
输入（`dataset: dict`）：::

    {
      "domain": "ADAE",                       # 可选，ADaM 域名
      "variables": ["STUDYID", "USUBJID"],    # 可选；缺省时从 records 推导
      "records": [                            # 也可写作 "rows"，或直接传入 list[dict]
        {"STUDYID": "X-1", "USUBJID": "01-001", "AESEQ": 1, "ASTDT": "2026-01-10",
         "AESEV": "MILD", "AVAL": 1.0}
      ],
      "options": {                            # 可选
        "studyid": "X-1",                     # 期望的 STUDYID
        "controlled_terms": {"SEX": ["M", "F"]}   # 覆盖/扩展内置受控术语集
      }
    }

输出（`validate_dataset(dataset) -> dict`）::

    {
      "advisory": true,
      "engine": "offline-core-advisory/0.1.0",
      "domain": "ADAE",
      "record_count": 1,
      "rules_evaluated": 10,
      "findings": [
        {"rule_id": "CORE-001", "severity": "ERROR", "variable": "AESEQ",
         "message": "缺少必需变量"}
      ],
      "summary": {"total": 1, "by_severity": {"ERROR": 1, "WARNING": 0, "INFO": 0},
                  "by_rule": {"CORE-001": 1}, "rules_hit": 1, "passed": false}
    }

`render_report(result) -> str` 返回 Markdown 文本（core-report.md 风格：规则数、
命中数、按 severity 分组的 findings、已执行规则清单）。
边界行为：空数据集、结构不可解析、缺字段均**不抛异常**，而是给出明确 finding。

使用示例
--------
::

    python scripts/offline_core_advisory.py --self-test
    python scripts/offline_core_advisory.py --input dataset.json --out core_report.md
    python scripts/offline_core_advisory.py --input dataset.json          # 打印到 stdout

注意
----
纯 Python 标准库实现：零第三方依赖、零网络调用、零外部数据源。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime

ENGINE = "offline-core-advisory/0.1.0"

SEVERITY_ORDER = ["ERROR", "WARNING", "INFO"]

# ---------------------------------------------------------------------------
# 内置离线规则（对应 cdisc-rules-engine 离线规则缓存的本地化子集）
# ---------------------------------------------------------------------------

OFFLINE_RULES = [
    {
        "rule_id": "CORE-001",
        "severity": "ERROR",
        "title": "缺少必需变量",
        "description": "数据集必须包含该 ADaM 域的必需变量（如 STUDYID / USUBJID 等）。",
    },
    {
        "rule_id": "CORE-002",
        "severity": "ERROR",
        "title": "USUBJID 重复",
        "description": "同一域内 USUBJID 应唯一（BDS 结构下按 PARAMCD 分组唯一）。",
    },
    {
        "rule_id": "CORE-003",
        "severity": "ERROR",
        "title": "非法域名",
        "description": "ADaM 域名应以 AD 开头、由大写字母/数字组成且长度合法。",
    },
    {
        "rule_id": "CORE-004",
        "severity": "WARNING",
        "title": "--SEQ 断号或空白",
        "description": "序号变量（如 AESEQ）在每个 USUBJID 内应从 1 连续编号且无空白。",
    },
    {
        "rule_id": "CORE-005",
        "severity": "ERROR",
        "title": "ISO 日期非法",
        "description": "--DT/--DTM/--DTC 类变量取值必须是合法 ISO 8601 日期/日期时间。",
    },
    {
        "rule_id": "CORE-006",
        "severity": "WARNING",
        "title": "受控术语值不在允许集",
        "description": "SEX / AESEV 等受控术语变量的取值应落在允许集内。",
    },
    {
        "rule_id": "CORE-007",
        "severity": "WARNING",
        "title": "AVAL 非法负值",
        "description": "AVAL 出现负值或非数值时给出提示（变化值类参数负值可能合法）。",
    },
    {
        "rule_id": "CORE-008",
        "severity": "ERROR",
        "title": "STUDYID 不一致",
        "description": "同一数据集内 STUDYID 应唯一，且与期望 STUDYID 一致。",
    },
    {
        "rule_id": "CORE-009",
        "severity": "ERROR",
        "title": "数据集为空或结构不可解析",
        "description": "输入缺少 records/rows 或记录数为 0 时给出明确提示。",
    },
    {
        "rule_id": "CORE-010",
        "severity": "ERROR",
        "title": "关键变量取值为空",
        "description": "STUDYID / USUBJID 等关键变量不得为空值。",
    },
]

RULE_INDEX = {r["rule_id"]: r for r in OFFLINE_RULES}

# 各域必需变量（离线缓存的最小必需集，可用 options 扩展）
REQUIRED_VARS = {
    "ADSL": ["STUDYID", "USUBJID", "SITEID", "AGE", "SEX"],
    "ADAE": ["STUDYID", "USUBJID", "AESEQ", "ASTDT", "AESEV"],
    "ADLB": ["STUDYID", "USUBJID", "PARAMCD", "AVAL", "ADT"],
    "ADVS": ["STUDYID", "USUBJID", "PARAMCD", "AVAL", "ADT"],
    "ADTTE": ["STUDYID", "USUBJID", "PARAMCD", "AVAL", "ADT"],
    "ADCM": ["STUDYID", "USUBJID", "CMSEQ", "ASTDT"],
    "ADEX": ["STUDYID", "USUBJID", "PARAMCD", "AVAL"],
}
DEFAULT_REQUIRED = ["STUDYID", "USUBJID"]

KNOWN_DOMAINS = set(REQUIRED_VARS) | {
    "ADMH", "ADPP", "ADPC", "ADAS", "ADQS", "ADTR", "ADRS", "ADEF",
}

# 内置受控术语允许集（可被 options["controlled_terms"] 覆盖/扩展）
DEFAULT_CT = {
    "SEX": ["M", "F", "U"],
    "AESEV": ["MILD", "MODERATE", "SEVERE"],
    "AETOXGR": ["1", "2", "3", "4", "5"],
}

DOMAIN_RE = re.compile(r"^AD[A-Z0-9]{1,6}$")
SEQ_RE = re.compile(r"^[A-Z0-9]*SEQ$")
DATE_RE = re.compile(r"^[A-Z0-9]*(DT|DTC|DTM|TM)$")


# ---------------------------------------------------------------------------
# 内部工具
# ---------------------------------------------------------------------------

def _finding(rule_id, variable, message, occurrences=1):
    """构造一条 finding（相同 finding 会合并计数并写入 message）。"""
    rule = RULE_INDEX.get(rule_id, {})
    text = message if occurrences <= 1 else "%s（共 %d 处）" % (message, occurrences)
    return {
        "rule_id": rule_id,
        "severity": rule.get("severity", "WARNING"),
        "variable": variable,
        "message": text,
    }


def _merge_findings(findings):
    """按 (rule_id, variable, message) 合并重复 finding。"""
    merged = {}
    order = []
    for f in findings:
        key = (f["rule_id"], f["variable"], f["message"])
        if key in merged:
            merged[key][1] += 1
        else:
            merged[key] = [f, 1]
            order.append(key)
    return [_finding(k[0], k[1], merged[k][0]["message"], merged[k][1]) for k in order]


def _extract_records(dataset):
    """从多种输入形态中安全提取记录列表。"""
    if isinstance(dataset, list):
        return [r for r in dataset if isinstance(r, dict)]
    if isinstance(dataset, dict):
        raw = dataset.get("records")
        if raw is None:
            raw = dataset.get("rows")
        if isinstance(raw, list):
            return [r for r in raw if isinstance(r, dict)]
        if isinstance(raw, dict):
            return [raw]
    return []


def _extract_variables(dataset, records):
    """推导变量清单：优先显式 variables，否则取所有记录键的并集（保序）。"""
    variables = []
    if isinstance(dataset, dict):
        declared = dataset.get("variables")
        if isinstance(declared, list):
            variables = [str(v) for v in declared if isinstance(v, (str, bytes))]
    for rec in records:
        for key in rec.keys():
            if key not in variables:
                variables.append(str(key))
    return variables


def _is_blank(value):
    return value is None or (isinstance(value, str) and not value.strip())


def _to_number(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def _valid_iso(value):
    """ISO 8601 校验：接受 YYYY / YYYY-MM / YYYY-MM-DD / 日期时间。"""
    s = str(value).strip()
    try:
        if "T" in s or " " in s:
            datetime.fromisoformat(s.replace("Z", "").replace(" ", "T", 1))
            return True
        if len(s) == 10:
            datetime.strptime(s, "%Y-%m-%d")
            return True
        if len(s) == 7:
            datetime.strptime(s + "-01", "%Y-%m-%d")
            return True
        if len(s) == 4:
            datetime.strptime(s + "-01-01", "%Y-%m-%d")
            return True
    except (ValueError, TypeError):
        return False
    return False


def _required_for(domain):
    if isinstance(domain, str) and domain.upper() in REQUIRED_VARS:
        return REQUIRED_VARS[domain.upper()]
    return list(DEFAULT_REQUIRED)


# ---------------------------------------------------------------------------
# 规则实现
# ---------------------------------------------------------------------------

def _check_structure(dataset, records):
    """CORE-009：数据集为空或结构不可解析。"""
    out = []
    if dataset is None:
        return [_finding("CORE-009", None, "输入为 None，无法解析数据集")]
    if not isinstance(dataset, (dict, list)):
        return [_finding(
            "CORE-009", None,
            "输入类型 %s 不可解析，期望 dict 或 list[dict]" % type(dataset).__name__)]
    if not records:
        out.append(_finding("CORE-009", None, "数据集记录数为 0，未执行记录级校验"))
    return out


def _check_domain(domain):
    """CORE-003：非法域名。"""
    if _is_blank(domain):
        return [_finding("CORE-003", "DOMAIN", "未提供 domain，无法按域校验必需变量")]
    name = str(domain).strip()
    if not DOMAIN_RE.match(name.upper()):
        return [_finding("CORE-003", "DOMAIN",
                         "域名 %r 不符合 ADaM 命名（应为 AD + 1~6 位大写字母/数字）" % name)]
    if name.upper() not in KNOWN_DOMAINS:
        return [_finding("CORE-003", "DOMAIN",
                         "域名 %r 不在已知 ADaM 域清单内，按通用规则校验" % name,
                         )]
    return []


def _check_required_vars(domain, variables):
    """CORE-001：缺少必需变量。"""
    present = {str(v).upper() for v in variables}
    return [
        _finding("CORE-001", var, "缺少必需变量")
        for var in _required_for(domain) if var not in present
    ]


def _check_usubjid(records, variables):
    """CORE-002：USUBJID 重复。"""
    out = []
    if "USUBJID" not in {str(v).upper() for v in variables}:
        return out
    paramcd_present = "PARAMCD" in {str(v).upper() for v in variables}
    seen = {}
    for idx, rec in enumerate(records):
        key = rec.get("USUBJID")
        if _is_blank(key):
            continue
        group = rec.get("PARAMCD") if paramcd_present else ""
        bucket = (str(key), str(group))
        if bucket in seen:
            out.append(_finding("CORE-002", "USUBJID",
                                "USUBJID %r 重复（第 %d 行与第 %d 行）"
                                % (str(key), seen[bucket] + 1, idx + 1)))
        else:
            seen[bucket] = idx
    return out


def _check_seq(records, variables):
    """CORE-004：--SEQ 断号或空白。"""
    out = []
    seq_vars = [str(v) for v in variables if SEQ_RE.match(str(v).upper())]
    if "USUBJID" not in {str(v).upper() for v in variables}:
        groups = {"": list(range(len(records)))}
    else:
        groups = {}
        for idx, rec in enumerate(records):
            groups.setdefault(str(rec.get("USUBJID")), []).append(idx)
    for var in seq_vars:
        for subj, idxs in groups.items():
            values = []
            blank = 0
            for idx in idxs:
                raw = records[idx].get(var)
                if _is_blank(raw):
                    blank += 1
                    continue
                num = _to_number(raw)
                if num is None:
                    out.append(_finding("CORE-004", var,
                                        "USUBJID=%s 的 %s 非数值：%r" % (subj, var, raw)))
                else:
                    values.append((int(num), idx))
            if blank:
                out.append(_finding("CORE-004", var,
                                    "USUBJID=%s 的 %s 存在空白（%d 行）" % (subj, var, blank),
                                    blank))
            if len(values) < 2:
                continue
            nums = sorted(n for n, _ in values)
            if len(set(nums)) != len(nums):
                out.append(_finding("CORE-004", var,
                                    "USUBJID=%s 的 %s 存在重复序号" % (subj, var)))
            expected = list(range(1, max(nums) + 1))
            missing = [n for n in expected if n not in set(nums)]
            if missing:
                out.append(_finding("CORE-004", var,
                                    "USUBJID=%s 的 %s 断号，缺失 %s"
                                    % (subj, var, missing[:10])))
    return out


def _check_dates(records, variables):
    """CORE-005：ISO 日期非法。"""
    out = []
    date_vars = [str(v) for v in variables if DATE_RE.match(str(v).upper())]
    for var in date_vars:
        for idx, rec in enumerate(records):
            raw = rec.get(var)
            if _is_blank(raw):
                continue
            if not _valid_iso(raw):
                out.append(_finding("CORE-005", var,
                                    "第 %d 行 %s=%r 不是合法 ISO 8601 日期" % (idx + 1, var, raw)))
    return out


def _check_controlled_terms(records, variables, options):
    """CORE-006：受控术语值不在允许集。"""
    allowed_map = dict(DEFAULT_CT)
    custom = options.get("controlled_terms") if isinstance(options, dict) else None
    if isinstance(custom, dict):
        for key, values in custom.items():
            if isinstance(values, (list, tuple, set)):
                allowed_map[str(key).upper()] = [str(v).upper() for v in values]
    present = {str(v).upper() for v in variables}
    out = []
    for var, allowed in allowed_map.items():
        if var not in present:
            continue
        upper_allowed = {str(a).upper() for a in allowed}
        for idx, rec in enumerate(records):
            raw = rec.get(var)
            if _is_blank(raw):
                continue
            if str(raw).strip().upper() not in upper_allowed:
                out.append(_finding("CORE-006", var,
                                    "第 %d 行 %s=%r 不在允许集 %s 内"
                                    % (idx + 1, var, raw, sorted(upper_allowed))))
    return out


def _check_aval(records, variables):
    """CORE-007：AVAL 非法负值 / 非数值。"""
    if "AVAL" not in {str(v).upper() for v in variables}:
        return []
    out = []
    for idx, rec in enumerate(records):
        raw = rec.get("AVAL")
        if _is_blank(raw):
            continue
        num = _to_number(raw)
        if num is None:
            out.append(_finding("CORE-007", "AVAL",
                                "第 %d 行 AVAL=%r 非数值" % (idx + 1, raw)))
        elif num < 0:
            out.append(_finding("CORE-007", "AVAL",
                                "第 %d 行 AVAL=%s 为负值" % (idx + 1, raw)))
    return out


def _check_studyid(records, variables, options):
    """CORE-008：STUDYID 不一致。"""
    out = []
    present = "STUDYID" in {str(v).upper() for v in variables}
    if present:
        distinct = []
        for rec in records:
            val = rec.get("STUDYID")
            if _is_blank(val):
                continue
            if str(val) not in distinct:
                distinct.append(str(val))
        if len(distinct) > 1:
            out.append(_finding("CORE-008", "STUDYID",
                                "数据集内存在多个 STUDYID：%s" % distinct[:5]))
    expected = options.get("studyid") if isinstance(options, dict) else None
    if expected is not None and present:
        bad = [str(r.get("STUDYID")) for r in records
               if not _is_blank(r.get("STUDYID")) and str(r.get("STUDYID")) != str(expected)]
        if bad:
            out.append(_finding("CORE-008", "STUDYID",
                                "存在与期望 STUDYID %r 不一致的取值：%s"
                                % (str(expected), sorted(set(bad))[:5]), len(bad)))
    return out


def _check_key_blanks(records, variables):
    """CORE-010：STUDYID / USUBJID 关键变量取值为空。"""
    present = {str(v).upper() for v in variables}
    out = []
    for var in ("STUDYID", "USUBJID"):
        if var not in present:
            continue
        blanks = sum(1 for r in records if _is_blank(r.get(var)))
        if blanks:
            out.append(_finding("CORE-010", var,
                                "%s 存在空值（%d 行）" % (var, blanks), blanks))
    return out


# ---------------------------------------------------------------------------
# 对外 API
# ---------------------------------------------------------------------------

def validate_dataset(dataset):
    """对传入的数据集执行离线 CORE advisory 校验。

    :param dataset: dict（或 list[dict]），契约见模块 docstring
    :returns: dict，含 findings / summary / advisory，边界输入不抛异常
    """
    records = _extract_records(dataset)
    meta = dataset if isinstance(dataset, dict) else {}
    domain = meta.get("domain")
    options = meta.get("options") if isinstance(meta.get("options"), dict) else {}
    variables = _extract_variables(meta, records)

    findings = []
    findings += _check_structure(dataset, records)
    findings += _check_domain(domain)
    findings += _check_required_vars(domain, variables)
    findings += _check_key_blanks(records, variables)
    findings += _check_usubjid(records, variables)
    findings += _check_seq(records, variables)
    findings += _check_dates(records, variables)
    findings += _check_controlled_terms(records, variables, options)
    findings += _check_aval(records, variables)
    findings += _check_studyid(records, variables, options)
    findings = _merge_findings(findings)

    by_severity = {s: 0 for s in SEVERITY_ORDER}
    by_rule = {}
    for f in findings:
        by_severity[f["severity"]] = by_severity.get(f["severity"], 0) + 1
        by_rule[f["rule_id"]] = by_rule.get(f["rule_id"], 0) + 1

    summary = {
        "total": len(findings),
        "by_severity": by_severity,
        "by_rule": by_rule,
        "rules_hit": len(by_rule),
        "passed": by_severity.get("ERROR", 0) == 0,
    }
    return {
        "advisory": True,
        "engine": ENGINE,
        "domain": domain,
        "record_count": len(records),
        "variable_count": len(variables),
        "rules_evaluated": len(OFFLINE_RULES),
        "findings": findings,
        "summary": summary,
    }


def render_report(result):
    """把 validate_dataset 的结果渲染为 core-report.md 风格 Markdown。"""
    summary = result.get("summary", {})
    by_severity = summary.get("by_severity", {})
    by_rule = summary.get("by_rule", {})
    findings = result.get("findings", [])

    lines = [
        "# ADaM CORE 离线校验报告（Advisory）",
        "",
        "> 本报告由内置离线规则缓存生成，**非** CDISC Library 在线校验结果，仅供参考，",
        "> 不能替代递交前 cdisc-rules-engine 的正式运行。",
        "",
        "## 概览",
        "",
        "| 项目 | 值 |",
        "| --- | --- |",
        "| 引擎 | %s |" % result.get("engine", ENGINE),
        "| 数据集（domain） | %s |" % (result.get("domain") or "(未提供)"),
        "| 记录数 | %s |" % result.get("record_count", 0),
        "| 变量数 | %s |" % result.get("variable_count", 0),
        "| 规则总数 | %s |" % result.get("rules_evaluated", len(OFFLINE_RULES)),
        "| 命中规则数 | %s |" % summary.get("rules_hit", 0),
        "| findings 总数 | %s |" % summary.get("total", 0),
        "| 结论 | %s |" % ("无 ERROR，可通过 advisory" if summary.get("passed")
                          else "存在 ERROR，需人工复核"),
        "",
        "## 汇总（按 severity）",
        "",
        "| Severity | Count |",
        "| --- | --- |",
    ]
    for sev in SEVERITY_ORDER:
        lines.append("| %s | %s |" % (sev, by_severity.get(sev, 0)))

    lines += ["", "## Findings", ""]
    if not findings:
        lines.append("无 findings。")
    for sev in SEVERITY_ORDER:
        group = [f for f in findings if f.get("severity") == sev]
        if not group:
            continue
        lines += ["### %s（%d）" % (sev, len(group)), ""]
        for f in group:
            lines.append("- **%s** `%s`：%s" % (
                f.get("rule_id"), f.get("variable") or "-", f.get("message")))
        lines.append("")

    lines += ["## 已执行规则", "", "| Rule ID | Severity | 标题 | 命中数 |", "| --- | --- | --- | --- |"]
    for rule in OFFLINE_RULES:
        lines.append("| %s | %s | %s | %s |" % (
            rule["rule_id"], rule["severity"], rule["title"],
            by_rule.get(rule["rule_id"], 0)))
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 自检
# ---------------------------------------------------------------------------

def _case_simple():
    dataset = {
        "domain": "ADSL",
        "records": [
            {"STUDYID": "X-1", "USUBJID": "01-001", "SITEID": "01", "AGE": 51, "SEX": "M"},
            {"STUDYID": "X-1", "USUBJID": "01-002", "SITEID": "01", "AGE": 47, "SEX": "F"},
        ],
        "options": {"studyid": "X-1"},
    }
    result = validate_dataset(dataset)
    assert result["advisory"] is True
    assert result["record_count"] == 2
    assert result["findings"] == [], result["findings"]
    assert result["summary"]["passed"] is True
    assert "无 findings" in render_report(result)


def _case_boundary():
    for bad in ({}, None, "not-a-dataset", {"domain": "ADSL", "records": []}):
        result = validate_dataset(bad)
        assert result["advisory"] is True
        assert result["findings"], "boundary input must produce findings: %r" % (bad,)
        assert result["summary"]["passed"] is False
        text = render_report(result)
        assert text.startswith("# ADaM CORE 离线校验报告")
    empty = validate_dataset({})
    rule_ids = {f["rule_id"] for f in empty["findings"]}
    assert "CORE-009" in rule_ids, rule_ids
    assert "CORE-003" in rule_ids, rule_ids
    # 缺字段的记录级输入同样不崩溃
    partial = validate_dataset({"domain": "ADLB", "records": [{"STUDYID": "X-1"}]})
    assert "CORE-001" in {f["rule_id"] for f in partial["findings"]}


def _case_complex():
    dataset = {
        "domain": "ADAE",
        "records": [
            {"STUDYID": "X-1", "USUBJID": "01-001", "AESEQ": 1, "ASTDT": "2026-13-45",
             "AESEV": "MILD", "AVAL": 1.0, "SEX": "X"},
            {"STUDYID": "X-2", "USUBJID": "01-001", "AESEQ": 3, "ASTDT": "2026-01-10",
             "AESEV": "SEVERE", "AVAL": -5},
            {"STUDYID": "X-1", "USUBJID": "01-002", "AESEQ": None, "ASTDT": "2026-02-01",
             "AESEV": "MILD", "AVAL": 0},
        ],
        "options": {"studyid": "X-1"},
    }
    result = validate_dataset(dataset)
    hit = {f["rule_id"] for f in result["findings"]}
    for expected in ("CORE-002", "CORE-004", "CORE-005", "CORE-006", "CORE-007", "CORE-008"):
        assert expected in hit, (expected, hit)
    assert result["summary"]["by_severity"]["ERROR"] > 0
    assert result["summary"]["by_severity"]["WARNING"] > 0
    assert result["summary"]["passed"] is False
    text = render_report(result)
    assert "## Findings" in text and "CORE-001" in text
    assert text.count("CORE-") >= 6
    json.dumps(result, ensure_ascii=False)


def self_test():
    cases = [("simple", _case_simple), ("boundary", _case_boundary), ("complex", _case_complex)]
    for name, fn in cases:
        fn()
        print("PASS %s" % name)
    print("ALL PASS")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(
        description="ADaM 数据集离线 CORE advisory 校验（零依赖、零网络）")
    parser.add_argument("--self-test", action="store_true",
                        help="运行内置 3 个案例的离线自检")
    parser.add_argument("--input", help="输入 dataset.json 路径")
    parser.add_argument("--out", help="输出 core-report.md 路径（缺省打印到 stdout）")
    args = parser.parse_args(argv)

    if args.self_test:
        self_test()
        return 0

    if not args.input:
        parser.error("需要 --input，或使用 --self-test")

    with open(args.input, "r", encoding="utf-8") as fh:
        dataset = json.load(fh)
    report = render_report(validate_dataset(dataset))

    if args.out:
        out_dir = os.path.dirname(os.path.abspath(args.out))
        if out_dir and not os.path.isdir(out_dir):
            os.makedirs(out_dir, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(report)
        print("written: %s (%d bytes)" % (args.out, len(report.encode("utf-8"))))
    else:
        sys.stdout.write(report + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
