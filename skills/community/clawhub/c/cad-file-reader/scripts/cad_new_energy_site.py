#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_new_energy_site.py — 新能源场站（储能/光伏/风电）总图与土建基础识图候选。

输入必须是 cad_scan --with-mtext --with-insert --with-geom 产出的详情 JSON。
输出构件候选、容量自洽校验、编号唯一化台账与证据；固定 final_quantity=false。

为什么单独有这个校验
--------------------
储能图上「1.25MW/5.0MWh」这类单舱容量标注，会在每台设备旁边重复标注，
所以「标注出现次数」不等于「设备台数」。本脚本用
   项目总容量 ÷ 单舱容量
反推台数，再与标注次数、设备编号个数三方比对——三者一致才算 confirmed。

边界：不计算混凝土/钢筋/土方/道路面积，不判规范符合性，不替代人工确认。
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
RULES_PATH = SKILL_DIR / "packs" / "new-energy-site" / "rules.json"

CONTRACT = "cad-file-reader/v0"


def load_rules() -> dict:
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


def norm(text: str) -> str:
    return (text or "").strip()


def scan_views(texts, rules):
    """从短文本里认图名，输出图纸类型候选。"""
    found = []
    for rec in texts:
        t = norm(rec.get("text"))
        if not t or len(t) > 40:
            continue
        for rule in rules.get("view_rules", []):
            for pattern in rule.get("patterns", []):
                if pattern and pattern in t:
                    found.append({
                        "view_type": rule["type"],
                        "text": t,
                        "pattern": pattern,
                        "layer": rec.get("layer"),
                        "x": rec.get("x"),
                        "y": rec.get("y"),
                        "sheet": rec.get("sheet"),
                    })
                    break
            else:
                continue
            break
    return found


def scan_components(texts, rules):
    """按构件词表匹配文字标注，给带坐标的证据候选。"""
    found = []
    for rec in texts:
        t = norm(rec.get("text"))
        if not t or len(t) > 60:
            continue
        for rule in rules.get("component_rules", []):
            hit = next((p for p in rule.get("patterns", []) if p and p in t), None)
            if hit:
                found.append({
                    "component": rule["component"],
                    "label": rule.get("label", rule["component"]),
                    "text": t,
                    "pattern": hit,
                    "layer": rec.get("layer"),
                    "x": rec.get("x"),
                    "y": rec.get("y"),
                    "sheet": rec.get("sheet"),
                })
    return found


def extract_capacities(texts, rules):
    """抽取单舱/单机容量标注，按 (MW, MWh) 分组并统计实体出现次数。"""
    patterns = rules.get("capacity_patterns", [])
    groups: dict = {}
    for rec in texts:
        t = norm(rec.get("text"))
        if not t:
            continue
        for pattern in patterns:
            try:
                regex = re.compile(pattern)
            except re.error:
                continue
            for match in regex.finditer(t):
                try:
                    mw = float(match.group(1))
                    mwh = float(match.group(2))
                except (TypeError, ValueError):
                    continue
                slot = groups.setdefault((mw, mwh), {"count": 0, "samples": [], "points": []})
                slot["count"] += 1
                if t not in slot["samples"] and len(slot["samples"]) < 5:
                    slot["samples"].append(t)
                if len(slot["points"]) < 30:
                    slot["points"].append([round(rec.get("x") or 0), round(rec.get("y") or 0)])
    return groups


def find_project_capacity(texts, groups, rules):
    """在含『项目/工程』的文本里找项目总容量；找不到则取分组里的最大值。"""
    patterns = rules.get("capacity_patterns", [])
    candidates = []
    for rec in texts:
        t = norm(rec.get("text"))
        if not t or ("项目" not in t and "工程" not in t and "PROJECT" not in t.upper()):
            continue
        for pattern in patterns:
            try:
                regex = re.compile(pattern)
            except re.error:
                continue
            for match in regex.finditer(t):
                try:
                    candidates.append((float(match.group(1)), float(match.group(2)), t))
                except (TypeError, ValueError):
                    continue
    if candidates:
        best = max(candidates, key=lambda c: c[0])
        return {"mw": best[0], "mwh": best[1], "text": best[2], "source": "项目名文本"}
    if groups:
        best = max(groups.items(), key=lambda kv: kv[0][0])
        return {"mw": best[0][0], "mwh": best[0][1],
                "text": best[1]["samples"][0] if best[1]["samples"] else "",
                "source": "容量标注最大值"}
    return None


def count_numbering(texts, rules):
    """编号唯一化：按前缀+序号归并，输出台数而非出现次数。"""
    patterns = rules.get("numbering_patterns", [])
    groups: dict = {}
    for rec in texts:
        t = norm(rec.get("text"))
        if not t or len(t) > 24:
            continue
        for pattern in patterns:
            try:
                match = re.match(pattern, t, re.IGNORECASE)
            except re.error:
                continue
            if not match:
                continue
            prefix, number = match.group(1), int(match.group(2))
            slot = groups.setdefault(prefix, {"numbers": set(), "count": 0,
                                              "points": [], "samples": []})
            slot["numbers"].add(number)
            slot["count"] += 1
            if len(slot["points"]) < 60:
                slot["points"].append([round(rec.get("x") or 0), round(rec.get("y") or 0)])
            if t not in slot["samples"]:
                slot["samples"].append(t)
            break
    result = {}
    for prefix, slot in groups.items():
        if len(slot["numbers"]) < 2:
            continue
        numbers = sorted(slot["numbers"])
        result[prefix] = {
            "count": len(numbers),
            "range": f"{numbers[0]}~{numbers[-1]}",
            "missing": [n for n in range(numbers[0], numbers[-1] + 1) if n not in slot["numbers"]],
            "label_occurrences": slot["count"],
            "samples": slot["samples"][:6],
            "points": slot["points"][:40],
        }
    return result


def check_consistency(groups, project_cap, numbering, rules):
    """容量自洽：项目总容量 ÷ 单元容量 = 应有多少台；再与标注次数、编号个数比对。"""
    checks = []
    if not groups:
        return checks, {"unit": None, "derived_count": None}

    unit_key = min(groups, key=lambda k: k[0])
    unit = groups[unit_key]
    if project_cap and project_cap["mw"] > unit_key[0]:
        derived = project_cap["mw"] / unit_key[0]
        status = "ok"
        if abs(derived - unit["count"]) / derived > 0.05:
            status = "mismatch"
        checks.append({
            "check": "容量反推台数 vs 容量标注出现次数",
            "detail": (f"项目 {project_cap['mw']}MW ÷ 单元 {unit_key[0]}MW = {derived:.0f} 台；"
                       f"图上容量标注出现 {unit['count']} 次"),
            "derived": round(derived, 2),
            "observed": unit["count"],
            "status": status,
            "note": "出现次数可能是每台重复标注所致，不能直接当台数。"
                    if status == "mismatch" else "两者一致，台数可信。",
        })
        derived_count = round(derived, 2)
    else:
        derived_count = None
        checks.append({
            "check": "容量反推台数",
            "detail": "未找到项目总容量，无法反推；只能报告标注出现次数",
            "status": "review",
        })

    pcs_patterns = next((r.get("patterns", []) for r in rules.get("component_rules", [])
                         if r.get("component") == "pcs_unit"), [])
    typical_ratios = rules.get("pairing", {}).get("typical_ratios", [])

    for prefix, info in numbering.items():
        is_pcs = any(p and p.lower() in prefix.lower() for p in pcs_patterns)
        if is_pcs and derived_count:
            # PCS 不是一舱一台：按舱:PCS 配比校验，不能直接拿舱台数比对
            ratio = derived_count / info["count"]
            typical = any(abs(ratio - x / y) < 0.15 for x, y in typical_ratios)
            checks.append({
                "check": f"编号 {prefix} 台数 vs 配比",
                "detail": (f"{prefix} {info['count']} 台（{info['range']}）；"
                           f"舱 {derived_count:.0f} 台 → 舱:{prefix} = {ratio:.1f}:1；"
                           f"常见 {'、'.join(f'{x}:{y}' for x, y in typical_ratios)}"),
                "status": "ok" if typical else "review",
                "note": "落在常见配比内" if typical else "不在常见配比内，仅提示——不同厂家方案会不同",
            })
        elif derived_count:
            ratio = derived_count / max(info["count"], 1)
            near_int = round(ratio) if ratio >= 1.5 else None
            if abs(derived_count - info["count"]) / max(derived_count, 1) <= 0.05:
                checks.append({
                    "check": f"编号 {prefix} 台数 vs 容量反推台数",
                    "detail": f"{prefix} 编号 {info['count']} 台（{info['range']}）；容量反推 {derived_count:.0f} 台",
                    "status": "ok",
                })
            elif near_int and 2 <= near_int <= 8 and abs(ratio - near_int) <= 0.1:
                # 一拖多（1 台设备带 N 个单元）不是错，是配比；直接判 mismatch 会制造假问题
                checks.append({
                    "check": f"编号 {prefix} 台数 vs 容量反推台数",
                    "detail": (f"{prefix} 编号 {info['count']} 台（{info['range']}）；容量反推 {derived_count:.0f} 台，"
                               f"约 1:{near_int} 配比"),
                    "status": "review",
                    "note": "疑似一拖多（1 台带 N 个单元），按配比核对，不判不一致",
                })
            else:
                checks.append({
                    "check": f"编号 {prefix} 台数 vs 容量反推台数",
                    "detail": f"{prefix} 编号 {info['count']} 台（{info['range']}）；容量反推 {derived_count:.0f} 台",
                    "status": "mismatch",
                    "note": "两者对不上：先确认是分期建设、编号漏标，还是这套编号不是该设备",
                })
        else:
            checks.append({
                "check": f"编号 {prefix} 台数",
                "detail": f"{prefix} 编号 {info['count']} 台（{info['range']}）",
                "status": "review",
                "note": "缺项目总容量，无法反推校验",
            })
        if info["missing"]:
            checks.append({
                "check": f"编号 {prefix} 缺号",
                "detail": f"缺 {','.join(map(str, info['missing']))}",
                "status": "review",
            })
    return checks, {"unit": f"{unit_key[0]}MW/{unit_key[1]}MWh",
                    "derived_count": derived_count}


def check_ratio(numbering, rules):
    """舱:PCS 配比提示——只在能认出「舱」和「PCS」两组编号时才做。

    旧版拿台数最多的两个前缀硬配（实测 T-2 把「PCS:DCDC = 2:1」当配比报 ok，
    两者都是设备，这个比值没有工程含义）。认不出舱就直接不报。
    """
    ratios = rules.get("pairing", {}).get("typical_ratios", [])
    comps = {r.get("component"): r.get("patterns", []) for r in rules.get("component_rules", [])}
    pcs_pat = comps.get("pcs_unit", [])
    cont_pat = comps.get("battery_container", [])
    pcs = [p for p in numbering if any(x and x.lower() in p.lower() for x in pcs_pat)]
    cont = [p for p in numbering if any(x and x.lower() in p.lower() for x in cont_pat)]
    if not pcs or not cont:
        return []
    a, b = cont[0], pcs[0]
    if not numbering[b]["count"]:
        return []
    ratio = numbering[a]["count"] / numbering[b]["count"]
    typical = any(abs(ratio - x / y) < 0.15 for x, y in ratios)
    return [{
        "check": f"配比 {a}:{b}",
        "detail": f"{numbering[a]['count']} : {numbering[b]['count']} = {ratio:.2f} : 1",
        "status": "ok" if typical else "review",
        "note": "落在常见比例内" if typical else "不在常见比例（2:1 / 1:1 / 4:1）内，仅提示，不同厂家方案会不同",
    }]


UNIT_TO_MW = {"MW": 1.0, "MVA": 1.0, "MWp": 1.0, "kVA": 0.001, "kW": 0.001,
              "W": 1e-6, "Wp": 1e-6, "MWh": 1.0}
#: 容量单位换算到 MW（Wp/W 只用于组件功率，不参与台数反推）


def scan_systems(texts, rules):
    """按 system_rules 认这套图里有哪些系统（储能 / 光伏 / 风电 / 集电 / 升压…）。

    旧版把「能源类型」写死成"有图名就是储能"，光伏风电图纸会被直接标成储能。
    """
    out: dict = {}
    for rec in texts:
        t = norm(rec.get("text"))
        if not t or len(t) > 60:
            continue
        for rule in rules.get("system_rules", []):
            if not any(p and p in t for p in rule.get("patterns", [])):
                continue
            slot = out.setdefault(rule["system"], {
                "system": rule["system"], "label": rule.get("label", rule["system"]),
                "energy": bool(rule.get("energy")), "count": 0, "samples": [],
            })
            slot["count"] += 1
            if len(slot["samples"]) < 5 and t not in slot["samples"]:
                slot["samples"].append(t)
            break
    return out


def scan_capacity_kinds(texts, rules):
    """通用容量台账：按上下文判「这是项目容量、单机容量、逆变器容量还是组件功率」。

    储能那套「MW/MWh 成对」的解析（`extract_capacities`）只认电池舱，光伏风电的
    总容量是单个 MWp/MW，必须另走一条。这里不做台数结论，只把值、单位、上下文摆出来。
    """
    specs = rules.get("capacity_kinds") or []
    rows: dict = {}
    for rec in texts:
        t = norm(rec.get("text"))
        if not t or len(t) > 80:
            continue
        for spec in specs:
            ctx = spec.get("context") or []
            if ctx and not any(c and c in t for c in ctx):
                continue
            try:
                regex = re.compile(spec["pattern"])
            except re.error:
                continue
            match = regex.search(t)
            if not match:
                continue
            try:
                value = float(match.group(1))
            except (TypeError, ValueError):
                continue
            unit = match.group(2) if (match.lastindex or 0) >= 2 else ""
            key = (spec["kind"], value, unit)
            slot = rows.setdefault(key, {
                "kind": spec["kind"], "label": spec.get("label", spec["kind"]),
                "value": value, "unit": unit,
                "mw": round(value * UNIT_TO_MW.get(unit, 1.0), 6),
                "count": 0, "samples": [],
            })
            slot["count"] += 1
            if len(slot["samples"]) < 3 and t not in slot["samples"]:
                slot["samples"].append(t)
    return list(rows.values())


def _find_numbering(numbering, keywords):
    """按前缀词/样本文字找编号组（风机、逆变器这类设备编号）。"""
    for prefix, info in numbering.items():
        blob = f"{prefix} {' '.join(info.get('samples') or [])}"
        if any(k and k.lower() in blob.lower() for k in keywords):
            return prefix, info
    return None, None


def derive_capacity_checks(kinds, numbering, systems, rules):
    """按能源类型反推台数，并把「规则没实测过」这件事写进结论。

    储能：项目容量 ÷ 单舱容量（沿用 check_consistency 的口径，这里不重复）；
    风电：项目容量 ÷ 单机容量 → 风机台数，与风机编号比对；
    光伏：只有 MWp（直流侧）时不反推逆变器台数——直交流比 1.1~1.3 是设计选择，
          工具不替设计定；有交流侧容量（MW/MVA）时才除。
    """
    checks = []
    verified = rules.get("rules_verified") or {}
    energies = [s for s in systems.values() if s.get("energy")]
    kinds = {k["kind"]: k for k in kinds}

    total = kinds.get("total")
    turbine = kinds.get("turbine_unit")
    inverter = kinds.get("inverter_unit")
    module = kinds.get("module_power")
    blocks = kinds.get("block_count")

    if total and turbine and total["unit"] not in ("MWp", "MWh"):
        derived = total["mw"] / turbine["mw"] if turbine["mw"] else 0
        prefix, info = _find_numbering(numbering, ["风机", "WTG", "WT", "F"])
        if prefix:
            ok = abs(derived - info["count"]) / max(derived, 1) <= 0.05
            checks.append({
                "check": "风电装机台数 vs 风机编号",
                "detail": (f"项目 {total['value']:g}{total['unit']} ÷ 单机 {turbine['value']:g}"
                           f"{turbine['unit']} = {derived:.0f} 台；风机编号 {prefix} {info['count']} 台"
                           f"（{info['range']}）"),
                "status": "ok" if ok else "mismatch",
                "note": "容量反推与编号一致" if ok else "两者不一致：先确认是分期建设还是编号漏标",
            })
        else:
            checks.append({
                "check": "风电装机台数",
                "detail": f"项目 {total['value']:g}{total['unit']} ÷ 单机 {turbine['value']:g}{turbine['unit']} = {derived:.0f} 台；图上没找到风机编号",
                "status": "review",
            })
    elif total and total["unit"] == "MWp" and turbine:
        checks.append({
            "check": "风电装机台数",
            "detail": "总容量标的是 MWp（直流侧口径），单机容量是 MW，两者不能直接相除",
            "status": "review",
            "note": "先确认总容量是交流侧还是直流侧，再定口径",
        })

    if total and total["unit"] == "MWp":
        if module and module["value"]:
            n_mod = total["mw"] * 1e6 / module["value"]
            detail = (f"项目 {total['value']:g}MWp ÷ 单块 {module['value']:g}{module['unit']} "
                      f"≈ {n_mod:,.0f} 块组件")
            status = "review"
            note = "按组件功率反推块数，损耗/超配未计；只作量级核对"
            if blocks and blocks["value"]:
                diff = abs(n_mod - blocks["value"]) / max(n_mod, 1)
                status = "ok" if diff <= 0.1 else "mismatch"
                detail += f"；图上标注组件数量 {blocks['value']:g} 块"
                note = "与图上数量一致（±10%）" if status == "ok" else "与图上数量差 >10%，核对超配与损耗"
            checks.append({"check": "光伏组件块数 vs 装机容量", "detail": detail,
                           "status": status, "note": note})
        if inverter:
            checks.append({
                "check": "光伏逆变器台数",
                "detail": (f"总容量是 {total['value']:g}MWp（直流侧），逆变器 {inverter['value']:g}"
                           f"{inverter['unit']}；缺少交流侧容量，未反推台数"),
                "status": "review",
                "note": "直交流比通常 1.1~1.3，MWp 除逆变器容量会把台数算多；需交流侧容量（MW/MVA）",
            })
    elif total and inverter and total["unit"] in ("MW", "MVA"):
        derived = total["mw"] / inverter["mw"] if inverter["mw"] else 0
        prefix, info = _find_numbering(numbering, ["逆变器", "INV", "NBQ"])
        if prefix:
            ok = abs(derived - info["count"]) / max(derived, 1) <= 0.05
            checks.append({
                "check": "逆变器台数 vs 编号",
                "detail": (f"交流侧 {total['value']:g}{total['unit']} ÷ 单台 {inverter['value']:g}"
                           f"{inverter['unit']} = {derived:.0f} 台；编号 {prefix} {info['count']} 台"),
                "status": "ok" if ok else "mismatch",
            })
        else:
            checks.append({
                "check": "逆变器台数",
                "detail": f"交流侧 {total['value']:g}{total['unit']} ÷ 单台 {inverter['value']:g}{inverter['unit']} = {derived:.0f} 台；图上没找到逆变器编号",
                "status": "review",
            })

    unverified = [s["label"] for s in energies if verified.get(s["system"]) is False]
    if unverified:
        checks.append({
            "check": "规则验证状态",
            "detail": f"{'、'.join(unverified)} 的词表尚无真实图纸验证（储能已实测）",
            "status": "review",
            "note": "命中只作线索：首次用于新类型图纸时，请抽 3~5 处标注与图面核对",
        })
    return checks


def sheet_sort_key(sheet_no: str):
    """图号排序：数字段按数值排，字面段按字面排，避免 'T-3-10' 排到 'T-3-2' 前面。"""
    parts = []
    for piece in re.split(r"[-_]", sheet_no):
        parts.append((0, int(piece)) if piece.isdigit() else (1, piece))
    return parts


def scan_sheets(texts, rules):
    """图号 + 图名配对。补图前的中间版常出现『目录列了 N 张、图里只有 N-1 张』。"""
    cfg = rules.get("sheet_index", {})
    patterns = cfg.get("sheet_no_patterns", [])
    max_len = int(cfg.get("name_max_len", 26))

    sheet_recs = []
    for rec in texts:
        t = norm(rec.get("text"))
        if not t or len(t) > 20:
            continue
        for pattern in patterns:
            try:
                match = re.match(pattern, t)
            except re.error:
                continue
            if match:
                sheet_recs.append((match.group(1), rec))
                break

    if not sheet_recs:
        return [], []

    name_recs = []
    for rec in texts:
        t = norm(rec.get("text"))
        if 4 <= len(t) <= max_len and re.search(r"[\u4e00-\u9fff]", t):
            name_recs.append(rec)

    best_by_no: dict = {}
    for sheet_no, rec in sheet_recs:
        best, best_dist = None, float("inf")
        for cand in name_recs:
            if cand is rec:
                continue
            dx = (cand.get("x") or 0) - (rec.get("x") or 0)
            dy = (cand.get("y") or 0) - (rec.get("y") or 0)
            if dx < -200:
                continue  # 图名一般在图号右侧或正上方
            dist = math.hypot(dx * 0.4, dy)
            if dist < best_dist:
                best, best_dist = cand, dist
        entry = {
            "sheet_no": sheet_no,
            "name": norm(best.get("text")) if best else None,
            "name_distance": round(best_dist, 1) if best else None,
            "x": round(rec.get("x") or 0),
            "y": round(rec.get("y") or 0),
            "layer": rec.get("layer"),
        }
        prev = best_by_no.get(sheet_no)
        if not prev or (entry["name_distance"] or 1e18) < (prev["name_distance"] or 1e18):
            best_by_no[sheet_no] = entry

    ordered = sorted(best_by_no.values(), key=lambda s: sheet_sort_key(s["sheet_no"]))
    # 按前缀聚类：单次出现的 GZ-1 / M-1 / Z-1 多是材料代号或图例编号，不算图号
    prefix_count = collections.Counter(s["sheet_no"].split("-")[0] for s in ordered)
    min_group = int(cfg.get("min_group", 2))
    must_contain = cfg.get("name_must_contain", [])
    sheets, suspects = [], []
    for entry in ordered:
        prefix = entry["sheet_no"].split("-")[0]
        if prefix_count[prefix] < min_group:
            suspects.append(entry)
            continue
        # 正式图名几乎都带「图」或「表」；图例里的「H（沟深）」不带
        if must_contain and not any(w in (entry.get("name") or "") for w in must_contain):
            suspects.append(entry)
            continue
        sheets.append(entry)
    return sheets, suspects


def scan_index_table(texts, rules):
    """指标表：同 y 带、关键词右侧的数字视为一行。只抽候选，不做计算。"""
    cfg = rules.get("index_table", {})
    keywords = cfg.get("keywords", [])
    refuses = cfg.get("exclude_contains", [])
    y_tol = float(cfg.get("y_tolerance", 60))
    max_dx = float(cfg.get("max_dx", 4000))

    numeric = []
    for rec in texts:
        t = norm(rec.get("text"))
        if t and len(t) <= 16 and re.fullmatch(r"[\d.,%，]+", t):
            numeric.append(rec)

    rows = []
    for rec in texts:
        t = norm(rec.get("text"))
        if not t:
            continue
        if any(bad and bad in t for bad in refuses):
            continue
        hit = next((k for k in keywords if k in t), None)
        if not hit:
            continue
        x, y = rec.get("x") or 0, rec.get("y") or 0
        values = []
        for cand in numeric:
            if abs((cand.get("y") or 0) - y) > y_tol:
                continue
            dx = (cand.get("x") or 0) - x
            if not (0 <= dx <= max_dx):
                continue
            v = norm(cand.get("text"))
            if v not in values:
                values.append(v)
        rows.append({
            "item": t[:40],
            "keyword": hit,
            "values": values[:4],
            "x": round(x),
            "y": round(y),
            "layer": rec.get("layer"),
        })
    return rows


def scan_specs(texts, rules):
    """技术参数：混凝土/钢筋/承载力/压实/镀锌/保护层/规范号。"""
    out = []
    for rule in rules.get("spec_patterns", []):
        try:
            regex = re.compile(rule["pattern"])
        except re.error:
            continue
        hits = []
        for rec in texts:
            t = norm(rec.get("text"))
            if not t:
                continue
            for match in regex.finditer(t):
                value = match.group(1) if match.groups() else match.group(0)
                hits.append({"value": value, "text": t[:80],
                             "x": round(rec.get("x") or 0), "y": round(rec.get("y") or 0)})
        if not hits:
            continue
        counter = collections.Counter(h["value"] for h in hits)
        out.append({
            "key": rule["key"],
            "values": dict(counter.most_common(8)),
            "count": len(hits),
            "samples": hits[:4],
        })
    return out


def scan_trenches(texts, rules):
    """电缆沟按做法分类：多标签打标 + 断面尺寸抽取。

    为什么值得单独一节
    ------------------
    电缆沟在图上不是一个构件，而是按做法分成好几张图（混凝土/砖砌/过公路/盖板），
    算量口径也按做法分开。按关键词把标注归到做法上，可以直接对上图纸清单与算量科目。
    次数只是标注出现次数，不是长度、也不是段数——长度必须回几何量。
    """
    cfg = rules.get("trench_classify", {})
    anchor = cfg.get("anchor", "电缆沟")
    types = cfg.get("types", [])
    size_regexes = []
    for pat in cfg.get("size_patterns", []):
        try:
            size_regexes.append(re.compile(pat))
        except re.error:
            continue

    tags = collections.Counter()
    combo = collections.Counter()
    sizes = collections.Counter()
    samples = collections.defaultdict(list)
    total = 0
    for rec in texts:
        t = norm(rec.get("text"))
        if not t or anchor not in t:
            continue
        total += 1
        hit = [ty["key"] for ty in types if any(pat in t for pat in ty.get("patterns", []))]
        for key in hit:
            tags[key] += 1
            if len(samples[key]) < 3:
                samples[key].append(t[:60])
        if hit:
            combo["+".join(sorted(hit))] += 1
        for rx in size_regexes:
            for m in rx.finditer(t):
                sizes[f"{m.group(1)}X{m.group(2)}"] += 1
    return {"total": total, "tags": dict(tags.most_common()), "combos": dict(combo.most_common(6)),
            "sizes": dict(sizes.most_common(8)), "samples": {k: v for k, v in samples.items()}}


def diff_sheets(current, other):
    """双版比对：图号集合差集，用来抓『补图前后少了一张』。"""
    cur = {s["sheet_no"]: s.get("name") for s in current}
    oth = {s["sheet_no"]: s.get("name") for s in other}
    return {
        "only_in_current": sorted(set(cur) - set(oth), key=sheet_sort_key),
        "only_in_other": sorted(set(oth) - set(cur), key=sheet_sort_key),
        "common": sorted(set(cur) & set(oth), key=sheet_sort_key),
        "name_diff": [
            {"sheet_no": no, "current": cur[no], "other": oth[no]}
            for no in sorted(set(cur) & set(oth), key=sheet_sort_key)
            if cur[no] and oth[no] and cur[no] != oth[no]
        ],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="新能源场站总图与土建基础识图候选")
    ap.add_argument("detail_json", help="cad_scan --detail-json 产出的详情 JSON")
    ap.add_argument("--out-dir", default=".", help="输出目录")
    ap.add_argument("--source-drawing", help="原图路径（用于补齐 source_sha256）")
    ap.add_argument("--compare-json", help="另一版详情 JSON，用于图纸清单双版比对（抓缺图/改名）")
    args = ap.parse_args()

    detail_path = Path(args.detail_json)
    if not detail_path.is_file():
        raise SystemExit(f"[new-energy] 找不到详情 JSON：{detail_path}")
    data = json.loads(detail_path.read_text(encoding="utf-8"))
    texts = data.get("text_records") or []
    if not texts:
        raise SystemExit("[new-energy] 详情 JSON 里没有 text_records；请用 --with-mtext 重扫")

    rules = load_rules()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = detail_path.stem.replace("_detail", "").replace(".detail", "")

    views = scan_views(texts, rules)
    components = scan_components(texts, rules)
    groups = extract_capacities(texts, rules)
    project_cap = find_project_capacity(texts, groups, rules)
    numbering = count_numbering(texts, rules)
    systems = scan_systems(texts, rules)
    capacity_kinds = scan_capacity_kinds(texts, rules)
    checks, capacity_summary = check_consistency(groups, project_cap, numbering, rules)
    checks += check_ratio(numbering, rules)
    checks += derive_capacity_checks(capacity_kinds, numbering, systems, rules)
    energy_labels = [s["label"] for s in systems.values() if s.get("energy")]
    unverified = [s["label"] for s in systems.values()
                  if s.get("energy") and (rules.get("rules_verified") or {}).get(s["system"]) is False]

    sheets, sheet_suspects = scan_sheets(texts, rules)
    trenches = scan_trenches(texts, rules)
    index_rows = scan_index_table(texts, rules)
    specs = scan_specs(texts, rules)

    sheet_diff = None
    if args.compare_json:
        other_path = Path(args.compare_json)
        if other_path.is_file():
            other_data = json.loads(other_path.read_text(encoding="utf-8"))
            other_sheets, _ = scan_sheets(other_data.get("text_records") or [], rules)
            sheet_diff = diff_sheets(sheets, other_sheets)
            sheet_diff["other_source"] = str(other_path)
            if sheet_diff["only_in_other"]:
                checks.append({
                    "check": "图纸清单双版比对",
                    "detail": (f"另一版另有 {len(sheet_diff['only_in_other'])} 张："
                               f"{'、'.join(sheet_diff['only_in_other'][:6])}"),
                    "status": "review",
                    "note": "对方图号多出来，说明本版是补图之前的中间版",
                })

    source_sha = None
    if args.source_drawing:
        import hashlib
        p = Path(args.source_drawing)
        if p.is_file():
            digest = hashlib.sha256()
            with open(p, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    digest.update(chunk)
            source_sha = digest.hexdigest()

    by_component = collections.Counter(c["component"] for c in components)
    payload = {
        "contract": CONTRACT,
        "final_quantity": False,
        "kind": "new_energy_site_candidate",
        "source": str(detail_path),
        "source_sha256": source_sha,
        "rule_id": rules.get("rule_id"),
        "units": {"drawing": "unknown", "note": "单位需按图框或坐标跨度确认；总图常为 m，基础图常为 mm"},
        "views": views,
        "components": components,
        "component_counts": dict(by_component),
        "capacity": {
            "project": project_cap,
            "units_found": {
                f"{k[0]}MW/{k[1]}MWh": {"label_occurrences": v["count"], "samples": v["samples"]}
                for k, v in groups.items()
            },
            "summary": capacity_summary,
            "kinds": capacity_kinds,
        },
        "systems": systems,
        "energy_types": energy_labels,
        "rules_verified": rules.get("rules_verified"),
        "numbering": numbering,
        "sheets": sheets,
        "trenches": trenches,
        "sheet_suspects": sheet_suspects,
        "sheet_diff": sheet_diff,
        "index_table": index_rows,
        "specs": specs,
        "checks": checks,
        "review_items": rules.get("review_items", []),
        "notes": data.get("notes", []),
    }

    json_path = out_dir / f"{stem}.newenergy.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- 可读报告
    lines = [
        f"# 新能源场站识图 · {detail_path.name}",
        "",
        f"- 契约：`{CONTRACT}`｜`final_quantity=false`",
        f"- 文字记录：{len(texts)} 条",
        f"- 能源类型：{' / '.join(energy_labels) if energy_labels else '未判定'}"
        + (f"（{'、'.join(unverified)} 词表尚未用真实图纸验证）" if unverified else ""),
        "",
        "## 一、图纸类型",
        "",
    ]
    if views:
        seen = {}
        for v in views:
            seen.setdefault(v["view_type"], []).append(v["text"])
        lines.append("| 类型 | 图名证据 |")
        lines.append("|---|---|")
        for vt, names in seen.items():
            lines.append(f"| {vt} | {'；'.join(sorted(set(names))[:4])} |")
    else:
        lines.append("- 未识别到图纸类型（缺图名文字）")

    lines += ["", "## 二、容量自洽校验", ""]
    if groups:
        lines.append("| 容量标注 | 性质 | 出现次数 | 证据样本 |")
        lines.append("|---|---|---|---|")
        project_key = (project_cap["mw"], project_cap["mwh"]) if project_cap else None
        for key, val in sorted(groups.items()):
            nature = "项目总容量" if key == project_key else "单元容量"
            sample = val["samples"][0][:40] if val["samples"] else ""
            lines.append(f"| {key[0]}MW/{key[1]}MWh | {nature} | {val['count']} | {sample} |")
        lines.append("")
    kinds_shown = [k for k in capacity_kinds
                   if not (k["kind"] == "total" and k["unit"] in ("MW", "MWh")
                           and project_cap and abs(k["value"] - project_cap["mw"]) < 1e-6)]
    if kinds_shown:
        lines.append("| 性质 | 值 | 出现次数 | 证据样本 |")
        lines.append("|---|---|---|---|")
        for k in sorted(kinds_shown, key=lambda x: (x["kind"], -x["mw"])):
            sample = k["samples"][0][:36] if k["samples"] else ""
            val = f"{k['value']:g} {k['unit']}".strip()
            lines.append(f"| {k['label']} | {val} | {k['count']} | {sample} |")
        lines.append("")
        if any(k["unit"] == "MWp" for k in capacity_kinds):
            lines.append("> 总容量标 MWp 是**直流侧**口径；逆变器按交流侧容量选型，"
                         "直交流比 1.1~1.3 是设计选择——MWp 不能直接除逆变器容量反推台数。")
            lines.append("")
    lines.append("| 校验 | 内容 | 结论 |")
    lines.append("|---|---|---|")
    for c in checks:
        lines.append(f"| {c['check']} | {c.get('detail', '')} | {c['status']} |")
    if not checks:
        lines.append("| — | 缺容量标注，无法校验 | review |")

    lines += ["", "## 三、编号台账（唯一化后）", ""]
    if numbering:
        lines.append("| 前缀 | 台数 | 序号范围 | 缺号 | 标注出现次数 |")
        lines.append("|---|---|---|---|---|")
        for prefix, info in sorted(numbering.items()):
            lines.append(f"| {prefix} | {info['count']} | {info['range']} | "
                         f"{','.join(map(str, info['missing'])) or '无'} | {info['label_occurrences']} |")
    else:
        lines.append("- 未识别到成组编号（前缀+序号）")

    lines += ["", "## 四、构件候选", ""]
    if by_component:
        lines.append("| 构件 | 命中标注数 |")
        lines.append("|---|---|")
        for comp, count in by_component.most_common():
            label = next((c["label"] for c in components if c["component"] == comp), comp)
            lines.append(f"| {label} | {count} |")
        lines.append("")
        lines.append("> 命中标注数是文字里出现该构件的次数，**不是构件台数**——说明条文会把"
                     "「电池舱」「PCS」反复写很多遍。台数以编号台账与容量反推为准。")
    else:
        lines.append("- 未命中构件词表")

    lines += ["", "## 五、图纸清单", ""]
    if sheets:
        lines.append("| 图号 | 图名 | 证据坐标 |")
        lines.append("|---|---|---|")
        for sheet in sheets:
            lines.append(f"| {sheet['sheet_no']} | {sheet.get('name') or '（未配到图名）'} "
                         f"| X{sheet['x']} Y{sheet['y']} |")
        lines.append("")
        lines.append(f"共 {len(sheets)} 个图号。")
        if sheet_suspects:
            pairs = "、".join(f"{s['sheet_no']}（{s.get('name') or '无图名'}）" for s in sheet_suspects[:8])
            lines.append("")
            lines.append(f"> 另有 {len(sheet_suspects)} 个疑似非图号（前缀过少或图名不含"
                         f"『图/表』，多为材料代号/图例编号），已排除在清单外：{pairs}")
    else:
        lines.append("- 未识别到图号（图号格式可能不在规则内）")

    if sheet_diff:
        lines += ["", "### 双版比对", ""]
        lines.append(f"- 另一版：`{sheet_diff.get('other_source')}`")
        lines.append(f"- 两版共有：{len(sheet_diff['common'])} 张")
        if sheet_diff["only_in_current"]:
            lines.append(f"- 仅本版有：{'、'.join(sheet_diff['only_in_current'])}")
        if sheet_diff["only_in_other"]:
            lines.append(f"- 仅另一版有：**{'、'.join(sheet_diff['only_in_other'])}**（本版缺这些）")
        for nd in sheet_diff["name_diff"][:6]:
            lines.append(f"- 图名不一致 {nd['sheet_no']}：本版「{nd['current']}」/ 另一版「{nd['other']}」")

    lines += ["", "## 六、主要经济技术指标（候选）", ""]
    if index_rows:
        lines.append("| 项目 | 同行数字候选 | 坐标 |")
        lines.append("|---|---|---|")
        seen = set()
        for row in index_rows:
            key = (row["item"], tuple(row["values"]))
            if key in seen:
                continue
            seen.add(key)
            lines.append(f"| {row['item']} | {' / '.join(row['values']) or '（未配到数字）'} "
                         f"| X{row['x']} Y{row['y']} |")
        lines.append("")
        lines.append("> 数字按同 y 带配对，可能串行；只作候选，不做计算。")
    else:
        lines.append("- 未命中指标表关键词。指标表若是图片/OLE/外部参照，文字层读不到——"
                     "改用 PDF 版核对，或人工确认；不要因此认为图上没有指标表。")

    lines += ["", "## 七、技术参数（候选）", ""]
    if specs:
        lines.append("| 参数 | 取值（出现次数） |")
        lines.append("|---|---|")
        for spec in specs:
            vals = "；".join(f"{k}×{v}" for k, v in spec["values"].items())
            lines.append(f"| {spec['key']} | {vals} |")
    else:
        lines.append("- 未命中材料/参数关键词")

    lines += ["", "## 八、电缆沟做法分类", ""]
    if trenches["total"]:
        lines.append(f"含「{rules.get('trench_classify', {}).get('anchor', '电缆沟')}」的标注共 {trenches['total']} 条。"
                     "次数是标注出现次数，**不是沟长、也不是段数**。")
        lines.append("")
        lines += ["| 做法标签 | 标注条数 | 样本 |", "|---|---|---|"]
        for key, cnt in trenches["tags"].items():
            sample = (trenches["samples"].get(key) or [""])[0]
            lines.append(f"| {key} | {cnt} | {sample} |")
        if trenches["combos"]:
            lines.append("")
            lines.append("做法组合：" + "；".join(f"{k}（{v}）" for k, v in trenches["combos"].items()))
        if trenches["sizes"]:
            lines.append("")
            lines.append("断面尺寸候选：" + "、".join(f"{k}（{v} 处）" for k, v in trenches["sizes"].items()))
        if not trenches["tags"]:
            lines.append("")
            lines.append("> 标注里没有出现做法关键词，需人工看图判断沟型。")
    else:
        lines.append("未命中电缆沟标注。")

    lines += ["", "## 九、复核项", ""]
    for item in rules.get("review_items", []):
        lines.append(f"- {item}")

    lines += ["", "---", "",
              "边界：只给候选与证据，不出量、不判规范符合性、不替代人工确认。",
              "前置建议：本类图纸多由既有项目套改，识图前先跑 `cad_hygiene.sh` 做归属判定。"]
    md_path = out_dir / f"{stem}.newenergy.md"
    md_path.write_text("\n".join(lines), encoding="utf-8")

    # ---- 台账
    csv_path = out_dir / f"{stem}.newenergy.csv"
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        writer.writerow(["类别", "构件/编号", "命中文字", "图层", "X", "Y", "图框"])
        for c in components:
            writer.writerow(["构件", c["label"], c["text"], c["layer"], c["x"], c["y"], c["sheet"]])
        for prefix, info in numbering.items():
            for sample in info["samples"]:
                writer.writerow(["编号", prefix, sample, "", "", "", ""])

    print(f"构件候选 {len(components)} 条 / 编号组 {len(numbering)} 个 / 校验 {len(checks)} 项")
    for c in checks:
        print(f"  [{c['status']}] {c['check']}：{c.get('detail', '')}")
    print(f"输出：\n  {json_path}\n  {md_path}\n  {csv_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
