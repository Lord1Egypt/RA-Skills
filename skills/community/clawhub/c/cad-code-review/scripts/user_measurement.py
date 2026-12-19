#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""user_measurement.py — 用户上传实测值 → 合规 E1 观测适配器。

定位（依据用户 2026-12-17 纠正）：
  * 本 skill 审图纸；计算书/勘察报告等资料由用户上传；
  * skill 依据法律法规条文（threshold.expr）验算这些数值，不参考已有计算结论；
  * 因此缺的不是"现成计算书"，而是"把用户提供的实测值安全送进判定"的通道。

零伪造硬约束（缺一不可，否则拒绝计入 E1、强制人工）：
  1. 必须按 rule_id 精确绑定；不得凭数值猜构件语义。
  2. 必须显式声明单位（mm/cm/m）；按规则目标单位换算。
  3. 必须带非退化 bbox（面积>0）与有效图层名。
  4. 必须带来源出处（source：图号+位置/计算书页+条目），不得为空。
  5. 数值必须是有限实数且非 0（0 值无物理意义）。
  6. 仅产出观测候选；是否 counted 由 rule_eval.judge 按 M1+E1 决定，本模块不裁决。

不做什么：不生成数值、不推算缺失字段、不替换图面候选、不修改规则库。
"""
from __future__ import annotations

from typing import Any

SEMANTIC_UNIT_FACTORS = {
    "m": {"mm": 0.001, "cm": 0.01, "m": 1.0},
    "mm": {"mm": 1.0, "cm": 10.0, "m": 1000.0},
    "cm": {"mm": 0.1, "cm": 1.0, "m": 100.0},
}
VALID_UNITS = ("mm", "cm", "m")


def _finite_float(v: Any) -> float | None:
    if isinstance(v, bool):
        return None
    if not isinstance(v, (int, float)):
        return None
    f = float(v)
    return f if f == f and f not in (float("inf"), float("-inf")) else None


def _nondegenerate_bbox(box: Any) -> bool:
    if not isinstance(box, (list, tuple)) or len(box) != 4:
        return False
    try:
        x0, y0, x1, y1 = [float(v) for v in box]
    except (TypeError, ValueError):
        return False
    return (x1 - x0) * (y1 - y0) != 0.0


def _valid_layer(layer: Any) -> bool:
    return isinstance(layer, str) and bool(layer.strip()) and not layer.strip().startswith("#")


def load_user_measurements(payload: dict | None) -> dict:
    """加载并校验用户实测 JSON，返回 {by_rule, reject, meta}。

    输入格式（顶层对象）：
    {
      "schema": "user_measurements/v1",
      "measurements": [
        {
          "rule_id": "FIRE-EVAC-EXIT-W01",
          "value": 1500, "unit": "mm",
          "bbox": [10,20,30,40], "layer": "A-DOOR",
          "element": "疏散出口门",
          "source": "建施-12 1轴疏散门 / 计算书P3 条目2",
          "note": "用户现场实测净宽（可选）"
        }
      ]
    }
    """
    meta = {"schema": "", "total": 0, "accepted": 0, "rejected": 0}
    by_rule: dict[str, list[dict]] = {}
    reject: list[dict] = []
    if not isinstance(payload, dict):
        return {"by_rule": by_rule, "reject": reject,
                "meta": {**meta, "error": "顶层必须是 JSON 对象"}}
    meta["schema"] = str(payload.get("schema") or "")
    rows = payload.get("measurements") or []
    if not isinstance(rows, list):
        return {"by_rule": by_rule, "reject": reject,
                "meta": {**meta, "error": "measurements 必须是数组"}}
    meta["total"] = len(rows)
    for idx, row in enumerate(rows):
        rid = str((row or {}).get("rule_id") or "") if isinstance(row, dict) else ""
        reasons: list[str] = []
        if not isinstance(row, dict):
            reject.append({"index": idx, "rule_id": rid, "reasons": ["条目非对象"]})
            meta["rejected"] += 1
            continue
        value = _finite_float(row.get("value"))
        unit = str(row.get("unit") or "").strip().lower()
        bbox = row.get("bbox")
        layer = row.get("layer")
        source = str(row.get("source") or "").strip()
        if not rid:
            reasons.append("缺 rule_id")
        if value is None:
            reasons.append("value 非有限实数")
        elif value == 0.0:
            reasons.append("value=0 无物理意义")
        if unit not in VALID_UNITS:
            reasons.append(f"unit 非法或缺失（仅 {VALID_UNITS}）")
        if not _nondegenerate_bbox(bbox):
            reasons.append("bbox 缺失或退化（面积=0）")
        if not _valid_layer(layer):
            reasons.append("layer 缺失或无效")
        if not source:
            reasons.append("source 来源出处缺失")
        if reasons:
            reject.append({"index": idx, "rule_id": rid, "reasons": reasons})
            meta["rejected"] += 1
            continue
        by_rule.setdefault(rid, []).append({
            "value": value,
            "unit": unit,
            "bbox": list(bbox),
            "layer": layer.strip(),
            "element": row.get("element"),
            "source": source,
            "note": str(row.get("note") or ""),
            "confidence_tier": "confirmed_evidence",
            "final_quantity": False,
            "origin": "user_measurement",
        })
        meta["accepted"] += 1
    return {"by_rule": by_rule, "reject": reject, "meta": meta}


def to_observation(entry: dict, target_unit: str) -> dict | None:
    """把已校验条目转成 judge 可接受的 observation。

    单位换算只在 rule_eval 的语义单位闸门做一次：本适配器保留原始数值与
    semantic_unit 标注，由 judge 依据 rule.threshold.unit 完成唯一换算，
    避免双重换算。target_unit 不兼容则在此拒绝（不得硬套单位）。
    """
    if not isinstance(entry, dict):
        return None
    factors = SEMANTIC_UNIT_FACTORS.get(str(target_unit or ""))
    unit = str(entry.get("unit") or "")
    if factors is None or unit not in factors:
        return None
    raw = float(entry["value"])
    if raw == 0.0 or raw != raw:
        return None
    obs = {
        "value": raw,
        "bbox": entry["bbox"],
        "layer": entry["layer"],
        "confidence_tier": "confirmed_evidence",
        "final_quantity": False,
        "origin": "user_measurement",
        "semantic_channel": "user_measurement",
        "semantic_unit": unit,
        "semantic_unit_target_unit": target_unit,
        "semantic_unit_conversion_factor": factors[unit],
        "user_source": entry.get("source"),
        "user_note": entry.get("note"),
    }
    if entry.get("element") is not None:
        obs["element"] = entry["element"]
    return obs


def prepare_observations(user_data: dict | None, rules: list[dict]) -> tuple[dict, dict]:
    """给每条规则生成用户实测观测（按 rule_id→目标单位换算）。

    返回 (manual_inject, report)。manual_inject 形状与 build 的 results['manual_inject'] 一致。
    """
    loaded = load_user_measurements(user_data)
    by_rule = loaded["by_rule"]
    unit_of: dict[str, str] = {}
    for r in rules or []:
        rid = r.get("rule_id")
        if rid in by_rule:
            unit_of[rid] = str((r.get("threshold") or {}).get("unit") or "")
    inject: dict[str, list[dict]] = {}
    converted_n = 0
    refused_unit: list[dict] = []
    for rid, entries in by_rule.items():
        target = unit_of.get(rid, "")
        for e in entries:
            obs = to_observation(e, target)
            if obs is None:
                refused_unit.append({"rule_id": rid, "reason": "单位与规则目标不兼容或缺失", "unit": e.get("unit")})
                continue
            inject.setdefault(rid, []).append(obs)
            converted_n += 1
    report = {
        "meta": loaded["meta"],
        "converted": converted_n,
        "unit_refused": refused_unit,
        "reject": loaded["reject"],
        "policy": "零伪造：仅用户提供且单位/坐标/图层/来源齐全的数值进入 E1 候选；是否计入 judged 由 M1+E1 引擎裁决",
    }
    return inject, report
