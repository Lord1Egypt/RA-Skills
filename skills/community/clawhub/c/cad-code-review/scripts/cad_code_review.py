#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_code_review.py — 施工图强条自查：编排 + 求值 + 渲染。

照 cad_digest.py 范式：STEPS 编排、run_step 超时、单域失败不中断、md/json 双产物。
本脚本自己不做几何计算，只：
  1. 闸门校验底座契约版本（不符拒跑）
  2. 依次调用 cad-file-reader 的取数命令（失败记入 errors，不中断）
  3. 读各命令产出的 JSON，交给 adapters 归一成观测候选
  4. rule_eval 逐条判定（缺前提=不可判，草卡/M3=需人工）
  5. report_render 渲染三清单 + 三数字 + 免责句

用法：
    cad_code_review.py 图纸_detail.json --out-dir out [--rules rules/rules.json]
    cad_code_review.py --self-fixture --out-dir out     # 无图纸时用内置夹具跑通全链路

注意：本报告是"图纸强条自查清单"，不是法定施工图审查意见/合格书。
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path
from typing import Any
from collections import Counter

from cr_common import (
    BASE_READER_COMPAT_RANGE, BASE_READER_VERSION, ContractMismatch,
    check_contract, resolve_reader_root_via_bus,
    load_json, load_policy, load_ruleset, sha256_file,
)
from adapters import KINDS, fetch_observations
from rule_eval import judge, classify, sample_regression, build_zones, zone_counts, KIND_TO_STEP, SEMANTIC_UNIT_CHOICES
from report_render import render
from premise_extract import (
    _map_variables, apply_confirmed_premises, extract_ocr_premise_candidates,
    extract_project_premises, extract_rule_premises, load_premise_map,
    premises_to_vars,
)
from user_measurement import prepare_observations

HERE = Path(__file__).resolve().parent
PKG = HERE.parent

# 取数步：key → (脚本, 输出文件名关键词, 说明)。顺序即执行顺序。
# 只跑底座已存在的命令；缺一步不中断整份报告。
STEPS = [
    ("measure", "cad_measure.py", "cad-measurement-candidates.json", "长度/面积测量候选"),
    ("clearance", "cad_clearance.py", None, "间距候选"),
    ("elevation", "cad_elevation.py", None, "高程/净高候选"),
    ("sheet_frame", "cad_sheet_frame.py", None, "图框签署候选"),
]


SHEET_FRAME_DEPENDENCY_HINT = (
    "sheet_frame_vendor_missing: 底座未就绪 cad_sheet_frame 依赖；"
    "图框签署候选保持未取得，主判定不受影响。"
    "可执行处理：在已安装的 cad-file-reader 0.65.x 根目录运行其 scripts/install_vendor.sh，"
    "或用 --reader-root 指向已就绪的 0.65.x 底座目录后重试。"
)


def run_step(script: str, detail: Path, out_dir: Path, prefix: str,
             reader_scripts: Path | None, timeout: int = 900) -> tuple[bool, str]:
    # 底座脚本在 cad-file-reader/scripts（由 lis-skill-bus 发现），不在候选包目录；只调用不修改。
    if reader_scripts is None:
        return False, f"{script} 未执行：lis-skill-bus 底座不可用，禁止自带/伪造底座解图"
    script_path = reader_scripts / script
    if not script_path.is_file():
        if script == "cad_sheet_frame.py":
            return False, SHEET_FRAME_DEPENDENCY_HINT
        return False, f"{script} 缺失：底座脚本目录未包含必需文件"
    if script == "cad_sheet_frame.py":
        # cad_sheet_frame 需要 DWG/DXF 源；detail JSON 只承载解析结果。
        import json as _json
        source_paths = []
        try:
            source_paths = (_json.loads(detail.read_text(encoding="utf-8")).get("source_paths") or [])
        except Exception:
            source_paths = []
        input_path = str(source_paths[0]) if source_paths else str(detail)
        cmd = [sys.executable, str(script_path), input_path,
               "--out-dir", str(out_dir), "--prefix", prefix]
    else:
        cmd = [sys.executable, str(script_path), str(detail),
               "--out-dir", str(out_dir)]
        if script == "cad_clearance.py":
            cmd += ["--prefix", prefix]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, f"{script} 超时（{timeout}s）"
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-1:]
        raw_error = f"{script} 退出码 {proc.returncode}：{tail[0] if tail else '无输出'}"
        if script == "cad_sheet_frame.py" and "缺少 ezdxf" in (proc.stderr or proc.stdout or ""):
            return False, SHEET_FRAME_DEPENDENCY_HINT
        if script == "cad_clearance.py" and "KeyError: 'median'" in raw_error:
            compat_path = HERE / "cad_clearance_compat.py"
            if compat_path.is_file():
                compat_cmd = [sys.executable, str(compat_path), str(detail),
                              "--out-dir", str(out_dir), "--prefix", prefix]
                try:
                    compat_proc = subprocess.run(compat_cmd, capture_output=True, text=True, timeout=timeout)
                except subprocess.TimeoutExpired:
                    return False, f"{compat_path.name} 超时（{timeout}s）"
                if compat_proc.returncode == 0:
                    return True, ""
                compat_tail = (compat_proc.stderr or compat_proc.stdout or "").strip().splitlines()[-1:]
                return False, f"{compat_path.name} 退出码 {compat_proc.returncode}：{compat_tail[0] if compat_tail else '无输出'}"
        return False, raw_error
    return True, ""


def find_output(out_dir: Path, keyword: str | None, prefix: str, script: str) -> Path | None:
    if keyword:
        candidate = out_dir / keyword
        return candidate if candidate.is_file() else None
    stems = {
        "cad_clearance.py": f"{prefix}.clearance.json",
        "cad_elevation.py": f"{prefix}.elevation.json",
        "cad_sheet_frame.py": f"{prefix}.sheets.json",
    }
    for name in (stems.get(script, ""),):
        if name and (out_dir / name).is_file():
            return out_dir / name
    # 兜底：最近生成的同名 json（不猜测内容，仅按脚本名前缀找）
    base = script.replace(".py", "").replace("cad_", "")
    for p in sorted(out_dir.glob(f"*{base}*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        return p
    return None


def merge_detail_objects(details: list[dict]) -> dict:
    """合并多张图纸的底座 detail，只合并观测来源，不合成数值。

    列表字段按图纸顺序拼接；字典字段递归合并；标量冲突保留首见值并记录
    source_conflicts，供人工核对。缺图纸字段仍走不可判，不造默认值。
    """
    out: dict[str, Any] = {}
    conflicts: dict[str, Any] = {}
    for index, detail in enumerate(details or []):
        if not isinstance(detail, dict):
            continue
        sheet_name = str(detail.get("sheet") or f"sheet-{index + 1}")
        for key, value in detail.items():
            if key == "sheet":
                out.setdefault("sheets", []).append(sheet_name)
                continue
            if key not in out:
                out[key] = value
            elif isinstance(out[key], list) and isinstance(value, list):
                out[key] = out[key] + value
            elif isinstance(out[key], dict) and isinstance(value, dict):
                out[key] = merge_detail_objects([out[key], value])
            elif out[key] != value:
                conflicts[key] = {"values": [out[key], value], "sheets": [sheet_name]}
    if conflicts:
        out["source_conflicts"] = conflicts
    return out


def stage_observations(rules: list[dict], detail_obj: dict,
                       step_json: dict[str, Any], semantic_json: dict | None,
                       sheet_name: str, sheet_path: str,
                       staged: dict[str, dict[str, list]],
                       evidence_map: dict | None = None) -> int:
    """把单张图纸的观测追加进批量台账；不合并图元、不抽代表值。"""
    from adapters import fetch_observations
    added = 0
    for rule in rules or []:
        obs_rows = fetch_observations(
            rule, detail=detail_obj,
            measure_json=step_json.get("measure"),
            clearance_json=step_json.get("clearance"),
            elevation_json=step_json.get("elevation"),
            semantic_json=semantic_json,
            evidence_map=evidence_map,
        ) or []
        for obs in obs_rows:
            obs.setdefault("sheet", sheet_name)
            obs.setdefault("sheet_path", sheet_path)
        if not obs_rows:
            continue
        kind = str((rule.get("measure") or {}).get("kind") or "")
        step_key = KIND_TO_STEP.get(kind)
        if step_key is None:
            step_key = "manual_lookup"
        bucket = staged.setdefault(step_key, {}).setdefault(str(rule["rule_id"]), [])
        bucket.extend(obs_rows)
        added += len(obs_rows)
    return added


def _source_catalog_summary() -> dict:
    """汇总本机已核验的官方法规来源；发布包只带目录，不带PDF本体。"""
    path = PKG / "references" / "source_catalog.json"
    if not path.is_file():
        return {"available": False, "entries": 0}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"available": False, "entries": 0}
    entries = data.get("entries") or []
    return {
        "available": True,
        "version": data.get("version"),
        "entries": len(entries),
        "download_status": sorted({str(e.get("download_status") or "") for e in entries}),
        "source": data.get("source"),
        "standards": [e.get("standard_name") for e in entries],
        "privacy": data.get("privacy"),
    }


def _review_scope(rules: list[dict]) -> dict:
    """规则库内全量处理口径；明确这不是法规全集。"""
    total = len(rules)
    return {
        "mode": "full_rule_library",
        "processed_rule_cards": total,
        "processed_ratio": 1.0 if total else 0.0,
        "maturity_counts": dict(Counter(str(r.get("maturity") or "unknown") for r in rules)),
        "rule_state_counts": dict(Counter(str(r.get("state") or "unknown") for r in rules)),
        "required_evidence_counts": dict(Counter(str(r.get("evidence_required") or "unknown") for r in rules)),
        "clause_no_present": sum(1 for r in rules if r.get("clause_no")),
        "standard_version_present": sum(1 for r in rules if r.get("version")),
        "threshold_present": sum(1 for r in rules if r.get("threshold", {}).get("expr")),
        "review_hint_present": sum(1 for r in rules if r.get("review_hint")),
        "coverage_statement": "已逐条处理规则库内规则卡；M3/草卡固定人工复核，不出机器结论。",
        "full_legal_scope": False,
        "boundary": "全量仅指本规则库；不代表设计、施工、验收或法定图审法规全集。",
    }


def _regulatory_basis(rules: list[dict]) -> list[dict]:
    """汇总规则卡引用的规范/法规要求，便于报告注明来源。"""
    groups: dict[str, list[dict]] = {}
    for rule in rules:
        version = str(rule.get("version") or "未注明")
        groups.setdefault(version, []).append(rule)
    rows = []
    for version, items in groups.items():
        rows.append({
            "version": version,
            "rule_card_count": len(items),
            "unique_clause_count": len({str(r.get("clause_no") or "") for r in items}),
            "category_counts": dict(Counter(str(r.get("category")) for r in items)),
            "state_counts": dict(Counter(str(r.get("state") or "unknown") for r in items)),
            "source_pages": sorted({int(r.get("source_page")) for r in items
                                    if isinstance(r.get("source_page"), int)}),
            "rule_ids": [r.get("rule_id") for r in items],
        })
    return sorted(rows, key=lambda x: (-x["rule_card_count"], x["version"]))


def load_ocr_jsonl(path: Path) -> list[dict]:
    """读取 image-ocr --jsonl 输出；OCR 只能生成 E3 文字候选。"""
    records: list[dict] = []
    with path.open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"OCR JSONL 第 {line_no} 行不是合法 JSON：{exc}") from exc
            text = str(row.get("text") or "").strip()
            if not text:
                continue
            conf = row.get("conf")
            try:
                conf = float(conf) if conf is not None else None
            except (TypeError, ValueError):
                conf = None
            raw_box = row.get("box") or row.get("bbox")
            if isinstance(raw_box, dict):
                box_keys = ("x0", "y0", "x1", "y1")
                bbox = [raw_box.get(k) for k in box_keys]
                if not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in bbox):
                    bbox = None
            elif isinstance(raw_box, (list, tuple)) and len(raw_box) >= 4                     and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in raw_box[:4]):
                bbox = list(raw_box[:4])
            else:
                bbox = None
            # image-ocr 的 source 是输入路径，不得当作 CAD 图层或传播到报告。
            explicit_layer = str(row.get("layer") or "").strip()
            records.append({
                "text": text,
                "layer": explicit_layer or "OCR",
                "confidence_score": conf / 100.0 if conf is not None else None,
                "confidence_tier": "review_required",
                "bbox": bbox,
                "source_page": row.get("page"),
                "source_crop": row.get("source_crop"),
                "ocr_uncertain": bool(row.get("uncertain")),
                "needs_review_reason": row.get("needs_review_reason"),
                "origin": "image_ocr:jsonl",
            })
    return records


def run_ocr_command(command: str, ocr_input: Path, output_path: Path,
                    out_dir: Path, prefix: str, timeout: int = 900) -> tuple[bool, str]:
    """执行用户提供的 OCR 命令模板；工具不自动选云服务、不自动下载模型。"""
    if "{input}" not in command or "{output}" not in command:
        return False, "OCR 命令模板必须包含 {input} 和 {output}，并输出 JSONL"
    rendered = (command.replace("{input}", str(ocr_input))
                       .replace("{output}", str(output_path))
                       .replace("{out_dir}", str(out_dir))
                       .replace("{prefix}", prefix))
    try:
        argv = shlex.split(rendered, posix=(os.name != "nt"))
    except ValueError as exc:
        return False, f"OCR 命令模板解析失败：{exc}"
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, f"OCR 命令超时（{timeout}s）"
    except OSError as exc:
        return False, f"OCR 命令执行失败：{exc}"
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-1:]
        return False, (f"OCR 命令退出码 {proc.returncode}："
                       f"{tail[0] if tail else '无输出'}")
    if not output_path.is_file():
        return False, f"OCR 命令未生成 JSONL：{output_path}"
    return True, ""


def build(detail_path: Path | None, out_dir: Path, prefix: str,
          ruleset: dict, policy: dict, artifacts: dict, errors: list[str],
          gate: dict, semantic_unit_declared: str | None = None,
          ocr_records: list[dict] | None = None,
          ocr_meta: dict | None = None,
          confirmed_premises_path: Path | None = None,
          user_measurements: dict | None = None) -> tuple[dict, str]:
    """核心组装：读底座产物 → 前提抽取 → 归一观测 → 逐条判定 → 渲染。"""
    detail = load_json(detail_path) if detail_path and detail_path.is_file() else {}
    # 前提抽取只允许读原始 detail；OCR 只在内存中进入 text_lookup。
    premise_detail = detail
    if ocr_records:
        detail = dict(detail or {})
        detail["ocr_text_records"] = ocr_records
    results = artifacts.get("results") or {}   # 夹具模式下可注入观测

    # 用户上传实测值 → 合规观测（零伪造校验 + 单位换算）。仅作候选注入，
    # 是否 counted 由 rule_eval.judge 按 M1+E1 裁决；不覆盖图面已有候选。
    user_inject, user_measure_report = prepare_observations(
        user_measurements, ruleset.get("rules") or [])

    # M2 前提抽取：只读原始 detail 中显式声明；缺前提不进环境，保持 undetermined。
    premises_map = load_premise_map(PKG / "rules" / "premise_vars.json")
    premises_report = extract_project_premises(premise_detail, premises_map)
    confirmed_meta: dict[str, Any] = {"status": "not_used"}
    if confirmed_premises_path:
        premises_report, confirmed_meta = apply_confirmed_premises(
            premises_report, confirmed_premises_path, premises_map)
        if confirmed_meta.get("status") == "invalid":
            raise ValueError("；".join(confirmed_meta.get("errors") or []))
        if confirmed_meta.get("status") == "errors":
            raise ValueError("；".join(confirmed_meta.get("errors") or []))
    ocr_premise_candidates = extract_ocr_premise_candidates(ocr_records or [], premises_map)
    premise_coverage = _map_variables(ruleset.get("rules") or [], premises_map)

    # 判定全部强条卡
    rule_results = []
    for rule in ruleset.get("rules") or []:
        kind = str((rule.get("measure") or {}).get("kind") or "")
        step_key = KIND_TO_STEP.get(kind)
        observations: list[dict] = []
        if step_key and step_key in results:
            group = results[step_key]
            value = group.get(rule["rule_id"]) if isinstance(group, dict) else None
            observations = value if isinstance(value, list) else ([value] if value else [])
        elif step_key is None:
            # text/table/crosscheck 与语义映射均按候选列表取数；批量时使用已按图纸追加的台账。
            manual_group = results.get("manual_lookup")
            observations = manual_group.get(rule["rule_id"]) \
                if isinstance(manual_group, dict) and rule["rule_id"] in manual_group else None
            if observations is None:
                observations = fetch_observations(rule, detail=detail,
                                                  semantic_json=artifacts.get("semantic"))
            observations = observations or []
        # 图面无候选时，才用注入观测（夹具 manual_inject + 用户实测 user_inject）。
        if not observations:
            injected: list[dict] = []
            fixture_inj = (results.get("manual_inject") or {}).get(rule["rule_id"])
            if fixture_inj:
                injected.extend(fixture_inj if isinstance(fixture_inj, list) else [fixture_inj])
            user_inj = user_inject.get(rule["rule_id"]) or []
            injected.extend(user_inj)
            observations = injected
        rule_premises_report = extract_rule_premises(rule, premise_detail, premises_report)
        exclude = set()
        if any(o.get("element") is not None for o in observations):
            # 图元候选已有 element 时，避免全图文字命中覆盖规则级取数语义。
            exclude.add("element")
        extra_vars = premises_to_vars(
            premises_report, rule_premises_report, exclude=exclude)
        if observations:
            for observation in observations:
                rule_results.append(judge(rule, observation, extra_vars,
                                          semantic_unit_declared=semantic_unit_declared))
        else:
            # 无候选仍输出一条规则级不可判/人工项，避免报告规则总数缺行。
            rule_results.append(judge(rule, None, extra_vars,
                                      semantic_unit_declared=semantic_unit_declared))

    # 政策项单列（category=5，与强条分区）
    policy_results = []
    for item in policy.get("items") or []:
        if item.get("maturity") == "M3":
            policy_results.append({
                "policy_id": item.get("policy_id"),
                "title": item.get("title"),
                "verdict": "manual",
                "note": "M3 需人工，不建卡",
                "source_doc": item.get("source_doc"),
            })
        else:
            policy_results.append({
                "policy_id": item.get("policy_id"),
                "title": item.get("title"),
                "verdict": "undetermined",
                "note": "政策项需人工按当地主管部门现行文件确认；本工具不判政策符合性",
                "source_doc": item.get("source_doc"),
            })

    regression = sample_regression(ruleset.get("rules") or [])
    buckets = classify(rule_results)
    semantic_unit_statuses = [
        str((r.get("semantic_unit_gate") or {}).get("status") or "")
        for r in rule_results
    ]

    all_rules = ruleset.get("rules") or []
    payload = {
        "report_type": "施工图强条自查清单（非法定审查意见）",
        "input": str(detail_path) if detail_path else "fixture://self",
        "gate": gate,
        "review_scope": _review_scope(all_rules),
        "regulatory_basis": _regulatory_basis(all_rules),
        "regulatory_sources": _source_catalog_summary(),
        "ocr": ocr_meta or {
            "enabled": False,
            "mode": "not_used",
            "policy": "未启用 OCR；如启用，OCR 仅作 E3 文字候选，不进入已判统计。"
        },
        "ruleset": ruleset.get("ruleset"),
        "ruleset_version": ruleset.get("version"),
        "counts": {
            "total_rules": len(ruleset.get("rules") or []),
            # `judged` 仅表示 M1+E1 已判，不吸收 M1+E2/M2/M3/E3。
            "judged": len(buckets["not_met"]) + len(buckets["met"]),
            "counted_m1e1": sum(1 for r in rule_results if r.get("counted") is True),
            "not_met": len(buckets["not_met"]),
            "met": len(buckets["met"]),
            "candidate_judged": len(buckets["candidate_not_met"]) + len(buckets["candidate_met"]),
            "candidate_not_met": len(buckets["candidate_not_met"]),
            "candidate_met": len(buckets["candidate_met"]),
            "pass_fail_computed": sum(1 for r in rule_results if r["verdict"] in ("pass", "fail")),
            "undetermined": len(buckets["undetermined"]),
            "manual": len(buckets["manual"]),
            "not_applicable": len(buckets["not_applicable"]),
            "status_sum": (len(buckets["not_met"]) + len(buckets["met"])
                           + len(buckets["candidate_not_met"]) + len(buckets["candidate_met"])
                           + len(buckets["undetermined"]) + len(buckets["manual"])
                           + len(buckets["not_applicable"])),
            "maturity_counts": {
                key: sum(1 for r in rule_results if r.get("maturity") == key)
                for key in ("M1", "M2", "M3")
            },
            "semantic_unit_counts": {
                key: sum(1 for status in semantic_unit_statuses if status == key)
                for key in ("missing_unit", "converted", "invalid_unit",
                            "blocked_incompatible_unit")
            },
            "semantic_entity_counts": {
                "entity_results": sum(1 for r in rule_results if r.get("entity")),
                "missing_locator": sum(
                    1 for r in rule_results
                    if r.get("semantic_unit_gate") and not r.get("entity")),
                "channels": {
                    key: sum(1 for r in rule_results
                             if (r.get("entity") or {}).get("channel") == key)
                    for key in ("wall", "opening", "dimension", "multi")
                },
            },
            "evidence_counts": {
                key: sum(1 for r in rule_results if r.get("evidence_actual") == key)
                for key in ("E1", "E2", "E3", "—")
            },
            "policy_items": len(policy_results),
        },
        "regression": {k: regression[k] for k in ("tested", "passed", "failed")},
        "premises": {
            "safety_rule": premises_report.get("safety_rule"),
            "ocr_candidates": ocr_premise_candidates,
            "confirmed_prems": confirmed_meta,
            "confirmed_variables": premises_report.get("confirmed_variables") or [],
            "mapping_coverage": premise_coverage,
            "summary": premises_report.get("summary"),
            "priority_variables": {
                name: premises_report["variables"].get(name)
                for name in (premises_map.get("priority_variables") or [])
            },
        },
        "buckets": buckets,
        "zones": build_zones(rule_results, policy_results),
        "zone_counts": {
            "mandatory": zone_counts([r for r in rule_results if r.get("category") == 1 and r["verdict"] != "manual"]),
            "structural_non_mandatory": zone_counts([r for r in rule_results if r.get("category") == 2 and r["verdict"] != "manual"]),
            "public_interest_non_mandatory": zone_counts([r for r in rule_results if r.get("category") == 3 and r["verdict"] != "manual"]),
            "energy_green_non_mandatory": zone_counts([r for r in rule_results if r.get("category") == 4 and r["verdict"] != "manual"]),
            "policy": zone_counts([r for r in rule_results if r.get("category") == 5 and r["verdict"] != "manual"]),
            "manual": zone_counts([r for r in rule_results if r["verdict"] == "manual"]),
        },
        "policy_results": policy_results,
        "user_measurements": user_measure_report,
        "errors": errors,
        "steps": {k: bool(v) for k, v in (artifacts.get("step_status") or {}).items()},
        "final_conclusion": False,
        "disclaimer": "本报告为图纸强条自查清单，依据为现成法律法规、现行强制规范与地方审查要点；"
                      "计算书/勘察报告等资料由用户上传，skill 依据条文验算、不参考已有结论。"
                      "审查对象是图纸本身，签章/合格书等图审流程事项不在本工具范围内。",
    }
    md = render(payload)
    return payload, md


def main() -> int:
    ap = argparse.ArgumentParser(description="施工图强条自查：编排 + 求值 + 渲染")
    ap.add_argument("detail_json", nargs="*", help="cad_scan detail JSON；支持多张图纸或逗号分隔")
    ap.add_argument("--out-dir", required=True, help="输出目录")
    ap.add_argument("--prefix", help="输出前缀，默认取 detail 文件名")
    ap.add_argument("--rules", default=str(PKG / "rules" / "rules.json"))
    ap.add_argument("--policy", default=str(PKG / "rules" / "local_policy.json"))
    ap.add_argument("--reader-root", help="底座 cad-file-reader 根目录（闸门用）")
    ap.add_argument("--skip-gate", action="store_true", help="仅供隔离测试，正式运行禁用")
    ap.add_argument("--self-fixture", action="store_true", help="无图纸时用内置夹具跑通全链路")
    ap.add_argument("--fixture", help="外部夹具 JSON（含 detail/observations）")
    ap.add_argument("--semantic-input", help="0.65 tch_semantic 语义包目录或打包 JSON")
    ocr_group = ap.add_mutually_exclusive_group()
    ocr_group.add_argument("--ocr-json",
                           help="已生成的 image-ocr --jsonl 文件；只作为 E3 文字候选")
    ocr_group.add_argument("--ocr-command",
                           help="OCR 命令模板，必须包含 {input} 和 {output}；推荐本地 image-ocr")
    ap.add_argument("--ocr-input", help="传给 --ocr-command 的图片或 PDF")
    ap.add_argument("--ocr-skill-name",
                    help="报告注明的 OCR 技能名；例如 image-ocr")
    ap.add_argument("--confirmed-premises-json",
                    help="人工确认前提 JSON；confirmed=true 才进入判定")
    ap.add_argument("--user-measurements-json",
                    help="用户上传实测值 JSON（user_measurements/v1）：含 rule_id/value/unit/bbox/layer/source；"
                         "经零伪造校验与单位换算后作为 E1 候选，由 M1+E1 引擎裁决是否计入")
    unit_group = ap.add_mutually_exclusive_group()
    unit_group.add_argument("--semantic-unit", dest="semantic_unit",
                            help="显式声明语义数值单位；仅支持 mm/cm/m")
    unit_group.add_argument("--drawing-unit", dest="drawing_unit",
                            help="--semantic-unit 的同义参数；仅支持 mm/cm/m")
    args = ap.parse_args()

    semantic_unit = args.semantic_unit or args.drawing_unit
    if semantic_unit and semantic_unit not in SEMANTIC_UNIT_CHOICES:
        print("[review] --semantic-unit/--drawing-unit 只支持 mm/cm/m", file=sys.stderr)
        return 2
    if semantic_unit and not args.semantic_input:
        print("[review] 显式语义单位需配合 --semantic-input 使用", file=sys.stderr)
        return 2

    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    # ---- 契约闸门 ----
    # 底座唯一合法来源：lis-skill-bus 发现并校验的 cad-file-reader。
    # 不得自带/伪造底座；bus 不可用即如实标 unavailable，正式模式拒跑。
    bus_info = resolve_reader_root_via_bus()
    reader_root_value = args.reader_root or bus_info.get("reader_root")
    if args.skip_gate:
        if os.environ.get("CAD_CODE_REVIEW_ALLOW_SKIP_GATE") != "1":
            print("[review] 契约闸门拒跑：--skip-gate 需 CAD_CODE_REVIEW_ALLOW_SKIP_GATE=1，仅限隔离测试", file=sys.stderr)
            return 3
        gate = {"skipped": True, "ok": False, "note": "闸门被显式跳过，仅限隔离测试"}
        print("[review] 警告：契约闸门已跳过，结果不可作为正式验证", file=sys.stderr)
    else:
        if not bus_info.get("ok"):
            print("[review] 底座不可用：lis-skill-bus 未能提供合规的 cad-file-reader；"
                  + "；".join(bus_info.get("reasons") or [])
                  + "。拒绝自带/伪造底座，正式模式拒跑。", file=sys.stderr)
            return 3
        explicit = bool(args.reader_root)
        if explicit and Path(args.reader_root).expanduser().resolve() != Path(reader_root_value).resolve():
            print("[review] 警告：--reader-root 覆盖了 lis-skill-bus 发现的底座；"
                  "正式链路应使用 bus 返回的底座", file=sys.stderr)
        try:
            gate = check_contract(reader_root_value)
        except ContractMismatch as exc:
            print(f"[review] 契约闸门拒跑：{exc}", file=sys.stderr)
            return 3
        gate["reader_source"] = "lis-skill-bus" if not explicit else "explicit-override"
    # 把 bus 发现结果写入 gate，供报告追溯底座来源与校验状态。
    gate["reader_bus"] = {
        "ok": bus_info.get("ok"),
        "bus_route": bus_info.get("bus_route"),
        "path": bus_info.get("path"),
        "version": bus_info.get("version"),
        "version_ok": bus_info.get("version_ok"),
        "ready": bus_info.get("ready"),
        "reasons": bus_info.get("reasons"),
    }
    gate["report_reader_version"] = f"{gate.get('reader_version') or bus_info.get('version') or BASE_READER_VERSION} (baseline {BASE_READER_COMPAT_RANGE})"

    artifacts: dict[str, Any] = {"results": {}, "step_status": {}}
    errors: list[str] = []
    detail_path = None
    if args.semantic_input:
        from adapters import SemanticEvidenceError, load_semantic_input
        try:
            artifacts["semantic"] = load_semantic_input(args.semantic_input)
            gate["semantic"] = artifacts["semantic"]["summary"]
        except (SemanticEvidenceError, OSError, ValueError) as exc:
            print(f"[review] 语义输入拒收：{exc}", file=sys.stderr)
            return 2
        gate["semantic"]["unit_declared"] = semantic_unit
        gate["semantic"]["unit_mode"] = "explicit" if semantic_unit else "backend_raw"
        gate["semantic"]["semantic_limit_conversion_enabled"] = bool(semantic_unit)

    ruleset = load_json(args.rules)
    policy = load_json(args.policy)

    # OCR 证据：可读取已生成 JSONL，或调用用户明确提供的本机 OCR 命令。
    ocr_records: list[dict] = []
    ocr_prefix = args.prefix or (
        Path(args.detail_json).stem.replace("_detail", "") if args.detail_json else "review")
    ocr_meta: dict[str, Any] = {
        "enabled": False,
        "mode": "not_used",
        "skill_name": None,
        "policy": ("未启用 OCR；如启用，OCR 仅作 E3 文字候选，"
                   "不进入已判统计，不用于前提抽取，低置信度必须人工核对。"),
        "runtime_network_policy": ("本工具不自动下载模型、不选择云服务；"
                                   "是否联网由用户命令自身决定，推荐本地 image-ocr --no-auto-download。"),
    }
    if args.ocr_json or args.ocr_command:
        ocr_meta["enabled"] = True
        ocr_meta["skill_name"] = args.ocr_skill_name or (
            "image-ocr" if args.ocr_command and ("ocr_image" in args.ocr_command
                                                 or "image-ocr" in args.ocr_command)
            else "user_local_ocr")
    if args.ocr_json:
        try:
            ocr_json_path = Path(args.ocr_json).expanduser().resolve()
            ocr_records = load_ocr_jsonl(ocr_json_path)
            ocr_meta.update({
                "mode": "jsonl_input",
                "input": str(ocr_json_path),
                "records": len(ocr_records),
                "low_confidence_records": sum(1 for r in ocr_records if r.get("ocr_uncertain")),
            })
        except (OSError, ValueError) as exc:
            print(f"[review] OCR JSONL 拒收：{exc}", file=sys.stderr)
            return 2
    elif args.ocr_command:
        if not args.ocr_input:
            print("[review] --ocr-command 需同时提供 --ocr-input", file=sys.stderr)
            return 2
        ocr_input_path = Path(args.ocr_input).expanduser().resolve()
        if not ocr_input_path.is_file():
            print(f"[review] 找不到 OCR 输入：{ocr_input_path}", file=sys.stderr)
            return 2
        ocr_output_path = out_dir / f"{ocr_prefix}.ocr.jsonl"
        ok, err = run_ocr_command(args.ocr_command, ocr_input_path,
                                  ocr_output_path, out_dir, ocr_prefix)
        if not ok:
            print(f"[review] {err}", file=sys.stderr)
            return 2
        try:
            ocr_records = load_ocr_jsonl(ocr_output_path)
        except (OSError, ValueError) as exc:
            print(f"[review] OCR JSONL 拒收：{exc}", file=sys.stderr)
            return 2
        ocr_meta.update({
            "mode": "command",
            "input": str(ocr_input_path),
            "output": str(ocr_output_path),
            "records": len(ocr_records),
            "low_confidence_records": sum(1 for r in ocr_records if r.get("ocr_uncertain")),
        })

    # 底座脚本目录：来自 lis-skill-bus 发现并经闸门校验的 cad-file-reader；
    # 不再指向自带存根。隔离测试(--skip-gate)无 bus 时保持空路径，夹具模式不调用底座脚本。
    reader_root = Path(reader_root_value).expanduser().resolve() if reader_root_value else None
    reader_scripts = reader_root / "scripts" if reader_root else None

    if args.self_fixture or args.fixture:
        fixture_path = Path(args.fixture) if args.fixture else PKG / "fixtures" / "self_fixture.json"
        fixture = load_json(fixture_path)
        detail = fixture.get("detail") or {}
        detail_path = out_dir / f"{args.prefix or 'self'}.detail.json"
        detail_path.write_text(json.dumps(detail, ensure_ascii=False, indent=2), encoding="utf-8")
        artifacts["results"] = fixture.get("observations") or {}
        artifacts["step_status"] = {k: True for k in ("measure", "clearance", "elevation")}
        for key in KINDS:
            errors.append(f"夹具模式：{key} 使用内置观测，非真实图纸取数")
        # 夹具模式也允许 0.65 语义候选作为缺测兜底；已有观测优先，不覆盖。
        if artifacts.get("semantic"):
            from adapters import fetch
            for rule in ruleset.get("rules") or []:
                step_key = KIND_TO_STEP.get(str((rule.get("measure") or {}).get("kind") or ""))
                if not step_key:
                    continue
                group = artifacts["results"].get(step_key)
                if isinstance(group, dict) and rule["rule_id"] in group:
                    continue
                obs_rows = fetch_observations(rule, detail=detail,
                                              semantic_json=artifacts["semantic"])
                if obs_rows:
                    artifacts["results"].setdefault(step_key, {})[rule["rule_id"]] = obs_rows
    else:
        if not args.detail_json:
            print("需要 detail_json（或用 --self-fixture）", file=sys.stderr)
            return 2
        detail_paths = []
        for raw in args.detail_json:
            for item in str(raw).split(","):
                item = item.strip()
                if item:
                    detail_paths.append(Path(item).expanduser().resolve())
        detail_paths = list(dict.fromkeys(detail_paths))
        for detail_path in detail_paths:
            if not detail_path.is_file():
                print(f"找不到 {detail_path}", file=sys.stderr)
                return 2
        if not detail_paths:
            print("需要 detail_json（或用 --self-fixture）", file=sys.stderr)
            return 2
        sheet_names = []
        detail_objects: list[dict] = []
        staged: dict[str, dict[str, list]] = {}
        print("[review] 面积类规则需 detail 含 closed_areas（cad_scan --with-area）；"
              "缺失时相关规则判不可判", file=sys.stderr)
        for sheet_index, detail_path in enumerate(detail_paths, 1):
            sheet_name = detail_path.stem.replace("_detail", "") or f"sheet-{sheet_index}"
            sheet_names.append(sheet_name)
            print(f"[review] 图纸 {sheet_index}/{len(detail_paths)}：{sheet_name}", file=sys.stderr)
            step_json: dict[str, Any] = {}
            for key, script, keyword, desc in STEPS:
                print(f"[review]   {desc} …", file=sys.stderr)
                t0 = time.time()
                sheet_prefix = f"{sheet_name}-s{sheet_index:02d}"
                ok, err = run_step(script, detail_path, out_dir, sheet_prefix, reader_scripts)
                artifacts["step_status"][key] = bool(artifacts["step_status"].get(key, True)) and ok
                if not ok:
                    errors.append(f"[{sheet_name}] {err}")
                    print(f"[review]   失败：{err}", file=sys.stderr)
                    continue
                print(f"[review]   ok {time.time() - t0:.1f}s", file=sys.stderr)
                out = find_output(out_dir, keyword, sheet_prefix, script)
                if out:
                    step_json[key] = load_json(out)
            detail_obj = load_json(detail_path)
            detail_obj["sheet"] = sheet_name
            detail_objects.append(detail_obj)
            added = stage_observations(
                ruleset.get("rules") or [], detail_obj, step_json,
                artifacts.get("semantic"), sheet_name, str(detail_path), staged)
            print(f"[review]   观测候选 {added}", file=sys.stderr)
        artifacts["results"] = staged
        merged_detail = merge_detail_objects(detail_objects)
        merged_detail_path = out_dir / f"{args.prefix or 'batch'}.merged-detail.json"
        merged_detail_path.write_text(
            json.dumps(merged_detail, ensure_ascii=False, indent=2), encoding="utf-8")
        detail_path = merged_detail_path

    prefix = args.prefix or (
        detail_paths[0].stem.replace("_detail", "") if len(detail_paths) == 1 else "batch")
    user_measurements = None
    if args.user_measurements_json:
        user_measurements = load_json(
            Path(args.user_measurements_json).expanduser().resolve())
    payload, md = build(detail_path, out_dir, prefix, ruleset, policy, artifacts,
                        errors, gate, semantic_unit_declared=semantic_unit,
                        ocr_records=ocr_records, ocr_meta=ocr_meta,
                        confirmed_premises_path=(
                            Path(args.confirmed_premises_json).expanduser().resolve()
                            if args.confirmed_premises_json else None),
                        user_measurements=user_measurements)

    premises_map = load_premise_map(PKG / "rules" / "premise_vars.json")
    premises_report = extract_project_premises(
        load_json(detail_path) if detail_path and detail_path.is_file() else {}, premises_map)
    final_confirmed_meta: dict[str, Any] = {"status": "not_used"}
    if args.confirmed_premises_json:
        premises_report, final_confirmed_meta = apply_confirmed_premises(
            premises_report, Path(args.confirmed_premises_json).expanduser().resolve(),
            premises_map)
    premise_coverage = _map_variables(ruleset.get("rules") or [], premises_map)
    premises_payload = dict(premises_report)
    premises_payload["mapping_coverage"] = premise_coverage
    premises_payload["ocr_candidates"] = extract_ocr_premise_candidates(
        ocr_records, premises_map)
    premises_payload["confirmed_prems"] = final_confirmed_meta
    premises_payload["input"] = payload.get("input")
    premises_path = out_dir / f"{prefix}.premises.json"
    premises_path.write_text(json.dumps(premises_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path = out_dir / f"{prefix}.review.md"
    json_path = out_dir / f"{prefix}.review.json"
    md_path.write_text(md, encoding="utf-8")
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(md)
    print(f"\n已写出 {md_path} / {json_path} / {premises_path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
