# -*- coding: utf-8 -*-
"""CAD 参数级合规核对（cad-compliance-check/v1）。

把图面能读到的参数（防火间距、保护层厚度等）与带出处的限值库做机器核对。
设计红线：
  1. 限值必须有可核实出处（source_url + clause + retrieved），无出处禁止参与判定。
  2. 缺判定上下文（耐火等级/建筑高度/环境类别等）时输出 needs_input，不硬判。
  3. 输出是候选核对（final_compliance=false），不替代施工图审查/消防审查结论。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
SKILL_DIR = HERE.parent
DEFAULT_LIMITS = SKILL_DIR / "rules" / "compliance_limits.json"

SCHEMA = "cad-compliance-check/v1"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _num(value) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip())
        except ValueError:
            return None
    return None


def _evidence_of(item: dict) -> dict:
    ev = item.get("evidence") or []
    first = ev[0] if isinstance(ev, list) and ev and isinstance(ev[0], dict) else {}
    return {
        "text": str(first.get("text") or item.get("text") or item.get("value_repr") or ""),
        "page": first.get("page"),
        "x": first.get("x"),
        "y": first.get("y"),
        "source": item.get("source") or item.get("file") or "",
    }


def _table_lookup(limit: dict, ctx: dict, measured_m: float | None, evidence: dict) -> dict:
    """按上下文查表值，再与图面实测值比较。

    判定前提只有两条：能构造出匹配的表键 + 有图面实测值。
    耐火等级可由"建筑类别"字符串自带括号给出（如"高层(一、二级)"），
    也可由独立字段给出，避免同一信息重复必填导致误判 needs_input。
    """
    required = limit.get("context_required", [])
    base = {
        "limit_id": limit["id"],
        "standard": limit["standard"],
        "clause": limit["clause"],
        "subject": limit["subject"],
        "source_url": limit.get("source_url", ""),
        "source_crosscheck": limit.get("source_crosscheck", ""),
        "retrieved": limit.get("retrieved", ""),
        "evidence": evidence,
        "context": {k: ctx.get(k) for k in required},
    }
    if measured_m is None:
        return {**base, "verdict": "needs_input", "missing_context": ["图面实测间距"],
                "reason": "图面未读到可核对的间距值，不判。"}

    # 兼容米制(table_m)与毫米制(table_mm)限值表
    table = limit.get("table_m") or limit.get("table_mm") or {}
    unit = "m" if "table_m" in limit else ("mm" if "table_mm" in limit else "")

    # 通用双键查表：按 context_required 中前两个键的顺序拼 "值1|值2"。
    # 防火间距键=建筑类别A|建筑类别B；保护层键=环境类别|构件类型。
    # 建筑类别若自带括号（含耐火等级）直接匹配，否则尝试拼独立耐火等级字段。
    key_candidates: list[str] = []
    if len(required) >= 2:
        ka, kb = required[0], required[1]
        va_raw, vb_raw = ctx.get(ka), ctx.get(kb)
        def variants(x, r):
            if not x:
                return []
            out = [str(x)]
            if r and "(" not in str(x):
                out.append(f"{x}({r})")
            return out
        va = variants(va_raw, ctx.get("耐火等级A"))
        vb = variants(vb_raw, ctx.get("耐火等级B"))
        key_candidates = [f"{x}|{y}" for x in va for y in vb]
        key_candidates += [f"{y}|{x}" for x in va for y in vb]
    else:
        key_candidates = [str(ctx.get(k, "")) for k in required]

    hit_key = next((k for k in key_candidates if k in table), None)
    if hit_key is None:
        missing = [k for k in required if not ctx.get(k)]
        return {**base, "verdict": "needs_input", "missing_context": missing or ["可匹配的上下文组合"],
                "reason": f"限值表无此上下文组合，不硬判；按 source_url 原文人工核对。tried={key_candidates}"}

    hit = table[hit_key]
    verdict = "pass" if measured_m + 1e-6 >= float(hit) else "fail_candidate"
    return {**base, "verdict": verdict, "limit_value": hit, "limit_unit": unit,
            "measured_value": measured_m, "matched_key": hit_key,
            "reduction_note": limit.get("reduction_note", ""),
            "adjustments": limit.get("adjustments", []),
            "reason": (f"图面值≥表值（{unit}）" if verdict == "pass"
                       else f"图面值<表值（{unit}），候选，需人工复核修正项与设计确认")}


def build_payload(data: dict, limits_cfg: dict) -> dict:
    ctx_all = data.get("context") or {}
    measured = data.get("measured") or {}
    # measured 支持 {kind: [ {value, evidence}, ... ]} 或 {kind: value}
    checks: list[dict] = []
    for limit in limits_cfg.get("limits", []):
        if not limit.get("source_url") or not limit.get("clause"):
            checks.append({"limit_id": limit.get("id", ""), "verdict": "needs_source",
                           "reason": "限值条目缺出处，禁止参与判定"})
            continue
        kind = limit.get("kind")
        rule = limit.get("rule")
        raw = measured.get(kind) or measured.get(limit.get("id", ""))
        items = raw if isinstance(raw, list) else ([raw] if raw is not None else [])
        if not items:
            # 上下文ebug：无图面值时也产出 needs_input，便于用户知道要补什么
            checks.append({
                "limit_id": limit["id"], "standard": limit["standard"],
                "clause": limit["clause"], "subject": limit["subject"],
                "source_url": limit.get("source_url", ""),
                "retrieved": limit.get("retrieved", ""),
                "evidence": {}, "context": {k: ctx_all.get(k) for k in limit.get("context_required", [])},
                "verdict": "needs_input", "missing_context": ["图面实测值"],
                "reason": "图面未提供该限值对应的参数候选，不判。",
            })
            continue
        for it in items:
            if isinstance(it, dict):
                val = _num(it.get("value_m", it.get("value", it.get("m"))))
                ev = _evidence_of(it)
                item_ctx = {**ctx_all, **(it.get("context") or {})}
            else:
                val, ev, item_ctx = _num(it), {}, ctx_all
            if rule == "table_lookup":
                checks.append(_table_lookup(limit, item_ctx, val, ev))
            else:
                checks.append({"limit_id": limit["id"], "verdict": "needs_source",
                               "reason": f"未知判定规则 {rule}，禁止臆判"})

    counts = {"pass": 0, "fail_candidate": 0, "needs_input": 0, "needs_source": 0}
    for c in checks:
        counts[c["verdict"]] = counts.get(c["verdict"], 0) + 1

    return {
        "schema": SCHEMA,
        "boundary": limits_cfg.get("boundary", ""),
        "final_compliance": False,
        "verdict_policy": limits_cfg.get("verdict_policy", {}),
        "summary": {
            "limits_total": len(limits_cfg.get("limits", [])),
            "checks": len(checks),
            "counts": counts,
        },
        "checks": checks,
        "needs_source_examples": limits_cfg.get("needs_source_examples", []),
        "note": "本结果是参数级候选核对，不替代施工图审查/消防设计审查/审图机构结论。缺上下文一律 needs_input，不硬判。",
    }


def render_md(payload: dict) -> str:
    s = payload["summary"]
    o = ["# CAD 参数级合规核对", "", payload["boundary"], "",
         f"候选判定 {s['checks']} 条：通过 {s['counts'].get('pass',0)}、"
         f"疑似不符 {s['counts'].get('fail_candidate',0)}、"
         f"需补输入 {s['counts'].get('needs_input',0)}、"
         f"缺出处 {s['counts'].get('needs_source',0)}。", ""]
    for c in payload["checks"]:
        v = c["verdict"]
        tag = {"pass": "通过", "fail_candidate": "疑似不符", "needs_input": "需补输入", "needs_source": "缺出处"}.get(v, v)
        o += [f"## [{tag}] {c.get('subject', c.get('limit_id',''))}", ""]
        o += [f"- 限值依据：{c.get('standard','')} {c.get('clause','')}"]
        if c.get("source_url"):
            o += [f"- 出处：{c['source_url']}（检索 {c.get('retrieved','')}）"]
        if c.get("retrieved") and not c.get("source_url"):
            o += [f"- 检索：{c['retrieved']}"]
        if c.get("context"):
            o += [f"- 判定上下文：{c['context']}"]
        ev = c.get("evidence") or {}
        if ev.get("text"):
            o += [f"- 图面证据：{ev['text']}（page {ev.get('page')}, x={ev.get('x')}, y={ev.get('y')}）"]
        if c.get("measured_m") is not None:
            o += [f"- 图面间距：{c['measured_m']} m；表值：{c.get('limit_m')} m"]
        if c.get("missing_context"):
            o += [f"- 缺少：{c['missing_context']}"]
        o += [f"- 说明：{c.get('reason','')}", ""]
    o += ["> " + payload["note"]]
    return "\n".join(o) + "\n"


def main() -> int:
    import pyboot
    pyboot.ensure_utf8_io()
    ap = argparse.ArgumentParser(description="CAD 参数级合规核对（候选，非审定结论）")
    ap.add_argument("--input", required=True, help="图面参数 JSON（含 context 与 measured）")
    ap.add_argument("--limits", default=str(DEFAULT_LIMITS), help="限值库 JSON")
    ap.add_argument("--format", default="md", choices=["md", "json", "all"])
    ap.add_argument("-o", "--out", help="输出前缀")
    args = ap.parse_args()

    data = _load(Path(args.input))
    limits_cfg = _load(Path(args.limits))
    payload = build_payload(data, limits_cfg)

    if args.out:
        prefix = Path(args.out)
        if args.format in ("md", "all"):
            prefix.with_suffix(".md").write_text(render_md(payload), encoding="utf-8")
        if args.format in ("json", "all"):
            prefix.with_suffix(".json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"已写出合规核对：{prefix}", file=sys.stderr)
        return 0
    if args.format == "json":
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    else:
        sys.stdout.write(render_md(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
