"""sort_tie_preflight — 转换前 SAS 源码排序 ties 风险预检（零依赖）。

背景
----
SAS 对「排序键重复（ties）」的行组**不承诺组内顺序**：
  - ``PROC SQL ORDER BY``：只保证 ORDER BY 变量本身的顺序；并列行顺序不确定
    （nondeterministic，无 EQUALS 概念）。即使表已按 (X,Y) 排好，再 ORDER BY X,Y
    仍会重排 ties。
  - ``PROC SORT``：``EQUALS`` 保持输入相对顺序，``NOEQUALS`` 不保证；默认由系统
    选项 ``SORTEQUALS`` 决定，站点可改，过程选项可覆盖；``THREADS=YES`` 下 BY 组内
    顺序可能跨运行变化。
  - R 的 ``dplyr::arrange`` / ``order`` 是稳定排序（保输入序）——比 SAS SQL 更强。

因此：**转换前必须先扫源码**。若某处排序的键不能证明唯一（没有显式唯一 tiebreaker），
该处的输出行序无法与 SAS 逐格对齐，必须提前告警并转 key/multiset 对齐或 HITL，
而不是等到验证阶段才发现对不上。

本模块只做静态扫描与告警，不改任何转换逻辑、不调用 LLM、不发网络请求。
纯函数、确定性、可单测。

用法（CLI）
-----------
    python sort_tie_preflight.py path/to/program.sas
    python sort_tie_preflight.py a.sas b.sas --json
    python sort_tie_preflight.py --text "proc sql; select * from x order by k; quit;"

退出码：0 = 无风险；1 = 发现风险（便于 CI / 预检闸门拦截）。

用法（库）
----------
    from sort_tie_preflight import scan_sort_risks
    risks = scan_sort_risks(sas_text)
    # risks: list[dict(risk, kind, key_cols, unique_proven, evidence, line, snippet)]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Dict, List, Optional

# 判定「键唯一」的显式证据（出现在 ORDER BY / BY 列表里的唯一性来源）
_UNIQUE_TOKENS = ("_n_", "monotonic()", "row_number()", "uuid", "guid")

# 已知的一受试者一行表（左表唯一性的弱证据；仅作提示，不作放行依据）
_SUBJECT_LEVEL_HINTS = ("adsl", "dm", "subject", "subj")

_RISK_ORDER = "ORDER BY 键未证明唯一：并列行组内顺序 SAS 不承诺，R 稳定排序不能当基准"
_RISK_SORT = "PROC SORT 键未证明唯一：EQUALS/NOEQUALS 与 THREADS 影响组内顺序"
_RISK_BY_LOGIC = "BY 组内顺序驱动下游逻辑（FIRST./LAST./retain/lag）：ties 顺序不可复现"
_RISK_NO_KEY = "ORDER BY 无键或无 tiebreaker：行序完全不确定"


def _strip_comments(text: str) -> str:
    """去掉 SAS 块注释 /* */ 与行注释 * ... ; ，避免误报。"""
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    # SAS 行注释：行首 * 到分号
    text = re.sub(r"(?m)^\s*\*[^;]*;", " ", text)
    return text


def _split_order_keys(order_clause: str) -> List[str]:
    """把 ORDER BY / BY 子句拆成列名列表（去 desc / 表前缀）。"""
    out = []
    for part in re.split(r",", order_clause):
        p = part.strip()
        if not p:
            continue
        # 去掉表别名前缀 a.col -> col
        p = re.sub(r"^\s*[A-Za-z_]\w*\.", "", p)
        # 去掉 desc/asc
        p = re.sub(r"(?i)\s+(desc|asc)\s*$", "", p).strip()
        # 去掉函数包裹与数字后缀，取主标识符
        m = re.search(r"[A-Za-z_]\w*", p)
        if m:
            out.append(m.group(0).lower())
    return out


def _has_unique_evidence(cols: List[str], order_text: str) -> bool:
    """键列表或原文是否含唯一性证据。"""
    low = order_text.lower()
    if any(tok in low for tok in _UNIQUE_TOKENS):
        return True
    return any(c in ("_n_", "rowid", "seq", "seqno") for c in cols)


def _line_of(text: str, idx: int) -> int:
    return text.count("\n", 0, idx) + 1


def _snippet(text: str, idx: int, n: int = 120) -> str:
    s = text[max(0, idx - 20): idx + n]
    return re.sub(r"\s+", " ", s).strip()


def scan_sort_risks(sas_text: str) -> List[Dict]:
    """扫描 SAS 源码里的排序 ties 风险。返回风险列表（空 = 无风险）。"""
    if not sas_text or not str(sas_text).strip():
        return []
    raw = str(sas_text)
    text = _strip_comments(raw)
    risks: List[Dict] = []

    # 1) PROC SQL ... ORDER BY ...
    for m in re.finditer(r"(?is)\bproc\s+sql\b.*?\bquit\s*;", text):
        block = m.group(0)
        base = m.start()
        for om in re.finditer(r"(?is)\border\s+by\s+([^;]+)", block):
            keys = _split_order_keys(om.group(1))
            order_text = om.group(1)
            idx = base + om.start()
            if not keys:
                risks.append(_mk(_RISK_NO_KEY, "sql_order_by", keys, False,
                                 "ORDER BY 子句解析不到列", raw, idx))
                continue
            if _has_unique_evidence(keys, order_text):
                continue
            # 弱提示：键含受试者级主键？仍按未证明唯一处理（只是降级为 warn）
            subject_hint = any(any(h in k for h in _SUBJECT_LEVEL_HINTS) for k in keys)
            risks.append(_mk(_RISK_ORDER, "sql_order_by", keys, False,
                             "键=%s；无唯一 tiebreaker%s" %
                             (",".join(keys), "（含疑似受试者级键，仍建议加唯一键）" if subject_hint else ""),
                             raw, idx))

    # 2) PROC SORT ... BY ...
    for m in re.finditer(r"(?is)\bproc\s+sort\b[^;]*;(.*?)\bby\s+([^;]+);", text):
        opts = m.group(1)
        by = m.group(2)
        keys = _split_order_keys(by)
        idx = m.start()
        # NODUPKEY 会去重，但仍不保证剩余行顺序；这里只报顺序风险
        if _has_unique_evidence(keys, by):
            continue
        note = "键=%s" % ",".join(keys) if keys else "BY 无键"
        if re.search(r"(?i)\bnoequals\b", opts):
            note += "；显式 NOEQUALS（顺序明确不保证）"
        elif re.search(r"(?i)\bequals\b", opts):
            note += "；显式 EQUALS（依赖系统选项与 THREADS，仍可能跨运行变化）"
        else:
            note += "；未显式 EQUALS/NOEQUALS（依赖 SORTEQUALS 系统选项，站点可改）"
        risks.append(_mk(_RISK_SORT, "proc_sort", keys, False, note, raw, idx))

    # 3) BY 组内顺序驱动下游逻辑：FIRST./LAST. / retain / lag
    by_logic_hits = list(re.finditer(r"(?is)\b(first|last)\.[A-Za-z_]\w*", text))
    by_logic_hits += list(re.finditer(r"(?is)\bretain\b", text))
    by_logic_hits += list(re.finditer(r"(?is)\blag\s*\(", text))
    if by_logic_hits:
        # 仅在存在 BY 语句时判定为组内顺序敏感
        if re.search(r"(?is)\bby\s+[A-Za-z_]", text):
            idx = by_logic_hits[0].start()
            kinds = sorted({h.group(0).split("(")[0].lower() for h in by_logic_hits})
            risks.append(_mk(_RISK_BY_LOGIC, "by_group_logic", [], False,
                             "检测到 %s；若 BY 键有重复，组内顺序不可复现" %
                             "/".join(kinds), raw, idx))

    # 去重（同 kind + 同行）
    seen = set()
    uniq = []
    for r in risks:
        k = (r["kind"], r["line"])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(r)
    return uniq


def _mk(risk: str, kind: str, keys: List[str], unique_proven: bool,
        evidence: str, raw: str, idx: int) -> Dict:
    return {
        "risk": risk,
        "kind": kind,
        "key_cols": keys,
        "unique_proven": unique_proven,
        "evidence": evidence,
        "line": _line_of(raw, idx),
        "snippet": _snippet(raw, idx),
        "policy": "blocked" if kind == "by_group_logic" else "key_multiset",
    }


def format_report(risks: List[Dict], source_name: str = "<source>") -> str:
    if not risks:
        return "[OK] %s：未发现排序 ties 风险" % source_name
    lines = ["[WARN] %s：发现 %d 处排序 ties 风险（转换前须处理）" %
             (source_name, len(risks))]
    for i, r in enumerate(risks, 1):
        lines.append(
            "  %d. L%-4d [%s] %s\n     键: %s\n     建议: %s" %
            (i, r["line"], r["kind"],
             r["evidence"],
             ",".join(r["key_cols"]) or "(无)",
             "HITL / 阻断（组内顺序驱动逻辑）"
             if r["policy"] == "blocked"
             else "加唯一 tiebreaker 或改 key/multiset 对齐"))
    lines.append(
        "  提醒：SAS ORDER BY ties 顺序不确定；R 稳定排序不能作为比对基准。"
        "逐格比对仅在全序键时成立（SKILL §6.1）。")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        description="SAS 源码排序 ties 风险预检（转换前告警）")
    ap.add_argument("files", nargs="*", help="SAS 源文件路径（可多个）")
    ap.add_argument("--text", help="直接传入 SAS 源码文本")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args(argv)

    sources: List[tuple] = []
    if args.text:
        sources.append(("<text>", args.text))
    for fp in args.files:
        try:
            with open(fp, encoding="utf-8", errors="replace") as fh:
                sources.append((fp, fh.read()))
        except OSError as ex:
            print("读取失败 %s: %s" % (fp, ex), file=sys.stderr)
    if not sources:
        ap.print_help()
        return 2

    any_risk = False
    all_json = []
    for name, txt in sources:
        risks = scan_sort_risks(txt)
        if risks:
            any_risk = True
        if args.json:
            all_json.append({"source": name, "risks": risks})
        else:
            print(format_report(risks, name))
    if args.json:
        print(json.dumps(all_json, ensure_ascii=False, indent=2))
    return 1 if any_risk else 0


if __name__ == "__main__":
    raise SystemExit(main())
