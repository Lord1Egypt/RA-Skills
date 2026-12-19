#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rule_eval.py — 规则判定核心（配置驱动，规则数与代码量解耦）。

判定两维严格分离：
  * 成熟度 M1/M2/M3 —— 规则本身能否判（来自规则卡 maturity）
  * 证据度 E1/E2/E3 —— 这一次证据是否充分（由观测候选推断）

硬约束（来自 08_Codex接包输入）：
  * 只有 M1 且 E1 且结论明确者计入"已判"统计；
  * M2 即便表达式算得出，也只作"候选判定"，不计入已判统计；
  * M3 与草卡不建判定，仅输出"需人工"；
  * applies_if / threshold.expr 缺变量 → 不可判，绝不默认通过或默认不满足。
"""
from __future__ import annotations

from typing import Any

from cr_common import UNKNOWN, UnsafeExpression, eval_expr, missing_vars

# 判定结果枚举
PASS = "pass"                 # 已判满足
FAIL = "fail"                 # 已判不满足
UNDETERMINED = "undetermined"  # 不可判：缺前提或证据不足
MANUAL = "manual"             # 需人工：M3 / 草卡 / E3 仅提示
NOT_APPLICABLE = "not_applicable"  # 不适用：适用条件为 False

# 证据度 → 是否计入已判统计
_COUNT_EVIDENCE = {"E1"}

SEMANTIC_UNIT_FACTORS = {
    "m": {"mm": 0.001, "cm": 0.01, "m": 1.0},
    "mm": {"mm": 1.0, "cm": 10.0, "m": 1000.0},
    "cm": {"mm": 0.1, "cm": 1.0, "m": 100.0},
}
SEMANTIC_UNIT_CHOICES = ("mm", "cm", "m")

# 观测里的证据类元数据，不进表达式变量环境
_ENV_META_KEYS = {
    "bbox", "layer", "confidence_tier", "confidence", "confidence_score", "evidence",
    "text", "source_id", "origin", "final_quantity", "text_hits", "hit_count",
    "text_numbers", "area_mode", "has_arc", "source_file", "ambiguous",
    "semantic_channel", "semantic_field", "semantic_unit", "semantic_type",
    "semantic_unit_target_unit", "semantic_unit_conversion_factor",
    "sample_limited", "evidence_note", "text_lookup_evidence_policy",
    "table_lookup_evidence_policy",
}

# 取数类型 → 所需底座步骤（供编排定位观测；text/table/crosscheck 不走底座步骤）
KIND_TO_STEP = {
    "measure_length": "measure",
    "measure_area": "measure",
    "measure_clearance": "clearance",
    "measure_elevation": "elevation",
    "text_lookup": None,
    "table_lookup": None,
    "crosscheck": None,
}


def _evidence_from_observation(observation: dict | None, required: str) -> tuple[str, str]:
    """由取数候选推断本次证据度，返回 (实际证据度, 说明)。

    E1：tier=confirmed_evidence 且有 bbox（坐标）与 layer（图层）
    E2：tier=inferred_candidate 或有坐标无图层
    E3：仅文字匹配，无几何证据
    """
    if not observation:
        return "E3", "无取数候选，仅按规则卡最低证据档提示"
    tier = str(observation.get("confidence_tier") or "")
    bbox = observation.get("bbox")
    layer = observation.get("layer")
    has_bbox = isinstance(bbox, (list, tuple)) and len(bbox) >= 4
    has_layer = isinstance(layer, str) and bool(layer.strip()) and not layer.startswith("#")
    if tier == "confirmed_evidence" and has_bbox and has_layer:
        return "E1", "候选为 confirmed_evidence，带坐标与图层"
    if tier == "confirmed_evidence" and has_bbox:
        return "E2", "有坐标但无有效图层名（图层名覆盖率不足）"
    if tier == "inferred_candidate":
        return "E2", "候选为推断级（图层或尺度依据不足），需抽核"
    if tier == "review_required":
        return "E3", "候选落在 review_required，证据不足"
    if has_bbox:
        return "E2", "有几何证据但置信档不明确，按 E2 处理"
    return "E3", "仅文字匹配，无几何证据"


def judge(rule: dict, observation: dict | None = None,
          extra_vars: dict | None = None,
          semantic_unit_declared: str | None = None) -> dict:
    """对单条规则判定，返回结构化结果字典。

    observation：取数适配器产出的候选（含 value / bbox / layer / confidence_tier）。
    extra_vars ：从设计说明抽取的前提变量（如 separated_part_rating / condition_limited）。
    """
    rid = rule.get("rule_id", "?")
    result: dict[str, Any] = {
        "rule_id": rid,
        "clause_no": rule.get("clause_no", ""),
        "clause_title": rule.get("clause_title", ""),
        "category": rule.get("category"),
        "maturity": rule.get("maturity"),
        "version": rule.get("version", ""),
        "measure_kind": (rule.get("measure") or {}).get("kind"),
        "verdict": None,
        "measured": None,
        "entity": None,
        "bbox": None,
        "layer": None,
        "limit_expr": (rule.get("threshold") or {}).get("expr", ""),
        "unit": (rule.get("threshold") or {}).get("unit", ""),
        "calc": "",
        "missing": [],
        "evidence_required": rule.get("evidence_required", ""),
        "evidence_actual": "",
        "evidence_note": "",
        "counted": False,
        "review_hint": rule.get("review_hint", ""),
        "source_page": rule.get("source_page"),
    }

    # 保留图元定位：语义按图元逐个评估后，人工项也必须能回到具体对象。
    for locator_key in ("entity", "bbox", "layer"):
        if observation and observation.get(locator_key) is not None:
            result[locator_key] = observation.get(locator_key)

    # ---- 0.5 实测值有效性闸门（零伪造）：几何量测类 value 必须是有限实数且非 0 ----
    # 退化 bbox（x0==x2 且 y0==y2）面积为 0；measured=0 的长度/间距/净高不具物理意义。
    # NaN 与任何限值比较均为 False（会伪装成 fail）、Inf 可伪装成 pass、bool/字符串
    # 均非真实实测值。上述任一项命中即降 MANUAL，绝不形成 counted 判定。
    # 仅对几何量测类规则生效；text/table/crosscheck 走原有前提缺失路径。
    import math as _math
    _kind = (rule.get("measure") or {}).get("kind") or ""
    if observation and str(_kind).startswith("measure_"):
        _bbox = observation.get("bbox")
        _val = observation.get("value")
        _degen = (isinstance(_bbox, (list, tuple)) and len(_bbox) == 4
                  and _bbox[0] == _bbox[2] and _bbox[1] == _bbox[3])
        _is_bool = isinstance(_val, bool)
        _is_finite_real = (isinstance(_val, (int, float)) and not _is_bool
                           and _math.isfinite(float(_val)))
        if not _is_finite_real:
            result["verdict"] = MANUAL
            result["evidence_actual"] = "E3"
            result["evidence_note"] = (
                "量测值非有限实数（bool/NaN/Inf/非数值），不构成有效实测，强制人工复核（零伪造闸门）")
            result["gate_reason"] = "non_finite_measure_value"
            result["counted"] = False
            return result
        if float(_val) == 0.0:
            result["verdict"] = MANUAL
            result["evidence_actual"] = "E3"
            result["evidence_note"] = "量测值=0，无物理意义，强制人工复核（零伪造闸门）"
            result["gate_reason"] = "zero_measure"
            result["counted"] = False
            return result
        if _degen:
            result["verdict"] = MANUAL
            result["evidence_actual"] = "E3"
            result["evidence_note"] = "退化bbox（面积=0），无有效几何，强制人工复核（零伪造闸门）"
            result["gate_reason"] = "degenerate_bbox"
            result["counted"] = False
            return result

    # ---- 0. 语义单位闸门 ----
    # backend_raw 绝不硬套毫米；只有 CLI/调用方显式声明 mm/cm/m 才做长度换算。
    # 换算后仍保留 review_required 证据档，样本也不当作全量。
    semantic_observation = bool(
        observation and (observation.get("semantic_channel")
                         or str(observation.get("origin") or "").startswith(("semantic_map:", "tch_semantic:")))
    )
    if semantic_observation:
        raw_value = observation.get("value")
        obs_unit = observation.get("semantic_unit") or "backend_raw"
        target_unit = str((rule.get("threshold") or {}).get("unit") or "")
        declared_unit = semantic_unit_declared or (
            obs_unit if obs_unit != "backend_raw" else None)
        result["semantic_unit"] = obs_unit
        result["target_unit"] = target_unit
        result["raw_measured"] = raw_value
        if obs_unit != "backend_raw" and semantic_unit_declared \
                and obs_unit != semantic_unit_declared:
            result["semantic_unit_gate"] = {
                "status": "invalid_unit", "limit_evaluated": False,
                "declared_unit": semantic_unit_declared,
                "observation_unit": obs_unit, "target_unit": target_unit,
                "message": "显式声明单位与语义观测单位冲突，已拒判限值",
            }
            result["verdict"] = MANUAL
            result["evidence_actual"] = "E3"
            result["evidence_note"] = "语义证据处于 review_required；显式声明单位冲突，强制人工复核"
            result["missing"] = ["semantic_unit"]
            return result
        if not declared_unit:
            result["semantic_unit_gate"] = {
                "status": "missing_unit", "limit_evaluated": False,
                "declared_unit": None, "observation_unit": "backend_raw",
                "target_unit": target_unit,
                "message": "语义数值单位未显式声明；保持 backend_raw，不判限值。"
                           "请用 --semantic-unit 或 --drawing-unit 显式声明 mm/cm/m。",
            }
            result["verdict"] = MANUAL
            result["evidence_actual"] = "E3"
            result["evidence_note"] = "语义证据处于 review_required；缺显式单位，保持 backend_raw，不判限值"
            result["missing"] = ["semantic_unit"]
            return result
        if declared_unit not in SEMANTIC_UNIT_CHOICES:
            result["semantic_unit_gate"] = {
                "status": "invalid_unit", "limit_evaluated": False,
                "declared_unit": declared_unit, "observation_unit": obs_unit,
                "target_unit": target_unit,
                "message": "显式声明单位只支持 mm/cm/m，已拒判限值",
            }
            result["verdict"] = MANUAL
            result["evidence_actual"] = "E3"
            result["evidence_note"] = "语义证据处于 review_required；显式单位非法，强制人工复核"
            result["missing"] = ["semantic_unit"]
            return result
        target_factors = SEMANTIC_UNIT_FACTORS.get(target_unit)
        # 有限实数校验（与 0.5 闸门一致）：NaN/Inf/bool/字符串不得换算或判限值。
        import math as _math
        _raw_finite = (isinstance(raw_value, (int, float)) and not isinstance(raw_value, bool)
                       and _math.isfinite(float(raw_value)))
        if target_factors is None or raw_value is None or not _raw_finite:
            result["semantic_unit_gate"] = {
                "status": "blocked_incompatible_unit", "limit_evaluated": False,
                "declared_unit": declared_unit, "observation_unit": obs_unit,
                "target_unit": target_unit,
                "message": "语义值与规则限值单位不兼容、缺数值或非有限实数，不判限值",
            }
            result["verdict"] = MANUAL
            result["evidence_actual"] = "E3"
            result["evidence_note"] = "语义证据处于 review_required；单位不兼容/缺数值/非有限实数，强制人工复核"
            result["missing"] = ["semantic_unit_compatible_value"]
            return result
        converted = dict(observation)
        converted["value"] = float(raw_value) * target_factors[declared_unit]
        converted["semantic_unit"] = declared_unit
        converted["semantic_unit_target_unit"] = target_unit
        converted["semantic_unit_conversion_factor"] = target_factors[declared_unit]
        result["semantic_unit"] = declared_unit
        result["semantic_unit_gate"] = {
            "status": "converted", "limit_evaluated": True,
            "declared_unit": declared_unit, "observation_unit": obs_unit,
            "target_unit": target_unit,
            "conversion_factor": target_factors[declared_unit],
            "message": f"语义值已按显式单位 {declared_unit} 换算到规则单位 {target_unit}",
        }
        observation = converted

    # ---- 1. 草卡 / M3：不建判定 ----
    if rule.get("state") == "草卡" or rule.get("maturity") == "M3":
        result["verdict"] = MANUAL
        result["evidence_actual"] = "—"
        result["evidence_note"] = "该条按设计不建卡（需拓扑或专业计算），仅在需人工清单列出"
        result["missing"] = [rule.get("clause_no", "")]
        return result

    # ---- 2. 组装变量环境 ----
    # 透传 observation 的全部业务字段：新增前提变量只需在规则卡/取数层写 JSON，
    # 不必回头改判定代码（配置驱动原则）。只排除证据类元数据。
    env: dict[str, Any] = {}
    if observation:
        for key, val in observation.items():
            if key in _ENV_META_KEYS or val is None:
                continue
            env[key] = val
    if extra_vars:
        env.update({k: v for k, v in extra_vars.items() if v is not None})

    # ---- 3. 适用条件 ----
    applies_expr = str(rule.get("applies_if") or "")
    try:
        applies, miss_applies = eval_expr(applies_expr, env)
    except UnsafeExpression as exc:
        result["verdict"] = MANUAL
        result["evidence_actual"] = "—"
        result["missing"] = [f"适用条件表达式不安全：{exc}"]
        return result
    # 全量扫描未绑定变量：短路求值可能跳过分支里的前提，必须用 AST 全量补齐。
    # 否则 M2 规则（如 W11 的 condition_single_door）会被误判为"不满足"。
    miss_applies = list(dict.fromkeys(miss_applies + missing_vars(applies_expr, env)))
    if miss_applies:
        result["missing"].extend(miss_applies)
    if applies is False:
        result["verdict"] = NOT_APPLICABLE
        result["evidence_actual"] = "—"
        result["evidence_note"] = "适用条件不成立，本图元不触发本条"
        return result
    if applies is UNKNOWN:
        result["verdict"] = UNDETERMINED
        result["evidence_actual"], result["evidence_note"] = _evidence_from_observation(
            observation, result["evidence_required"])
        result["missing"] = list(dict.fromkeys(result["missing"]))
        return result

    # ---- 4. 证据度 ----
    evidence, ev_note = _evidence_from_observation(observation, result["evidence_required"])
    result["evidence_actual"] = evidence
    result["evidence_note"] = ev_note

    # ---- 5. 限值判定 ----
    expr = str((rule.get("threshold") or {}).get("expr") or "")
    try:
        verdict_value, miss_limit = eval_expr(expr, env)
    except UnsafeExpression as exc:
        result["verdict"] = MANUAL
        result["missing"] = [f"限值表达式不安全：{exc}"]
        return result
    miss_limit = list(dict.fromkeys(miss_limit + missing_vars(expr, env)))
    if miss_limit:
        result["missing"].extend(miss_limit)
    result["missing"] = list(dict.fromkeys(result["missing"]))

    # 展示实测值与计算式
    result["measured"] = observation.get("value") if observation else None
    result["calc"] = f"{expr} ⇒ {verdict_value!r}" if verdict_value is not UNKNOWN else f"{expr} ⇒ 前提缺失"

    # 前提缺失一律不可判，不默认通过、不默认不满足。
    if verdict_value is UNKNOWN or result["missing"]:
        result["verdict"] = UNDETERMINED
        return result

    passed = bool(verdict_value)
    maturity = rule.get("maturity")

    # ---- 6. E3 只作提示，不进统计 ----
    if evidence == "E3":
        result["verdict"] = MANUAL
        result["evidence_note"] += "；E3 仅作提示，不进统计"
        return result

    # ---- 7. M2：候选判定，不计入已判 ----
    if maturity == "M2":
        result["verdict"] = PASS if passed else FAIL
        result["evidence_note"] += "；M2 依赖抽取前提，属候选判定，不计入已判统计"
        result["calc"] += "（候选判定）"
        return result

    # ---- 8. M1：正常结论，但只有 E1 计入统计 ----
    result["verdict"] = PASS if verdict_value else FAIL
    result["counted"] = evidence in _COUNT_EVIDENCE
    if evidence not in _COUNT_EVIDENCE:
        result["evidence_note"] += "；证据低于 E1，本次结论需抽核，不计入已判统计"
    return result


def sample_regression(rules: list[dict]) -> dict:
    """用规则卡内嵌 sample 做最小回归：只测 threshold.expr，不测 applies_if。

    返回 {total, tested, passed, failed, details[]}。
    """
    passed_n = 0
    tested = 0
    details = []
    for rule in rules:
        sample = rule.get("sample")
        if not isinstance(sample, dict) or "expect" not in sample:
            continue
        tested += 1
        env = {k: v for k, v in sample.items() if k != "expect"}
        expr = str((rule.get("threshold") or {}).get("expr", ""))
        expect = str(sample.get("expect"))
        try:
            value, missing = eval_expr(expr, env)
            missing = list(dict.fromkeys(missing + missing_vars(expr, env)))
        except UnsafeExpression as exc:
            details.append({"rule_id": rule.get("rule_id"), "ok": False,
                            "reason": f"表达式不安全：{exc}"})
            continue
        if value is UNKNOWN or missing:
            got = "review"
        else:
            got = "pass" if value else "fail"
        ok = got == expect
        if ok:
            passed_n += 1
        details.append({"rule_id": rule.get("rule_id"), "expect": expect,
                        "got": got, "missing": missing, "ok": ok})
    return {"total": len(rules), "tested": tested, "passed": passed_n,
            "failed": tested - passed_n, "details": details}


def classify(results: list[dict]) -> dict:
    """按统计口径分桶。

    `met` / `not_met` 只收 M1+E1 的 pass/fail；M1+E2、M2 进入候选判定桶；
    M3/草卡/E3 进入 manual；适用条件不成立单列。禁止把候选/人工混入已判。
    """
    return {
        "not_met": [r for r in results if r["verdict"] == FAIL and r.get("counted") is True],
        "met": [r for r in results if r["verdict"] == PASS and r.get("counted") is True],
        "candidate_not_met": [r for r in results if r["verdict"] == FAIL and r.get("counted") is not True],
        "candidate_met": [r for r in results if r["verdict"] == PASS and r.get("counted") is not True],
        "undetermined": [r for r in results if r["verdict"] == UNDETERMINED],
        "manual": [r for r in results if r["verdict"] == MANUAL],
        "not_applicable": [r for r in results if r["verdict"] == NOT_APPLICABLE],
    }


CATEGORY_ZONES = {
    1: ("mandatory", "强条"),
    2: ("structural_non_mandatory", "结构安全相关非强条"),
    3: ("public_interest_non_mandatory", "公共利益非强条"),
    4: ("energy_green_non_mandatory", "节能绿建非强条"),
    5: ("policy", "政策项"),
}


def zone_counts(results: list[dict]) -> dict:
    """一个分区的四态计数；judged 只含 counted=True。"""
    judged = sum(1 for r in results if r.get("counted") is True and r["verdict"] in (PASS, FAIL))
    candidate = sum(1 for r in results if r.get("counted") is not True and r["verdict"] in (PASS, FAIL))
    return {
        "total_rules": len(results),
        "judged": judged,
        "not_met": sum(1 for r in results if r["verdict"] == FAIL and r.get("counted") is True),
        "met": sum(1 for r in results if r["verdict"] == PASS and r.get("counted") is True),
        "candidate_judged": candidate,
        "candidate_not_met": sum(1 for r in results if r["verdict"] == FAIL and r.get("counted") is not True),
        "candidate_met": sum(1 for r in results if r["verdict"] == PASS and r.get("counted") is not True),
        "undetermined": sum(1 for r in results if r["verdict"] == UNDETERMINED),
        "manual": sum(1 for r in results if r["verdict"] == MANUAL),
        "not_applicable": sum(1 for r in results if r["verdict"] == NOT_APPLICABLE),
    }


def build_zones(results: list[dict], policy_results: list[dict]) -> dict:
    """报告六大分区：四类规则分区 + 政策项 + 人工项。

    MANUAL 规则单独进 manual 分区，避免在专业分区重复；政策库项只在 policy 分区。
    """
    zones: dict[str, dict] = {}
    for category, (key, title) in CATEGORY_ZONES.items():
        zone_results = [
            r for r in results
            if r.get("category") == category and r["verdict"] != MANUAL
        ]
        zones[key] = {"key": key, "title": title, "rules": zone_results,
                      "counts": zone_counts(zone_results)}
    policy_results_only = [
        r for r in results
        if r.get("category") == 5 and r["verdict"] != MANUAL
    ]
    policy_zone = {
        "key": "policy",
        "title": "政策项",
        "policy_items": policy_results,
        "rules": policy_results_only,
        "counts": zone_counts(policy_results_only),
        "policy_item_counts": {
            "total": len(policy_results),
            "manual": sum(1 for x in policy_results if x.get("verdict") == MANUAL),
            "undetermined": sum(1 for x in policy_results if x.get("verdict") == UNDETERMINED),
        },
    }
    zones["policy"] = policy_zone
    manual_results = [r for r in results if r["verdict"] == MANUAL]
    zones["manual"] = {
        "key": "manual",
        "title": "人工项",
        "rules": manual_results,
        "counts": {"total_rules": len(manual_results), "manual": len(manual_results)},
    }
    return zones
