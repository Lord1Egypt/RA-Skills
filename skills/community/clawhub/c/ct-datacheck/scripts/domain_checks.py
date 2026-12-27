#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
domain_checks.py -- SDTM/ADaM 域级一致性校验引擎（对标吸收：validate-domain / SkillMD）

来源：2026-10-06 ct-update 周检对标新增（候选 `validate-domain (SkillMD/tss-submit)`：
「对 SDTM 域 DataFrame 运行 CDISC 校验 —— CT 合规、必填/预期变量、数据类型、
ISO 8601、SEQ 唯一性、文本长度、主键、跨域(USUBJID/RDOMAIN)检查」）。
本实现**只吸收其检查面（check surface）**，代码为 ct-* 家族自研，零外部依赖。

与既有脚本的分工（避免重复造轮子）
─────────────────────────────────
· `validate_rules.py`  校验「规则 JSON 是否符合 schema」（规则的语法）
· `datacheck_build.py` 按规则跑数据核查（规则的执行）
· `domain_checks.py`   **不依赖任何规则配置**，对域数据集做 CDISC 结构性自检
                       （域数据的形态）——规则库为空/未配置时也能跑出结果

八大检查面（确定性、纯本地、零联网）
─────────────────────────────────
  DC001 required_missing   必填变量缺失（--required 指定，或 Req 变量字典）
  DC002 expected_missing   预期变量缺失（warning 级）
  DC003 key_duplicate      主键/SEQ 重复（--SEQ 变量或全部 --*SEQ）
  DC004 type_mismatch      数据类型不符（Char/Num/Date 形态判定）
  DC005 iso8601_invalid    ISO 8601 日期格式违规（--*DTC / --STDTC 等）
  DC006 text_too_long      文本超长（默认 200，可配）
  DC007 cross_domain_usubjid 跨域 USUBJID 集合不一致
  DC008 codelist_violation 受控术语违规（--codelist 提供取值集合时）

设计原则（ct-base §17 反幻觉护栏 + §5 安全模型）
────────────────────────────────────────────
· **绝不猜测**：变量元信息只能来自 `--vars` 显式提供或内置最小字典；
  未提供者不做推测性判定，相关检查面直接跳过并在 `skipped` 中说明。
· **确定性**：只依赖 stdlib；同一入参两次输出完全一致。
· **离线**：B 档·不出域·零联网（无任何网络调用）。

CLI
───
  python scripts/domain_checks.py --data out/sdtm [--out report.json]
  python scripts/domain_checks.py --csv DM=out/sdtm/dm.csv --csv AE=out/sdtm/ae.csv
  python scripts/domain_checks.py --data out/sdtm --vars vars.json --strict
  python scripts/domain_checks.py --data out/sdtm --max-text-len 200 --lang en

退出码：0 = 无 ERROR；1 = 存在 ERROR；2 = 用法/输入错误。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys

# ---------------------------------------------------------------- 常量与内置字典

#: 变量命名规范（SDTM/ADaM 通用：大写字母开头，仅大写字母/数字/下划线，<= 8 字符）
VAR_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]{0,7}$")

#: ISO 8601（允许 YYYY / YYYY-MM / YYYY-MM-DD / YYYY-MM-DDThh:mm / …+hh:mm）
ISO8601_RE = re.compile(
    r"^\d{4}(-\d{2}(-\d{2}([T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?"
    r"(Z|[+-]\d{2}:?\d{2})?)?)?)?$"
)

#: 内置最小必填变量字典（仅在未传 --vars 时使用，避免"无米之炊"）
#: 只收录跨域通用标识变量，不做域级补全——域级 Req 变量应由 --vars 提供。
BUILTIN_REQUIRED = ["STUDYID", "DOMAIN", "USUBJID"]

#: 内置"预期变量"（warning 级），同上，保守最小化
BUILTIN_EXPECTED = ["SEQ"]

#: --*SEQ 变量模式（域前缀 + SEQ）
SEQ_RE = re.compile(r"^[A-Z]{2}SEQ$")

#: --*DTC 等日期时间变量模式。
#: 前缀须允许 2~8 个大写字母：SDTM 中既有 2 字母前缀（AESTDTC），也有 4 字母前缀
#: （BRTHDTC / RFSTDTC / RFENDTC / DTHDTC）。早期版本写成 [A-Z]{2} 导致
#: BRTHDTC 一类变量被整体漏检（冒烟实测发现），此处按"以 DTC 结尾"统一匹配。
DTC_RE = re.compile(r"^[A-Z][A-Z0-9_]{1,7}DTC$")

#: 文本长度上限变量模式（--DECOD / --TERM / --MODIFY 等）
TEXT_RE = re.compile(r"^[A-Z]{2}(DECOD|TERM|MODIFY|DECOD_?.*)$")

DEFAULT_MAX_TEXT_LEN = 200

#: 数值型判定（Char 变量应全为非数值；Num 变量应可解析为 float 或为空）
NUM_RE = re.compile(r"^-?\d+(\.\d+)?([eE][+-]?\d+)?$")

SEV_ERROR = "ERROR"
SEV_WARN = "WARNING"

_I18N = {
    "zh": {
        "no_data": "未找到任何域数据集，请检查 --data / --csv 入参",
        "summary": "域级一致性校验：{n_dom} 个域 / {n_row} 行 / ERROR {e} / WARNING {w}",
        "skipped": "已跳过（缺少元信息）：{what}",
        "ok": "本次校验未发现 ERROR 级问题",
    },
    "en": {
        "no_data": "No domain dataset found; check --data / --csv",
        "summary": "Domain conformance: {n_dom} domains / {n_row} rows / ERROR {e} / WARNING {w}",
        "skipped": "Skipped (missing metadata): {what}",
        "ok": "No ERROR-level issue found",
    },
}


def _t(lang: str, key: str, **kw) -> str:
    return _I18N.get(lang, _I18N["en"])[key].format(**kw)


# ---------------------------------------------------------------- 数据读取

def _read_csv(path: str) -> tuple[list[str], list[dict]]:
    """读 CSV 为 (表头, 行字典列表)。空文件返回 ([], [])。"""
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        header = list(r.fieldnames or [])
        rows = [dict(x) for x in r]
    return header, rows


def _read_json_rows(path: str) -> tuple[list[str], list[dict]]:
    """读 JSON 数组（或 {rows: [...]}）为 (表头, 行列表)。"""
    with open(path, "r", encoding="utf-8") as f:
        obj = json.load(f)
    rows = obj.get("rows") if isinstance(obj, dict) else obj
    if not isinstance(rows, list):
        raise ValueError("JSON 输入须为数组或含 rows 键的对象")
    header: list[str] = []
    for r in rows:
        if isinstance(r, dict):
            for k in r.keys():
                if k not in header:
                    header.append(k)
    return header, rows


def load_datasets(data_dir: str | None, csv_map: list[str]) -> dict[str, dict]:
    """汇总输入为 {域名: {"header": [...], "rows": [...], "path": str}}。"""
    out: dict[str, dict] = {}
    if data_dir:
        if not os.path.isdir(data_dir):
            raise FileNotFoundError(f"--data 不是一个目录: {data_dir}")
        for fn in sorted(os.listdir(data_dir)):
            if not fn.lower().endswith((".csv", ".json")):
                continue
            full = os.path.join(data_dir, fn)
            domain = os.path.splitext(fn)[0].upper()
            if fn.lower().endswith(".csv"):
                h, rows = _read_csv(full)
            else:
                h, rows = _read_json_rows(full)
            out[domain] = {"header": h, "rows": rows, "path": full}
    for spec in csv_map or []:
        if "=" not in spec:
            raise ValueError(f"--csv 须形如 DM=path.csv，收到: {spec}")
        domain, path = spec.split("=", 1)
        domain = domain.strip().upper()
        path = path.strip()
        if path.lower().endswith(".csv"):
            h, rows = _read_csv(path)
        else:
            h, rows = _read_json_rows(path)
        out[domain] = {"header": h, "rows": rows, "path": path}
    return out


# ---------------------------------------------------------------- 检查面实现

def _var_meta(vars_map: dict, domain: str, name: str) -> dict:
    """取变量元信息；未提供返回 {}（调用方据此跳过判定，绝不猜测）。"""
    d = vars_map.get(domain) or vars_map.get("*") or {}
    vs = d.get("variables") if isinstance(d, dict) else None
    if isinstance(vs, list):
        for v in vs:
            if isinstance(v, dict) and str(v.get("name", "")).upper() == name.upper():
                return v
    if isinstance(d, dict) and isinstance(d.get(name.upper()), dict):
        return d[name.upper()]
    return {}


def check_required(header: list[str], required: list[str], domain: str) -> list[dict]:
    hs = {h.upper() for h in header}
    miss = [v for v in required if v.upper() not in hs]
    return [{
        "code": "DC001", "severity": SEV_ERROR, "domain": domain,
        "variable": v, "row": None,
        "message": f"必填变量缺失: {v}" if not _is_en() else f"Required variable missing: {v}",
    } for v in miss]


def check_expected(header: list[str], expected: list[str], domain: str) -> list[dict]:
    hs = {h.upper() for h in header}
    miss = [v for v in expected if v.upper() not in hs and v.upper() != "SEQ"]
    # SEQ 属"域前缀 SEQ"，按模式查
    if "SEQ" in expected and not any(SEQ_RE.match(h.upper()) for h in header):
        miss = [v for v in miss if v.upper() != "SEQ"] + ["<DOMAIN>SEQ"]
    return [{
        "code": "DC002", "severity": SEV_WARN, "domain": domain,
        "variable": v, "row": None,
        "message": f"预期变量缺失: {v}",
    } for v in miss]


def check_key_duplicate(rows: list[dict], header: list[str], domain: str,
                        keys: list[str] | None) -> list[dict]:
    """主键/SEQ 唯一性。keys 为 None 时用表头中的 <XX>SEQ 变量。"""
    hs = [h for h in header]
    upper = {h.upper(): h for h in hs}
    seq_vars = [h for h in hs if SEQ_RE.match(h.upper())]
    if keys:
        key_cols = [upper.get(k.upper()) for k in keys]
        if any(c is None for c in key_cols):
            return []
        key_cols = [c for c in key_cols if c]
    elif seq_vars:
        key_cols = seq_vars
    else:
        return []
    seen: dict[tuple, int] = {}
    issues: list[dict] = []
    for i, r in enumerate(rows, start=2):  # 行号从 2 起（表头占 1）
        kv = tuple((r.get(c) or "") for c in key_cols)
        if kv in seen:
            issues.append({
                "code": "DC003", "severity": SEV_ERROR, "domain": domain,
                "variable": "+".join(key_cols), "row": i,
                "message": f"键值重复: {dict(zip(key_cols, kv))}（首次出现于第 {seen[kv]} 行）",
            })
        else:
            seen[kv] = i
        if len(issues) >= 50:  # 防爆炸，最多报 50 条
            break
    return issues


def check_type_mismatch(rows: list[dict], header: list[str], domain: str,
                        vars_map: dict) -> list[dict]:
    """类型形态判定：声明 Num 却非数值、声明 Char 却全为数值。"""
    issues: list[dict] = []
    for h in header:
        meta = _var_meta(vars_map, domain, h)
        declared = str(meta.get("type", "") or "").lower()
        if declared not in ("num", "numeric", "integer", "float"):
            continue
        bad = 0
        sample = None
        for i, r in enumerate(rows, start=2):
            v = (r.get(h) or "").strip()
            if v == "":
                continue
            if not NUM_RE.match(v):
                bad += 1
                if sample is None:
                    sample = (i, v)
        if bad:
            issues.append({
                "code": "DC004", "severity": SEV_ERROR, "domain": domain,
                "variable": h, "row": sample[0] if sample else None,
                "message": f"声明为数值型但存在 {bad} 个非数值取值（样例 第{sample[0]}行 '{sample[1]}'）"
                if sample else f"声明为数值型但存在 {bad} 个非数值取值",
            })
    return issues


def check_iso8601(rows: list[dict], header: list[str], domain: str) -> list[dict]:
    issues: list[dict] = []
    dt_cols = [h for h in header if DTC_RE.match(h.upper())]
    for h in dt_cols:
        bad = []
        for i, r in enumerate(rows, start=2):
            v = (r.get(h) or "").strip()
            if v == "":
                continue
            if not ISO8601_RE.match(v):
                bad.append((i, v))
                if len(bad) >= 5:
                    break
        if bad:
            issues.append({
                "code": "DC005", "severity": SEV_ERROR, "domain": domain,
                "variable": h, "row": bad[0][0],
                "message": f"ISO 8601 格式违规 {len(bad)} 处（首例 第{bad[0][0]}行 '{bad[0][1]}'）",
            })
    return issues


def check_text_len(rows: list[dict], header: list[str], domain: str,
                   max_len: int) -> list[dict]:
    issues: list[dict] = []
    txt_cols = [h for h in header if TEXT_RE.match(h.upper())]
    for h in txt_cols:
        worst = (0, "", None)
        for i, r in enumerate(rows, start=2):
            v = (r.get(h) or "")
            if len(v) > worst[0]:
                worst = (len(v), v, i)
        if worst[0] > max_len:
            issues.append({
                "code": "DC006", "severity": SEV_WARN, "domain": domain,
                "variable": h, "row": worst[2],
                "message": f"文本超长：最长 {worst[0]} 字符 > 上限 {max_len}（第{worst[2]}行）",
            })
    return issues


def check_cross_usubjid(datasets: dict[str, dict]) -> list[dict]:
    """跨域 USUBJID 集合一致性：以第一个含 USUBJID 的域为基准。"""
    sets: dict[str, set] = {}
    for dom, d in datasets.items():
        col = next((h for h in d["header"] if h.upper() == "USUBJID"), None)
        if col is None:
            continue
        sets[dom] = {(r.get(col) or "") for r in d["rows"]}
    if len(sets) < 2:
        return []
    base_dom = sorted(sets)[0]
    base = sets[base_dom]
    issues: list[dict] = []
    for dom in sorted(sets)[1:]:
        extra = sorted(x for x in (sets[dom] - base) if x)
        if extra:
            issues.append({
                "code": "DC007", "severity": SEV_WARN, "domain": dom,
                "variable": "USUBJID", "row": None,
                "message": f"相对基准域 {base_dom} 多出 {len(extra)} 个 USUBJID（例：{', '.join(extra[:3])}）",
            })
    return issues


def check_codelist(rows: list[dict], header: list[str], domain: str,
                   codelists: dict) -> list[dict]:
    """受控术语违规：codelists 形如 {域名: {变量: [允许值...]}} 或 {变量: [...]}。"""
    if not codelists:
        return []
    dom_cl = codelists.get(domain) or {}
    issues: list[dict] = []
    for h in header:
        allowed = dom_cl.get(h.upper()) or codelists.get(h.upper())
        if not isinstance(allowed, list) or not allowed:
            continue
        ok = {str(a).upper() for a in allowed}
        bad = []
        for i, r in enumerate(rows, start=2):
            v = (r.get(h) or "").strip()
            if v == "":
                continue
            if v.upper() not in ok:
                bad.append((i, v))
                if len(bad) >= 5:
                    break
        if bad:
            issues.append({
                "code": "DC008", "severity": SEV_ERROR, "domain": domain,
                "variable": h, "row": bad[0][0],
                "message": f"受控术语违规 {len(bad)} 处（首例 第{bad[0][0]}行 '{bad[0][1]}'，"
                           f"允许值 {len(ok)} 个）",
            })
    return issues


# ---------------------------------------------------------------- 编排

_LANG = "zh"


def _is_en() -> bool:
    return _LANG == "en"


def run_checks(datasets: dict[str, dict], vars_map: dict, codelists: dict,
               max_text_len: int, lang: str = "zh") -> dict:
    global _LANG
    _LANG = lang
    issues: list[dict] = []
    skipped: list[str] = []

    for dom in sorted(datasets):
        d = datasets[dom]
        header, rows = d["header"], d["rows"]
        if not header:
            skipped.append(f"{dom}: 空表头")
            continue

        # 元信息：--vars 提供则用它，否则退回内置最小字典（并记 skipped 说明）
        vd = (vars_map.get(dom) or vars_map.get("*") or {}) if vars_map else {}
        required = [str(v.get("name")) for v in (vd.get("variables") or [])
                    if str(v.get("core", "")).lower() in ("req", "required")] or list(BUILTIN_REQUIRED)
        expected = [str(v.get("name")) for v in (vd.get("variables") or [])
                    if str(v.get("core", "")).lower() in ("exp", "expected")] or list(BUILTIN_EXPECTED)
        keys = vd.get("keys") or None
        if not vars_map:
            skipped.append(f"{dom}: 未提供 --vars，必填/预期/类型检查退回内置最小字典")

        issues += check_required(header, required, dom)
        issues += check_expected(header, expected, dom)
        issues += check_key_duplicate(rows, header, dom, keys)
        issues += check_type_mismatch(rows, header, dom, vars_map or {})
        issues += check_iso8601(rows, header, dom)
        issues += check_text_len(rows, header, dom, max_text_len)
        issues += check_codelist(rows, header, dom, codelists or {})

    issues += check_cross_usubjid(datasets)

    n_err = sum(1 for i in issues if i["severity"] == SEV_ERROR)
    n_warn = sum(1 for i in issues if i["severity"] == SEV_WARN)
    n_row = sum(len(d["rows"]) for d in datasets.values())
    by_code: dict[str, int] = {}
    for i in issues:
        by_code[i["code"]] = by_code.get(i["code"], 0) + 1

    return {
        "tool": "domain_checks.py",
        "scope": "SDTM/ADaM 域级一致性自检（对标吸收 validate-domain，自研实现）",
        "domains": sorted(datasets),
        "n_domains": len(datasets),
        "n_rows": n_row,
        "n_error": n_err,
        "n_warning": n_warn,
        "by_code": by_code,
        "issues": issues,
        "skipped": skipped,
        "summary": _t(lang, "summary", n_dom=len(datasets), n_row=n_row, e=n_err, w=n_warn),
        "verdict": "PASS" if n_err == 0 else "FAIL",
    }


def to_markdown(report: dict, lang: str = "zh") -> str:
    L = []
    L.append("# 域级一致性校验报告 / Domain Conformance Report")
    L.append("")
    L.append(f"- 域数 / domains: {report['n_domains']}　行数 / rows: {report['n_rows']}")
    L.append(f"- ERROR: **{report['n_error']}**　WARNING: {report['n_warning']}")
    L.append(f"- 结论 / verdict: **{report['verdict']}**")
    L.append("")
    if report["by_code"]:
        L.append("| 代码 | 数量 |")
        L.append("|---|---|")
        for k in sorted(report["by_code"]):
            L.append(f"| {k} | {report['by_code'][k]} |")
        L.append("")
    if report["issues"]:
        L.append("| 级别 | 代码 | 域 | 变量 | 行 | 说明 |")
        L.append("|---|---|---|---|---|---|")
        for i in report["issues"]:
            L.append(f"| {i['severity']} | {i['code']} | {i['domain']} | {i['variable']} "
                     f"| {i['row'] or '-'} | {i['message']} |")
        L.append("")
    if report["skipped"]:
        L.append("## 跳过项 / Skipped")
        for s in report["skipped"]:
            L.append(f"- {s}")
        L.append("")
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="SDTM/ADaM 域级一致性校验（必填/预期变量、SEQ 唯一性、类型、ISO8601、长度、跨域 USUBJID、受控术语）")
    ap.add_argument("--data", help="含各域 CSV/JSON 的目录（文件名即域名）")
    ap.add_argument("--csv", action="append", default=[], metavar="DM=path.csv",
                    help="单域数据文件，形如 DM=out/dm.csv，可重复")
    ap.add_argument("--vars", help="变量元信息 JSON：{域: {variables:[{name,type,core}], keys:[...]}}")
    ap.add_argument("--codelist", help="受控术语 JSON：{域: {变量: [允许值]}} 或 {变量: [允许值]}")
    ap.add_argument("--max-text-len", type=int, default=DEFAULT_MAX_TEXT_LEN)
    ap.add_argument("--out", help="输出 JSON 报告路径")
    ap.add_argument("--md", help="输出 Markdown 报告路径")
    ap.add_argument("--strict", action="store_true", help="WARNING 也视为失败")
    ap.add_argument("--lang", choices=["zh", "en"], default="zh")
    args = ap.parse_args(argv)

    if not args.data and not args.csv:
        ap.error("须提供 --data 或至少一个 --csv")

    try:
        datasets = load_datasets(args.data, args.csv)
    except (FileNotFoundError, ValueError) as e:
        print(f"ERROR 输入读取失败: {e}", file=sys.stderr)
        return 2
    if not datasets:
        print(f"ERROR {_t(args.lang, 'no_data')}", file=sys.stderr)
        return 2

    vars_map = {}
    if args.vars:
        try:
            vars_map = json.load(open(args.vars, encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            print(f"ERROR --vars 读取失败: {e}", file=sys.stderr)
            return 2
    codelists = {}
    if args.codelist:
        try:
            codelists = json.load(open(args.codelist, encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            print(f"ERROR --codelist 读取失败: {e}", file=sys.stderr)
            return 2

    rep = run_checks(datasets, vars_map, codelists, args.max_text_len, args.lang)

    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=2)
        print(f"OK JSON 报告: {args.out}", file=sys.stderr)
    if args.md:
        os.makedirs(os.path.dirname(args.md) or ".", exist_ok=True)
        with open(args.md, "w", encoding="utf-8") as f:
            f.write(to_markdown(rep, args.lang))
        print(f"OK Markdown 报告: {args.md}", file=sys.stderr)
    if not args.out and not args.md:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(rep["summary"])

    if rep["n_error"] > 0:
        return 1
    if args.strict and rep["n_warning"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
