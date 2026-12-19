#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""premise_extract.py — M2 规则前提变量最小抽取层。

设计边界：
  * 只读 cad-file-reader 已产出的 detail JSON，不调用云端、不重扫原图；
  * 只提取图面/表格中的显式声明；找不到安全命中时一律 undetermined；
  * 不为布尔前提写默认 false，不为数值前提写默认 0，不默认不适用；
  * element 按单条规则匹配 applies_if 字面值，避免跨规则污染；
  * 本层只解决适用前提，不替代几何/表格实测值与证据度判定。
"""
from __future__ import annotations

import argparse
import ast
import json
import re
from pathlib import Path
from typing import Any

from cr_common import compile_whitelist

PKG = Path(__file__).resolve().parent.parent
DEFAULT_PREMISES = PKG / "rules" / "premise_vars.json"
DEFAULT_RULES = PKG / "rules" / "rules.json"

_TABLE_KEYS = (
    "keyword_rows", "schedules", "room_schedules", "door_schedule",
    "window_schedule",
)

# y6 专业关键词候选优先；仅影响OCR候选顺序和标签，不改变确认门控。
_Y6_OCR_PRIORITY_VARIABLES = (
    "seismic_intensity", "protection_level", "pipe_material",
    "fire_resistance_rating", "fire_compartment_area", "smoke_control_mode",
    "water_supply_system", "hvac_fire_damper_present", "lightning_protection_class",
    "gas_pressure_class", "fire_alarm_system_type", "hvac_medium",
)


def _status_undetermined(reason: str = "缺前提：图面无安全显式声明") -> dict:
    return {"status": "undetermined", "value": None,
            "evidence": [], "reason": reason}


def _source_rows(detail: dict | None) -> list[dict]:
    """把 text_records 和结构化表格归一成可匹配候选。"""
    rows: list[dict] = []
    detail = detail or {}
    for raw in detail.get("text_records") or []:
        if not isinstance(raw, dict):
            continue
        text = str(raw.get("text") or raw.get("raw") or "").strip()
        if not text:
            continue
        rows.append({
            "text": text,
            "layer": str(raw.get("layer") or "") if raw.get("layer") is not None else "",
            "x": raw.get("x"),
            "y": raw.get("y"),
            "source": "text_records",
            "sheet": raw.get("sheet"),
        })
    for key in _TABLE_KEYS:
        value = detail.get(key)
        if isinstance(value, dict):
            candidates = value.get("rows") or value.get("items") or []
        else:
            candidates = value or []
        for raw in candidates:
            if not isinstance(raw, dict):
                continue
            text = " ".join(str(v) for v in raw.values()
                            if isinstance(v, (str, int, float))).strip()
            if not text:
                continue
            rows.append({
                "text": text,
                "layer": str(raw.get("layer") or "") if raw.get("layer") is not None else "",
                "x": raw.get("x"),
                "y": raw.get("y"),
                "source": key,
            })
    return rows


def _literal_values(rule: dict, variable: str) -> list[str]:
    """安全解析 applies_if 中指定变量的字面值，不执行表达式。"""
    expr = str(rule.get("applies_if") or "")
    if not expr.strip():
        return []
    try:
        tree = compile_whitelist(expr)
    except Exception:
        return []
    out: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Compare):
            continue
        if not (isinstance(node.left, ast.Name) and node.left.id == variable):
            continue
        for comparator in node.comparators:
            if isinstance(comparator, (ast.List, ast.Tuple)):
                for item in comparator.elts:
                    if isinstance(item, ast.Constant) and isinstance(item.value, str):
                        out.append(item.value)
            elif isinstance(comparator, ast.Constant) and isinstance(comparator.value, str):
                out.append(comparator.value)
    return list(dict.fromkeys(out))


def _negative_context(text: str, match_start: int) -> bool:
    """只拒绝“不设/无/未采用”等局部否定，避免整体误判。"""
    context = text[max(0, match_start - 8):match_start]
    return bool(re.search(r"(不|无|未|非|不设|不采用)$", context))


def _match_value_rule(text: str, value_rule: dict) -> tuple[bool, Any, str]:
    patterns = value_rule.get("patterns") or []
    declared_value = value_rule.get("value")
    numeric = declared_value == "number"
    for pattern in patterns:
        try:
            match = re.search(pattern, text, re.IGNORECASE)
        except re.error:
            continue
        if not match:
            continue
        if not numeric:
            if _negative_context(text, match.start()):
                continue
            if declared_value is True:
                return True, True, pattern
            return True, declared_value, pattern
        if not match.groups():
            return False, None, ""
        raw_value = match.group(1)
        try:
            value = float(raw_value)
        except (TypeError, ValueError):
            continue
        if value_rule.get("transform") == "percent":
            value /= 100.0
        unit = str(value_rule.get("unit") or "")
        if unit == "mm":
            value /= 1000.0
        return True, value, pattern
    return False, None, ""


def _safe_pattern_hit(text: str, pattern: str) -> bool:
    try:
        match = re.search(pattern, text, re.IGNORECASE)
    except re.error:
        return False
    return bool(match and not _negative_context(text, match.start()))


def _extract_variable(rows: list[dict], spec: dict) -> dict:
    candidates: list[dict] = []
    for value_rule in spec.get("value_rules") or []:
        for row in rows:
            hit, value, pattern = _match_value_rule(str(row.get("text") or ""), value_rule)
            if not hit:
                continue
            evidence: dict[str, Any] = {
                "source": row.get("source"),
                "text": str(row.get("text") or "")[:300],
                "pattern": pattern,
            }
            if row.get("layer"):
                evidence["layer"] = row.get("layer")
            if row.get("x") is not None and row.get("y") is not None:
                evidence["x"] = row.get("x")
                evidence["y"] = row.get("y")
            candidates.append({"value": value, "evidence": evidence})

    if not candidates:
        return _status_undetermined()

    values = [c["value"] for c in candidates]
    unique_values = list(dict.fromkeys([json.dumps(v, ensure_ascii=False) for v in values]))
    if len(unique_values) != 1:
        return _status_undetermined(
            "前提命中冲突：存在多个不同显式声明，安全降为不可判")
    decoded = json.loads(unique_values[0])
    return {
        "status": "extracted",
        "value": decoded,
        "evidence": candidates[:10],
        "reason": "图面/表格显式声明",
    }


def load_premise_map(path: str | Path = DEFAULT_PREMISES) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _map_variables(rules: list[dict], premises_map: dict) -> dict:
    """对 M2 applies_if 中全部 AST 变量做 100% 覆盖校验。"""
    m2_vars: set[str] = set()
    for rule in rules:
        if rule.get("maturity") != "M2":
            continue
        expr = str(rule.get("applies_if") or "")
        if not expr.strip():
            continue
        try:
            tree = compile_whitelist(expr)
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                m2_vars.add(node.id)
    # AST 把 true/false 解析成 Name，但判定层视为常量，不算业务前提变量。
    m2_vars -= {"true", "false", "none"}
    mapped = {str(v.get("name")) for v in premises_map.get("variables") or []}
    return {
        "m2_variables": sorted(m2_vars),
        "mapped_variables": sorted(mapped),
        "mapped_m2_variables": sorted(m2_vars & mapped),
        "missing_mapped_variables": sorted(m2_vars - mapped),
        "registered_extra_variables": sorted(mapped - m2_vars),
        "coverage": (len(m2_vars & mapped) / len(m2_vars)) if m2_vars else 1.0,
        "count_m2_variables": len(m2_vars),
    }


def extract_project_premises(detail: dict | None,
                             premises_map: dict) -> dict:
    """按显式声明抽取项目级前提。返回完整前提台账，缺项均为 undetermined。"""
    rows = _source_rows(detail)
    variables: dict[str, dict] = {}
    for spec in premises_map.get("variables") or []:
        name = str(spec.get("name") or "")
        if not name or spec.get("scope") == "rule":
            continue
        item = _extract_variable(rows, spec)
        item["display"] = spec.get("display") or name
        item["source"] = spec.get("source") or ""
        item["layer_patterns"] = spec.get("layers") or []
        item["table_sources"] = spec.get("tables") or []
        item["text_pattern_catalogue"] = spec.get("text_patterns") or []
        variables[name] = item
    return {
        "version": premises_map.get("version"),
        "safety_rule": premises_map.get("safety_rule"),
        "status": "ok",
        "variables": variables,
        "summary": {
            "registered_project_variables": len(variables),
            "extracted": sum(1 for v in variables.values() if v["status"] == "extracted"),
            "conflict": sum(1 for v in variables.values()
                            if "冲突" in str(v.get("reason") or "")),
            "undetermined": sum(1 for v in variables.values() if v["status"] == "undetermined"),
            "source_rows": len(rows),
        },
    }


def extract_ocr_premise_candidates(ocr_records: list[dict] | None,
                                   premises_map: dict) -> dict:
    """OCR 只产出“未确认前提候选”，绝不进入判定环境。

    输出必须先由专业审查人员核对；确认结果必须另行提供 confirmed premises JSON。
    """
    rows: list[dict] = []
    for raw in ocr_records or []:
        if not isinstance(raw, dict):
            continue
        text = str(raw.get("text") or "").strip()
        if not text:
            continue
        rows.append({
            "text": text,
            "layer": raw.get("layer"),
            "source": raw.get("origin") or "ocr_text_records",
            "sheet": raw.get("sheet"),
        })
    candidates: list[dict] = []
    variables: dict[str, dict] = {}
    specs = list(premises_map.get("variables") or [])
    specs.sort(key=lambda spec: (
        0 if str(spec.get("name") or "") in _Y6_OCR_PRIORITY_VARIABLES else 1))
    for spec in specs:
        name = str(spec.get("name") or "")
        if not name or spec.get("scope") == "rule":
            continue
        hits: list[dict] = []
        for value_rule in spec.get("value_rules") or []:
            for row in rows:
                hit, value, pattern = _match_value_rule(str(row.get("text") or ""), value_rule)
                if not hit:
                    continue
                evidence = {
                    "source": row.get("source"),
                    "text": str(row.get("text") or "")[:300],
                    "pattern": pattern,
                    "sheet": row.get("sheet"),
                }
                if row.get("layer"):
                    evidence["layer"] = row.get("layer")
                if row.get("x") is not None and row.get("y") is not None:
                    evidence["x"] = row.get("x")
                    evidence["y"] = row.get("y")
                hits.append({"value": value, "evidence": evidence})
        if not hits:
            continue
        values = [hit["value"] for hit in hits]
        unique_values = list(dict.fromkeys([json.dumps(v, ensure_ascii=False) for v in values]))
        status = "candidate_unconfirmed"
        if len(unique_values) != 1:
            status = "conflict_unconfirmed"
            decoded_value = None
        else:
            decoded_value = json.loads(unique_values[0])
        item = {
            "variable": name,
            "display": spec.get("display") or name,
            "status": status,
            "value": decoded_value,
            "keyword_tags": list(spec.get("keyword_tags") or []),
            "evidence": hits[:10],
            "reason": "OCR 文字候选，未经人工确认不得判定",
        }
        variables[name] = item
        candidates.extend([dict(item)] if len(unique_values) == 1 else [])
    return {
        "version": premises_map.get("version"),
        "safety_rule": "OCR 前提候选必须人工确认后另行确认，不自动进入判定。",
        "status": "ok",
        "candidates": candidates,
        "variables": variables,
        "summary": {
            "ocr_rows": len(rows),
            "candidate_variables": len(candidates),
            "conflict_variables": sum(1 for v in variables.values()
                                      if v.get("status") == "conflict_unconfirmed"),
        },
    }


def apply_confirmed_premises(premises_report: dict, confirmed_path: str | Path,
                             premises_map: dict) -> tuple[dict, dict]:
    """把用户显式确认文件并入前提台账；不读 OCR 输出、不做推断。"""
    path = Path(confirmed_path).expanduser().resolve()
    allowed = {str(v.get("name")) for v in premises_map.get("variables") or []
               if v.get("name") and v.get("scope") != "rule"}
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return premises_report, {"status": "invalid", "errors": [f"确认文件读取失败：{exc}"]}
    if not isinstance(data, dict):
        return premises_report, {"status": "invalid", "errors": ["确认文件顶层必须是 JSON 对象"]}
    variables = data.get("variables") if isinstance(data.get("variables"), dict) else data
    applied = 0
    for name, value in variables.items():
        if name in {"variables", "confirmed", "source"}:
            continue
        if name not in allowed:
            errors.append(f"未登记前提变量：{name}")
            continue
        if isinstance(value, dict) and value.get("confirmed") is not True:
            errors.append(f"{name} 未标记 confirmed=true，已拒绝")
            continue
        item = dict(premises_report.get("variables", {}).get(name) or _status_undetermined())
        item.update({
            "status": "extracted",
            "value": value.get("value") if isinstance(value, dict) else value,
            "evidence": value.get("evidence") or [{"source": "user_confirmation"}] if isinstance(value, dict) else [{"source": "user_confirmation"}],
            "reason": "用户显式确认；与 OCR/图面候选分离保存",
            "confirmed": True,
        })
        premises_report.setdefault("variables", {})[name] = item
        applied += 1
    if applied:
        premises_report["confirmed_variables"] = sorted(
            set(premises_report.get("confirmed_variables") or []) |
            {name for name, item in premises_report.get("variables", {}).items()
             if item.get("confirmed") is True}
        )
    return premises_report, {"status": "ok" if not errors else "errors",
                             "applied": applied, "errors": errors}


def extract_rule_premises(rule: dict, detail: dict | None,
                          project_report: dict) -> dict:
    """项目级前提 + 单规则 element 前提；所有无安全命中均保持 undetermined。"""
    variables = dict(project_report.get("variables") or {})
    if "element" in str(rule.get("applies_if") or ""):
        literals = _literal_values(rule, "element")
        if literals:
            rows = _source_rows(detail)
            candidates: list[dict] = []
            for literal in literals:
                for row in rows:
                    text = str(row.get("text") or "")
                    start = 0
                    while True:
                        pos = text.find(literal, start)
                        if pos < 0:
                            break
                        if not _negative_context(text, pos):
                            evidence: dict[str, Any] = {
                                "source": row.get("source"),
                                "text": text[:300],
                                "matched_literal": literal,
                            }
                            if row.get("layer"):
                                evidence["layer"] = row.get("layer")
                            if row.get("x") is not None and row.get("y") is not None:
                                evidence["x"] = row.get("x")
                                evidence["y"] = row.get("y")
                            candidates.append({"value": literal, "evidence": evidence})
                        start = pos + len(literal)
            if len({c["value"] for c in candidates}) == 1:
                variables["element"] = {
                    "status": "extracted",
                    "value": candidates[0]["value"],
                    "evidence": candidates[:10],
                    "reason": "规则字面值在图面/表格安全命中",
                }
            elif candidates:
                variables["element"] = _status_undetermined(
                    "element 命中多个规则字面值，安全降为不可判")
            else:
                variables["element"] = _status_undetermined()
    return {
        "rule_id": rule.get("rule_id"),
        "status": "ok",
        "variables": variables,
        "summary": {
            "extracted": sum(1 for v in variables.values() if v["status"] == "extracted"),
            "undetermined": sum(1 for v in variables.values() if v["status"] == "undetermined"),
        },
    }


def premises_to_vars(project_report: dict, rule_report: dict | None = None,
                     exclude: set[str] | None = None) -> dict[str, Any]:
    """只把 extracted 状态交给判定器；undetermined 不进环境。"""
    out: dict[str, Any] = {}
    sources = [project_report.get("variables") or {}]
    if rule_report:
        sources.append(rule_report.get("variables") or {})
    for source in sources:
        for name, item in source.items():
            if item.get("status") == "extracted" and item.get("value") is not None:
                if name in (exclude or set()):
                    continue
                out[name] = item["value"]
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="M2 前提变量抽取（显式声明；缺前提=undetermined）")
    ap.add_argument("detail_json")
    ap.add_argument("--premises", default=str(DEFAULT_PREMISES))
    ap.add_argument("--rules", default=str(DEFAULT_RULES))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    detail = json.loads(Path(args.detail_json).read_text(encoding="utf-8"))
    premises_map = load_premise_map(args.premises)
    ruleset = json.loads(Path(args.rules).read_text(encoding="utf-8"))
    report = extract_project_premises(detail, premises_map)
    report["mapping_coverage"] = _map_variables(ruleset.get("rules") or [], premises_map)
    report["input"] = str(Path(args.detail_json).resolve())
    out_path = Path(args.out).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report.get("summary"), ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
