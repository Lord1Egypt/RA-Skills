#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""adapters.py — 七种取数类型的统一适配层。

底座 8 个取数命令各自输出不同结构的 JSON。本层把它们归一成"观测候选"
（observation）：{value, bbox, layer, confidence_tier, evidence, ...}，
供 rule_eval.judge 消费。代码只按 measure.kind 分发，新增规则=新增 JSON 行。

七种 kind（写死，不扩展）：
  measure_length / measure_area / measure_clearance / measure_elevation /
  text_lookup / table_lookup / crosscheck

重要：本层不重算几何，只从底座已产出的候选里按 layer_pattern / pattern 筛选。
任何拿不到取数候选的，返回 None —— judge 会判为"不可判"，绝不伪造数值。
"""
from __future__ import annotations

import fnmatch
import json
import math
import re
from pathlib import Path
from typing import Any

KINDS = (
    "measure_length", "measure_area", "measure_clearance", "measure_elevation",
    "text_lookup", "table_lookup", "crosscheck",
)

SEMANTIC_CHANNELS = ("wall", "opening", "dimension", "multi")
SEMANTIC_SCHEMAS = {
    "wall": "tch-wall-semantic-v1",
    "opening": "tch-opening-semantic-v1",
    "dimension": "tch-dimension-semantic-v1",
    "multi": "tch-multi-semantic-v1",
}
SEMANTIC_MAP_PATH = Path(__file__).resolve().parent.parent / "rules" / "semantic_maps.json"


class SemanticEvidenceError(ValueError):
    """0.65 tch_semantic 证据包缺失、schema 不符或质量字段不完整。"""


def _patterns(raw: Any) -> list[str]:
    """把 layer_pattern 拆成可匹配词列表：支持 | 分隔、中英文、点号通配。"""
    if not raw:
        return []
    if isinstance(raw, list):
        parts = raw
    else:
        # 只按竖线拆分；DnT,w 这类专业符号中的逗号不能被误拆。
        parts = str(raw).split("|")
    return [p.strip() for p in parts if p and p.strip()]


def _match(text: str, patterns: list[str]) -> bool:
    """大小写不敏感的子串/通配匹配；空 pattern 列表视为不匹配（防止误取数）。"""
    if not text or not patterns:
        return False
    low = str(text).lower()
    for pat in patterns:
        p = pat.lower()
        if "*" in p or "?" in p:
            if fnmatch.fnmatch(low, p) or fnmatch.fnmatch(low, f"*{p}*"):
                return True
        elif p in low:
            return True
    return False


def _finite_number(v) -> bool:
    """JSON/底座候选里的 NaN/Inf 一律拒绝；NaN 与限值比较均为 false，会穿透区间闸门。"""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _norm_candidate(row: dict, value_key_priority: tuple[str, ...] = ("value",)) -> dict | None:
    """把底座候选行归一成 observation。取不到数值/几何返回 None。"""
    if not isinstance(row, dict):
        return None
    value = None
    for key in value_key_priority:
        if _finite_number(row.get(key)):
            value = float(row[key])
            break
    if value is None:
        for key in ("value", "len_mm", "length_drawing_units", "area_drawing_units2",
                    "area_drawing_units", "distance", "dist", "slope", "rise", "width"):
            if _finite_number(row.get(key)):
                value = float(row[key])
                break
    # 证据三件套：坐标 + 图层 + 置信度
    bbox = row.get("bbox")
    if bbox is None:
        evidence = row.get("evidence") or []
        if isinstance(evidence, list) and evidence and isinstance(evidence[0], dict):
            bbox = evidence[0].get("bbox") or evidence[0].get("coord")
    tier = str(row.get("confidence_tier") or "")
    if not tier:
        conf = row.get("confidence_score") or row.get("confidence") or 0
        try:
            conf = float(conf)
        except (TypeError, ValueError):
            conf = 0.0
        tier = "confirmed_evidence" if conf >= 0.90 else (
            "inferred_candidate" if conf >= 0.50 else "review_required")
    out: dict[str, Any] = {
        "value": value,
        "bbox": bbox if isinstance(bbox, (list, tuple)) else None,
        "layer": row.get("layer"),
        "confidence_tier": tier,
        "confidence": row.get("confidence_score") or row.get("confidence"),
        "evidence": row.get("evidence"),
        "text": row.get("text") or row.get("raw"),
        "source_id": row.get("id") or row.get("source_id"),
        "final_quantity": False,
    }
    # 把候选上的命名数值字段透传（供 threshold.expr 引用前提变量）
    for key, val in row.items():
        if isinstance(val, (int, float, bool, str)) and key not in out and not key.startswith("_"):
            out[key] = val
    return out if (value is not None or row.get("text")) else None


def _finite_float(v: Any) -> float | None:
    return float(v) if _finite_number(v) else None


def _semantic_bbox(coords: Any) -> list[float] | None:
    if not isinstance(coords, (list, tuple)) or len(coords) < 2:
        return None
    x, y = _finite_float(coords[0]), _finite_float(coords[1])
    if x is None or y is None:
        return None
    return [x, y, x, y]


def _semantic_channel_data(bundle: dict | None, channel: str) -> dict:
    if not isinstance(bundle, dict):
        return {}
    return bundle.get("channels", {}).get(channel, {}).get("data") or {}


def _semantic_reason_codes(data: dict) -> list[str]:
    codes = data.get("reason_codes")
    if isinstance(codes, list):
        return [str(x) for x in codes if x is not None]
    if isinstance(codes, dict):
        return [f"{k}={v}" for k, v in codes.items()]
    return []


def _semantic_item_row(data: dict, channel: str, item: dict,
                       field: str, value: float | None = None,
                       text: Any = None) -> dict:
    bbox = _semantic_bbox(item.get("position") or item.get("start"))
    label = text if text is not None else item.get("label")
    if label is None and isinstance(item.get("text_overrides"), dict):
        label = " | ".join(str(v) for v in item["text_overrides"].values() if v is not None)
    if label is None and isinstance(item.get("text"), (str, int, float)):
        label = str(item["text"])
    return {
        "value": value,
        "text": str(label) if label is not None else None,
        "bbox": bbox,
        "layer": f"TCH_{channel.upper()}",
        "confidence_tier": "review_required",
        "evidence": [{
            "source": f"tch_semantic:{channel}",
            "handle": item.get("handle"),
            "field": field,
            "bbox": bbox,
            "review_required": data.get("review_required"),
            "reason_codes": _semantic_reason_codes(data),
        }],
        "origin": f"tch_semantic:{channel}",
        "semantic_channel": channel,
        "semantic_field": field,
        "semantic_unit": "backend_raw",
        "sample_limited": True,
        "final_quantity": False,
    }


def semantic_observation_rows(bundle: dict | None) -> list[dict]:
    """把 0.65 tch_semantic 四通道样本归一为候选行。

    边界：只归一 backend 已回填字段；不乘比例、不推算缺失字段；confidence_tier
    固定 review_required，因此最多进入 E3/人工项，不会直接产生已判结论。
    """
    if not isinstance(bundle, dict):
        return []
    rows: list[dict] = []
    numeric_fields = {
        "wall": ("length", "height", "thickness"),
        "opening": ("width", "height", "thickness"),
        "dimension": ("span",),
        "multi": ("height",),
    }
    for channel in SEMANTIC_CHANNELS:
        data = _semantic_channel_data(bundle, channel)
        if channel == "multi":
            by_items = data.get("items_by_type") or {}
            for typ, items in by_items.items():
                for item in items if isinstance(items, list) else []:
                    if not isinstance(item, dict):
                        continue
                    for field in numeric_fields[channel]:
                        value = _finite_float(item.get(field))
                        if value is not None:
                            rows.append(_semantic_item_row(data, channel, item, field, value))
                    text = item.get("text1") or item.get("text2") or item.get("text") or item.get("label")
                    if text is not None:
                        row = _semantic_item_row(data, channel, item, "text", None, text)
                        row["semantic_type"] = str(typ)
                        rows.append(row)
            continue
        for item in data.get("items") or []:
            if not isinstance(item, dict):
                continue
            if channel == "dimension":
                spans = item.get("spans")
                if isinstance(spans, list):
                    for idx, span in enumerate(spans):
                        value = _finite_float(span)
                        if value is not None:
                            rows.append(_semantic_item_row(data, channel, item, "span", value, str(idx)))
                continue
            for field in numeric_fields[channel]:
                value = _finite_float(item.get(field))
                if value is not None:
                    rows.append(_semantic_item_row(data, channel, item, field, value))
            label = item.get("label")
            if label is not None:
                rows.append(_semantic_item_row(data, channel, item, "label", None, label))
    return rows


def load_semantic_input(path: str | Path) -> dict:
    """读取 tch_semantic 输出目录或打包 JSON；只校验，不补字段。

    items / items_by_type 是后端样本，不代表全量对象；调用方必须保留
    sample_limited=true，不能把样本数或 semantic_coverage 当作全量判定依据。
    """
    target = Path(path).expanduser().resolve()
    channels: dict[str, dict] = {}
    if target.is_dir():
        for channel in SEMANTIC_CHANNELS:
            p = target / f"{channel}.json"
            if not p.is_file():
                raise SemanticEvidenceError(f"语义通道缺失：{p}")
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
            except Exception as exc:
                raise SemanticEvidenceError(f"语义通道解析失败：{p}: {exc}") from exc
            channels[channel] = data
    elif target.is_file():
        try:
            raw = json.loads(target.read_text(encoding="utf-8"))
        except Exception as exc:
            raise SemanticEvidenceError(f"语义包解析失败：{target}: {exc}") from exc
        for channel in SEMANTIC_CHANNELS:
            data = raw.get(channel)
            if not isinstance(data, dict):
                raise SemanticEvidenceError(f"语义包缺少通道：{channel}")
            channels[channel] = data
    else:
        raise SemanticEvidenceError(f"语义输入不存在：{target}")

    summary_channels: dict[str, dict] = {}
    for channel, data in channels.items():
        if data.get("schema") != SEMANTIC_SCHEMAS[channel]:
            raise SemanticEvidenceError(
                f"{channel}.json schema={data.get('schema')!r} != {SEMANTIC_SCHEMAS[channel]!r}")
        coverage = _finite_float(data.get("semantic_coverage"))
        if coverage is None or not 0.0 <= coverage <= 1.0:
            raise SemanticEvidenceError(f"{channel}.json semantic_coverage 无效：{data.get('semantic_coverage')!r}")
        if not isinstance(data.get("review_required"), bool):
            raise SemanticEvidenceError(f"{channel}.json review_required 必须为布尔")
        if channel == "multi":
            items = data.get("items_by_type")
            if not isinstance(items, dict):
                raise SemanticEvidenceError(f"multi.json 缺少 items_by_type")
            item_count = sum(len(v) for v in items.values() if isinstance(v, list))
        else:
            items = data.get("items")
            if not isinstance(items, list):
                raise SemanticEvidenceError(f"{channel}.json 缺少 items")
            item_count = len(items)
        summary_channels[channel] = {
            "schema": data.get("schema"),
            "semantic_coverage": coverage,
            "review_required": data.get("review_required"),
            "reason_codes": _semantic_reason_codes(data),
            "items_sample_count": item_count,
            "failures_count": len(data.get("failures") or []),
            "sample_limited": True,
        }
    return {
        "channels": {k: {"data": v} for k, v in channels.items()},
        "summary": {
            "enabled": True,
            "channels": summary_channels,
            "sample_limited": True,
            "any_review_required": any(v["review_required"] for v in summary_channels.values()),
        },
        "_source": str(target),
    }


def load_semantic_map(path: str | Path | None = None) -> dict:
    target = Path(path) if path else SEMANTIC_MAP_PATH
    data = json.loads(target.read_text(encoding="utf-8"))
    if data.get("schema") != "cad-code-review.semantic-maps/v1":
        raise SemanticEvidenceError(f"semantic_maps schema 不支持：{data.get('schema')!r}")
    return data


def _entity_locator(channel: str, field: str, item: dict,
                    index: int, bbox: Any, extra: dict | None = None) -> dict:
    """保留后端图元定位；缺坐标时至少保留 handle/索引，不抽代表值。"""
    handle = item.get("handle")
    label = item.get("label")
    locator: dict[str, Any] = {
        "channel": channel,
        "field": field,
        "entity_id": str(handle) if handle not in (None, "") else f"{channel}:item:{index + 1}",
        "handle": handle,
        "label": str(label) if label is not None else None,
        "bbox": bbox if isinstance(bbox, (list, tuple)) else None,
    }
    if extra:
        locator.update(extra)
    return locator


def _semantic_mapping_rows(mapping: dict, bundle: dict | None) -> list[dict]:
    channel = str(mapping.get("channel") or "")
    field = str(mapping.get("field") or "")
    if channel not in SEMANTIC_CHANNELS or not field:
        return []
    data = _semantic_channel_data(bundle, channel)
    items: list[dict]
    if channel == "multi":
        items = []
        for typ, rows in (data.get("items_by_type") or {}).items():
            if isinstance(rows, list):
                for row in rows:
                    if isinstance(row, dict):
                        item = dict(row)
                        item.setdefault("semantic_type", typ)
                        items.append(item)
    else:
        items = [x for x in (data.get("items") or []) if isinstance(x, dict)]
    out: list[dict] = []
    for item_index, item in enumerate(items):
        if channel == "dimension" and field == "span":
            for span_index, span in enumerate(item.get("spans") or []):
                value = _finite_float(span)
                if value is None:
                    continue
                row = _semantic_item_row(data, channel, item, "span", value, str(span))
                bbox = row.get("bbox")
                row["entity"] = _entity_locator(
                    channel, field, item, item_index, bbox,
                    {"span_index": span_index + 1, "span_value": span})
                out.append(row)
        elif field == "label":
            text = item.get("label")
            if text is not None:
                row = _semantic_item_row(data, channel, item, "label", None, text)
                row["entity"] = _entity_locator(channel, field, item, item_index, row.get("bbox"))
                out.append(row)
        else:
            value = _finite_float(item.get(field))
            if value is not None:
                row = _semantic_item_row(data, channel, item, field, value)
                row["entity"] = _entity_locator(channel, field, item, item_index, row.get("bbox"))
                out.append(row)
    return out


def _semantic_ambiguous(mapping: dict, note: str) -> dict:
    return {
        "value": None, "bbox": None, "layer": None,
        "confidence_tier": "review_required", "evidence": [],
        "origin": f"semantic_map:{mapping.get('id')}", "ambiguous": True,
        "entity": {
            "channel": mapping.get("channel"), "field": mapping.get("field"),
            "entity_id": f"mapping:{mapping.get('id')}", "handle": None,
            "label": None, "bbox": None,
        },
        "semantic_unit": "backend_raw", "sample_limited": True,
        "evidence_note": note, "final_quantity": False,
    }


def _apply_semantic_map(rule: dict, bundle: dict | None,
                        semantic_map: dict | None = None) -> dict | None:
    """显式语义映射；只产 review_required 证据，不造字段、不默认通过。"""
    if not bundle or not semantic_map:
        return None
    rid = str(rule.get("rule_id") or "")
    kind = str((rule.get("measure") or {}).get("kind") or "")
    matched = [m for m in (semantic_map.get("mappings") or [])
               if rid in (m.get("rule_ids") or [])
               and kind in (m.get("measure_kinds") or [])]
    if not matched:
        return None
    if len(matched) > 1:
        return _semantic_ambiguous({"id": "|".join(str(m.get("id")) for m in matched)},
                                   "多条语义映射命中，强制人工复核")
    mapping = matched[0]
    rows = _semantic_mapping_rows(mapping, bundle)
    if not rows:
        return None
    if len(rows) > 1:
        return _semantic_ambiguous(mapping, "语义样本多于一行，强制人工复核")
    row = rows[0]
    if not isinstance(row.get("bbox"), (list, tuple)):
        return _semantic_ambiguous(mapping, "语义样本缺坐标，强制人工复核")
    return row


def _iter_measurements(detail: dict | None, measure_json: dict | None):
    """遍历测量候选来源，产出 (row, origin)。"""
    if measure_json:
        for row in measure_json.get("measurements") or []:
            yield row, "cad_measure"
    if detail:
        for row in detail.get("measurements") or []:
            yield row, "detail.measurements"
        for row in detail.get("closed_areas") or []:
            yield row, "detail.closed_areas"


def _iter_texts(detail: dict | None, semantic_json: dict | None = None):
    if detail:
        for row in detail.get("text_records") or []:
            yield row, "text_records"
        for row in detail.get("labels") or []:
            yield row, "labels"
        # OCR 只作为附加文字候选；本函数保持 review_required 口径。
        for row in detail.get("ocr_text_records") or []:
            yield row, "image_ocr"
    for row in semantic_observation_rows(semantic_json):
        if row.get("text") is not None:
            yield row, row.get("origin") or "tch_semantic"


def _fetch_length(args: dict, detail: dict | None, measure_json: dict | None, **_) -> dict | None:
    pats = _patterns(args.get("layer_pattern"))
    for row, origin in _iter_measurements(detail, measure_json):
        hay = " ".join(str(row.get(k) or "") for k in ("layer", "text", "raw", "method", "basis"))
        if _match(hay, pats) or not pats:
            obs = _norm_candidate(row, ("value", "len_mm", "length_drawing_units"))
            if obs and obs.get("value") is not None:
                obs["origin"] = origin
                return obs
    return None


def _fetch_area(args: dict, detail: dict | None, measure_json: dict | None, **_) -> dict | None:
    pats = _patterns(args.get("layer_pattern"))
    mode = str(args.get("area_mode") or "")
    for row, origin in _iter_measurements(detail, measure_json):
        hay = " ".join(str(row.get(k) or "") for k in ("layer", "text", "raw", "method", "basis"))
        if _match(hay, pats) or not pats:
            obs = _norm_candidate(row, ("area_drawing_units2", "area_drawing_units", "value"))
            if obs and obs.get("value") is not None:
                obs["origin"] = origin
                obs["area_mode"] = mode
                # 记录是否含圆弧（0.65.0 polyline_area 的语义）
                obs["has_arc"] = bool(row.get("has_arc") or row.get("bulge_count"))
                return obs
    return None


def _fetch_clearance(args: dict, detail: dict | None, clearance_json: dict | None, **_) -> dict | None:
    pats = _patterns(args.get("layer_pattern"))
    rows = []
    if clearance_json:
        for group in (clearance_json.get("groups") or {}).values():
            rows += (group.get("to_boundary") or [])
        rows += clearance_json.get("nearest") or []
    if detail:
        rows += detail.get("clearances") or []
    for row in rows:
        hay = " ".join(str(row.get(k) or "") for k in ("prefix", "layer", "name", "boundary", "text"))
        if _match(hay, pats) or not pats:
            obs = _norm_candidate(row, ("dist", "distance", "value"))
            if obs and obs.get("value") is not None:
                obs["origin"] = "cad_clearance"
                return obs
    return None


def _fetch_elevation(args: dict, detail: dict | None, elevation_json: dict | None, **_) -> dict | None:
    pats = _patterns(args.get("layer_pattern"))
    rows = []
    if elevation_json:
        rows += elevation_json.get("points") or []
        rows += elevation_json.get("candidates") or []
    if detail:
        rows += detail.get("stair_ramp_steps") or []
        rows += detail.get("measurements") or []
    for row in rows:
        hay = " ".join(str(row.get(k) or "") for k in ("layer", "text", "raw", "label", "method"))
        if _match(hay, pats) or not pats:
            obs = _norm_candidate(row, ("slope", "rise", "clear_height", "value", "z"))
            if obs and obs.get("value") is not None:
                obs["origin"] = "cad_elevation"
                return obs
    return None


def _fetch_text(args: dict, detail: dict | None, semantic_json: dict | None = None,
                **_) -> dict | None:
    pats = _patterns(args.get("pattern"))
    if not pats:
        return None
    hits: list[str] = []
    layers: list[str] = []
    origins: list[str] = []
    bboxes: list[Any] = []
    for row, origin in _iter_texts(detail, semantic_json):
        text = str(row.get("text") or row.get("raw") or "")
        if _match(text, pats):
            hits.append(text)
            origins.append(str(origin))
            if row.get("layer"):
                layers.append(str(row["layer"]))
            if isinstance(row.get("bbox"), (list, tuple)):
                bboxes.append(row["bbox"])
    if not hits:
        return None
    # OCR 与 tch_semantic 文字候选固定 E3/review_required；不例外。
    # 仅 0.65 底座 text_records / labels 命中且带 bbox 时，才能保守进入 E2 候选。
    ocr_used = any(o == "image_ocr" for o in origins)
    semantic_used = any(o.startswith(("tch_semantic", "semantic_map:")) for o in origins)
    base_bbox_used = (not ocr_used and not semantic_used and any(
        o in ("text_records", "labels") and isinstance(bbox, (list, tuple))
        for o, bbox in zip(origins, bboxes)
    ))
    obs: dict[str, Any] = {
        "value": None,
        "text_hits": hits[:20],
        "hit_count": len(hits),
        "bbox": bboxes[0] if bboxes else None,
        "layer": layers[0] if layers else None,
        "confidence_tier": "inferred_candidate" if base_bbox_used else "review_required",
        "evidence": [{"text": h, "origin": origins[i] if i < len(origins) else "text_lookup"}
                     for i, h in enumerate(hits[:5])],
        "origin": "tch_semantic:text_lookup" if any(o.startswith("tch_semantic") for o in origins) else "text_lookup",
        "final_quantity": False,
        "text_lookup_evidence_policy": "base_bbox_e2" if base_bbox_used else "review_required",
    }
    if ocr_used:
        obs["ocr_used"] = True
        obs["evidence_note"] = ("OCR 文字候选固定 review_required；"
                                "不进入已判统计，不用于前提抽取；低置信度必须人工核对")
    elif base_bbox_used:
        obs["evidence_note"] = ("底座 text_records/labels 文字命中带 bbox，升为 E2 候选；"
                                "仅表明显式文字前提存在，不默认合规，需人工复核")
    else:
        obs["evidence_note"] = ("文字命中缺底座 bbox，或混合 OCR/语义候选；"
                                "固定 review_required，不升 E2")
    # 从文本里抽取显式数值（如 "净宽不应小于1.0m"），仅作候选，不当法定限值
    nums = []
    for h in hits:
        for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(m|㎡|mm|L/s|h)", h):
            nums.append(float(m.group(1)))
    if nums:
        obs["text_numbers"] = nums[:20]
    return obs


def _fetch_table(args: dict, detail: dict | None, **_) -> dict | None:
    """表格对账：按 table_key 限定来源，按 value_key 唯一取值。"""
    pats = _patterns(args.get("pattern") or args.get("layer_pattern"))
    table_keys = args.get("table_key")
    if isinstance(table_keys, str):
        table_keys = [table_keys]
    if not table_keys:
        table_keys = ("room_schedules", "door_schedule", "window_schedule",
                      "schedules", "stair_ramp_steps")
    candidates = []
    for key in table_keys:
        rows = (detail.get(str(key)) or []) if detail else []
        if isinstance(rows, list):
            candidates += rows
    value_key = str(args.get("value_key") or "value")
    require_bbox = bool(args.get("require_bbox"))
    for row in candidates:
        hay = " ".join(str(v) for v in row.values() if isinstance(v, (str, int, float)))
        if _match(hay, pats) or not pats:
            obs = _norm_candidate(row, (value_key,))
            if obs:
                obs["origin"] = "table_lookup"
                bbox = obs.get("bbox")
                has_bbox = isinstance(bbox, (list, tuple)) and len(bbox) >= 4
                if require_bbox and not has_bbox:
                    obs["confidence_tier"] = "review_required"
                    obs["table_lookup_evidence_policy"] = "table_bbox_required_e3"
                    obs["evidence_note"] = "表行缺底座bbox；固定review_required，不升E2"
                elif has_bbox:
                    if obs.get("confidence_tier") == "review_required" \
                            and row.get("confidence_score") is None \
                            and row.get("confidence") is None:
                        obs["confidence_tier"] = "inferred_candidate"
                    obs["table_lookup_evidence_policy"] = "table_bbox_e2"
                else:
                    obs["table_lookup_evidence_policy"] = "review_required"
                return obs
    return None


def _fetch_crosscheck(args: dict, detail: dict | None, **_) -> dict | None:
    """跨表核对（门窗表 vs 平面、层高表 vs 标高、图号唯一）：产出计数与差值。

    不判合格，只产出"数量/是否一致"候选，由 judge 判 M1/M2。
    """
    fields = args.get("fields") or []
    measure = str(args.get("measure") or "")
    if detail is None:
        return None
    obs: dict[str, Any] = {
        "value": None, "bbox": None, "layer": None,
        "confidence_tier": "inferred_candidate",
        "evidence": [], "origin": "crosscheck", "final_quantity": False,
    }
    if measure == "signatures_present":
        texts = [str(r.get("text") or "") for r in (detail.get("text_records") or [])]
        blob = " ".join(texts)
        found = [f for f in fields if f and f in blob]
        obs["value"] = len(found)
        obs["signatures"] = found
        obs["seal_present"] = "出图章" in blob or "审图章" in blob
        obs["confidence_tier"] = "inferred_candidate"
        return obs
    if measure == "drawing_no_unique":
        texts = [str(r.get("text") or "") for r in (detail.get("text_records") or [])]
        nos = [t for t in texts if re.match(r"^[A-Z]{1,3}[-—]?\d{2,}", t.strip())]
        obs["value"] = len(set(nos))
        obs["total"] = len(nos)
        obs["unique"] = list(dict.fromkeys(nos))[:20]
        return obs
    # 通用跨表：数命中行数
    pats = _patterns(args.get("layer_pattern"))
    hit = 0
    for key in ("openings", "rooms", "floor_tables", "text_records"):
        for row in (detail.get(key) or []):
            hay = " ".join(str(v) for v in row.values() if isinstance(v, (str, int, float)))
            if _match(hay, pats) or not pats:
                hit += 1
    obs["value"] = hit
    obs["count"] = hit
    return obs



# ---- E1/E2 证据映射（s3） ----
# 配置驱动：只归一 detail 已有候选，不重算几何，不造数值。
# 模糊/冲突命中强制 review_required；缺坐标或缺图层不升档。
_EVIDENCE_MAP_PATH = Path(__file__).resolve().parent.parent / "rules" / "evidence_maps.json"
_EVIDENCE_MAP_CACHE: dict[str, Any] | None = None


def load_evidence_map(path: str | None = None) -> dict:
    """读取并缓存证据映射；测试可显式传入小映射。"""
    global _EVIDENCE_MAP_CACHE
    target = Path(path).expanduser().resolve() if path else _EVIDENCE_MAP_PATH
    cache_key = str(target)
    if _EVIDENCE_MAP_CACHE and _EVIDENCE_MAP_CACHE.get("_path") == cache_key:
        return _EVIDENCE_MAP_CACHE
    data = json.loads(target.read_text(encoding="utf-8"))
    data["_path"] = cache_key
    _EVIDENCE_MAP_CACHE = data
    return data


def _row_info(row: Any) -> dict:
    """把 dict/list/str 候选行归一为 {text, layer, block, x, y, bbox}。"""
    if not isinstance(row, (dict, list, tuple, str)):
        return {}
    if isinstance(row, dict):
        x = row.get("x", row.get("start_x", row.get("center_x")))
        y = row.get("y", row.get("start_y", row.get("center_y")))
        bbox = row.get("bbox", row.get("coord"))
        layer = row.get("layer", row.get("layer_name"))
        block = row.get("block", row.get("block_name"))
        text = row.get("text", row.get("raw", row.get("label")))
        if bbox is None and _finite_number(x) and _finite_number(y):
            x, y = float(x), float(y)
            bbox = [x, y, x, y]
        return {"text": text, "layer": layer, "block": block, "x": x, "y": y,
                "bbox": bbox, "raw": row}
    if isinstance(row, (list, tuple)):
        # geometry_entities 契约：[x, y, size, layer, segment_count, ...]
        if len(row) >= 4 and _finite_number(row[0]) and _finite_number(row[1]) \
                and isinstance(row[3], str):
            x, y = float(row[0]), float(row[1])
            return {"text": None, "layer": row[3], "block": None,
                    "x": x, "y": y, "bbox": [x, y, x, y], "raw": row}
        return {"text": None, "layer": None, "block": None, "x": None, "y": None,
                "bbox": None, "raw": row}
    return {"text": row, "layer": None, "block": None, "x": None, "y": None,
            "bbox": None, "raw": row}


def _mapping_source_rows(source: str, detail: dict | None) -> list[Any]:
    if not detail:
        return []
    if source == "block_refs":
        refs = detail.get("meta", {}).get("block_refs") or {}
        return [{"block": name, "count": count} for name, count in refs.items()]
    value = detail.get(source)
    return value if isinstance(value, list) else []


def _extract_mapping_values(text: Any, mapping: dict) -> list[float]:
    """只提取映射显式声明的 named/first capture 数值；多个不同值视为冲突。"""
    pat = str(mapping.get("value_pattern") or "").strip()
    if not pat or text is None:
        return []
    scale = {"m": 1.0, "cm": 0.01, "mm": 0.001}.get(str(mapping.get("unit") or "m"), 1.0)
    vals: list[float] = []
    for match in re.finditer(pat, str(text), re.IGNORECASE):
        raw = None
        groups = match.groupdict()
        if groups.get("value") is not None:
            raw = groups["value"]
        elif match.groups():
            raw = match.group(1)
        if raw is None:
            continue
        try:
            vals.append(float(raw) * scale)
        except (TypeError, ValueError):
            continue
    return vals


def _mapping_candidate_rows(mapping: dict, rule_id: str, detail: dict | None) -> list[dict]:
    # 规则级模式优先；映射族级模式只作兼容/测试入口。
    rule_layers = (mapping.get("rule_layer_patterns") or {}).get(rule_id)
    layer_pats = _patterns(rule_layers if rule_layers is not None else mapping.get("layer_pattern"))
    block_pats = _patterns(mapping.get("block_pattern"))
    rule_text = (mapping.get("rule_text_patterns") or {}).get(rule_id)
    rule_match = (mapping.get("rule_match_patterns") or {}).get(rule_id)
    rule_regexes = _patterns((mapping.get("rule_match_regex") or {}).get(rule_id))
    text_pats = _patterns(rule_text if rule_text is not None else
                          (rule_match if rule_match is not None else mapping.get("text_pattern")))
    rule_negative = (mapping.get("rule_negative_patterns") or {}).get(rule_id)
    negative_pats = _patterns(rule_negative if rule_negative is not None else
                              mapping.get("negative_text_pattern"))
    rows: list[dict] = []
    if not (layer_pats or block_pats or text_pats or rule_regexes):
        return rows
    for source in mapping.get("candidate_sources") or []:
        for row in _mapping_source_rows(str(source), detail):
            info = _row_info(row)
            text = info.get("text")
            layer = info.get("layer")
            block = info.get("block")
            if negative_pats and text is not None and _match(str(text), negative_pats):
                continue
            layer_hit = bool(layer_pats and (_match(str(layer or ""), layer_pats)
                                             or _match(str(block or ""), layer_pats)))
            block_hit = bool(block_pats and _match(str(block or ""), block_pats))
            regex_ok = True
            if rule_regexes:
                regex_ok = any(re.search(rx, str(text or ""), re.IGNORECASE)
                               for rx in rule_regexes)
            text_hit = bool((text_pats and _match(str(text or ""), text_pats)) or
                            (rule_regexes and regex_ok and text is not None))
            # 同一规则级映射内，层名命中或精确文字命中任一成立即可；
            # 不要求层名与文字同时命中，避免真实图把语义文字放在 layer=0。
            if not (layer_hit or block_hit or text_hit):
                continue
            out = dict(info)
            out["source"] = str(source)
            rows.append(out)
    return rows


def _document_crosscheck_observation(rule: dict, mapping: dict,
                                     detail: dict | None) -> dict | None:
    """结构化文档级 crosscheck 候选：只统计规则声明字段/关键词的显式命中。

    与图元证据不同，文档完整性检查没有单一实体 bbox；该候选固定
    inferred_candidate/E2，绝不升 E1。零命中返回 None，避免把 OCR/文字
    抽取缺口误判为不满足。
    """
    if detail is None:
        return None
    rid = str(rule.get("rule_id") or "")
    rule_args = rule.get("measure", {}).get("args") or {}
    measure = str(mapping.get("measure") or rule_args.get("measure") or "")
    if measure == "signatures_present":
        fields = (mapping.get("rule_fields") or {}).get(rid) or mapping.get("fields") or []
        fields = [str(x) for x in fields if str(x).strip()]
        if not fields:
            return None
        obs = _fetch_crosscheck({"measure": "signatures_present", "fields": fields},
                                detail=detail)
        matched_texts = [str(x) for x in fields if any(str(x) in str(r.get("text") or "")
                                                       for r in (detail.get("text_records") or []))]
    elif measure == "keyword_count":
        pattern = ((mapping.get("rule_keyword_patterns") or {}).get(rid)
                   or rule_args.get("layer_pattern"))
        pats = _patterns(pattern)
        if not pats:
            return None
        obs = _fetch_crosscheck({"measure": "keyword_count", "layer_pattern": pattern},
                                detail=detail)
        matched_texts = []
        for row in (detail.get("text_records") or []):
            info = _row_info(row)
            if _match(" ".join(filter(None, [str(info.get("text") or ""),
                                             str(info.get("layer") or "")])), pats):
                matched_texts.append(str(info.get("text") or ""))
    else:
        return None
    if not obs or (measure == "keyword_count" and not _finite_number(obs.get("value"))):
        return None
    if measure == "signatures_present" and not obs.get("signatures"):
        return None
    matched_rows = []
    for row in (detail.get("text_records") or []):
        info = _row_info(row)
        text = str(info.get("text") or "")
        if any(text and token and token in text for token in matched_texts):
            matched_rows.append(info)
    evidence = []
    for row in matched_rows[:20]:
        item = {
            "source": "text_records",
            "text": row.get("text"),
            "layer": row.get("layer"),
            "coord": [row.get("x"), row.get("y")] if row.get("x") is not None else None,
            "bbox": row.get("bbox"),
            "mapping_id": mapping.get("id"),
        }
        evidence.append({k: v for k, v in item.items() if v is not None})
    obs.update({
        "value": obs.get("value"),
        "bbox": None,
        "layer": None,
        "confidence_tier": "inferred_candidate",
        "confidence": None,
        "evidence": evidence,
        "mapping_id": mapping.get("id"),
        "evidence_scope": "document_scope",
        "origin": f"document_evidence_map:{mapping.get('id')}",
        "ambiguous": False,
        "final_quantity": False,
        "document_scope": True,
        "matched_terms": matched_texts[:20],
        "evidence_note": "文档级显式字段/关键词命中；不合成内容，零命中不建观测；M2候选需抽核",
    })
    return obs


def _ambiguous_observation(mapping_ids: list[str], note: str) -> dict:
    return {
        "value": None, "bbox": None, "layer": None,
        "confidence_tier": "review_required",
        "evidence": [], "mapping_id": "|".join(mapping_ids),
        "origin": "evidence_map_ambiguous", "ambiguous": True,
        "evidence_note": note, "final_quantity": False,
    }


def _apply_evidence_map(rule: dict, detail: dict | None,
                        evidence_map: dict | None = None) -> dict | None:
    """按映射表归一证据候选。evidence_scope=presence_only 时 value 必为 None。"""
    if not evidence_map:
        return None
    kind = str((rule.get("measure") or {}).get("kind") or "")
    rule_id = str(rule.get("rule_id") or "")
    matched = [m for m in (evidence_map.get("mappings") or [])
               if str(m.get("measure_kind")) == kind
               and rule_id in (m.get("rule_ids") or [])]
    if not matched:
        return None
    if len(matched) > 1:
        return _ambiguous_observation([m.get("id") for m in matched],
                                      "多张证据映射同时命中，强制人工复核")
    doc_mapping = matched[0]
    if doc_mapping.get("document_scope") is True:
        return _document_crosscheck_observation(rule, doc_mapping, detail)
    candidates = []
    for mapping in matched:
        rows = _mapping_candidate_rows(mapping, rule_id, detail)
        if rows:
            candidates.append((mapping, rows))
    if not candidates:
        return None
    if len(candidates) > 1:
        return _ambiguous_observation([m[0].get("id") for m in candidates],
                                      "多张证据映射同时命中，强制人工复核")
    mapping, rows = candidates[0]
    if len(rows) > 1 and mapping.get("allow_multi") is not True:
        return _ambiguous_observation([mapping.get("id")],
                                      "映射候选多于一行且未声明可多选，强制人工复核")
    values = []
    for row in rows:
        values.extend(_extract_mapping_values(row.get("text"), mapping))
    unique_values = list(dict.fromkeys(values))
    value = unique_values[0] if len(unique_values) == 1 else None
    if len(unique_values) > 1:
        return _ambiguous_observation([mapping.get("id")],
                                      "显式取数模式命中多个不同数值，强制人工复核")
    if str(mapping.get("evidence_scope")) == "explicit_text_value" and value is None:
        return None
    with_geometry = [r for r in rows if isinstance(r.get("bbox"), (list, tuple))]
    with_layer = [r for r in rows if str(r.get("layer") or "").strip()]
    if not with_geometry or not with_layer:
        return _ambiguous_observation([mapping.get("id")],
                                      "映射命中缺少坐标或图层，强制人工复核")
    first = with_geometry[0]
    evidence = []
    for row in rows[:20]:
        item = {
            "source": row.get("source"),
            "bbox": row.get("bbox"),
            "coord": [row.get("x"), row.get("y")] if row.get("x") is not None else None,
            "layer": row.get("layer"),
            "text": row.get("text"),
            "block": row.get("block"),
            "mapping_id": mapping.get("id"),
        }
        evidence.append({k: v for k, v in item.items() if v is not None})
    tier = str(mapping.get("confidence_tier") or "inferred_candidate")
    promotion = (evidence_map or {}).get("e1_promotion_policy") or {}
    promoted = (
        rule_id in (promotion.get("rule_ids") or [])
        and str(promotion.get("confidence_tier")) == "confirmed_evidence"
        and str(mapping.get("confidence_tier") or "") == "inferred_candidate"
        and bool((mapping.get("rule_layer_patterns") or {}).get(rule_id))
        and bool(first.get("bbox"))
        and bool(str(first.get("layer") or "").strip())
    )
    out = {
        "value": value,
        "bbox": first.get("bbox"),
        "layer": first.get("layer"),
        "confidence_tier": "confirmed_evidence" if promoted else tier,
        "confidence": None,
        "evidence": evidence,
        "text": first.get("text"),
        "mapping_id": mapping.get("id"),
        "evidence_scope": mapping.get("evidence_scope") or "presence_only",
        "origin": f"evidence_map:{mapping.get('id')}",
        "ambiguous": False,
        "final_quantity": False,
    }
    if promoted:
        out["confidence_basis"] = "rule_specific_layer_pattern+base_bbox+mapping_id"
        out["evidence_note"] = "显式规则图层模式+底座坐标/图层映射命中；不合成数值，不使用OCR/语义推断"
    return out


_DISPATCH = {
    "measure_length": _fetch_length,
    "measure_area": _fetch_area,
    "measure_clearance": _fetch_clearance,
    "measure_elevation": _fetch_elevation,
    "text_lookup": _fetch_text,
    "table_lookup": _fetch_table,
    "crosscheck": _fetch_crosscheck,
}


def semantic_observations(bundle: dict | None) -> list[dict]:
    """返回语义候选行列表；每行是独立图元，调用方不得抽取代表值。"""
    return semantic_observation_rows(bundle)


def fetch_observations(rule: dict, *, detail: dict | None = None,
                       measure_json: dict | None = None,
                       clearance_json: dict | None = None,
                       elevation_json: dict | None = None,
                       evidence_map: dict | None = None,
                       semantic_json: dict | None = None,
                       semantic_map: dict | None = None) -> list[dict]:
    """按图元返回语义候选；无语义映射时维持单候选口径。

    与 fetch() 不同：本函数不把多图元压成一行。若显式映射命中且存在候选，
    返回全部候选；限值判定仍由 rule_eval.judge 按候选逐项执行。
    """
    kind = str((rule.get("measure") or {}).get("kind") or "")
    if semantic_json and kind in KINDS:
        if semantic_map is None:
            semantic_map = load_semantic_map()
        rid = str(rule.get("rule_id") or "")
        matched = [m for m in (semantic_map.get("mappings") or [])
                   if rid in (m.get("rule_ids") or [])
                   and kind in (m.get("measure_kinds") or [])]
        if len(matched) == 1:
            rows = _semantic_mapping_rows(matched[0], semantic_json)
            if rows:
                return rows
    obs = fetch(rule, detail=detail, measure_json=measure_json,
                clearance_json=clearance_json, elevation_json=elevation_json,
                evidence_map=evidence_map, semantic_json=semantic_json)
    return [obs] if obs is not None else []


def fetch(rule: dict, *, detail: dict | None = None,
          measure_json: dict | None = None, clearance_json: dict | None = None,
          elevation_json: dict | None = None,
          evidence_map: dict | None = None,
          semantic_json: dict | None = None) -> dict | None:
    """按 measure.kind 分发取数；返回 observation 或 None（=不可判）。

    优先使用底座候选；仅当无候选或文字候选仅 E3 时，用证据映射补足
    坐标/图层/置信档。0.65 语义包只在无更优证据时作保守复核候选，
    显式数值仍只来自映射声明的精确模式，语义候选固定 review_required。
    """
    measure = rule.get("measure") or {}
    kind = str(measure.get("kind") or "")
    if kind not in KINDS:
        return None
    args = measure.get("args") or {}
    obs = _DISPATCH[kind](
        args, detail=detail, measure_json=measure_json,
        clearance_json=clearance_json, elevation_json=elevation_json,
        semantic_json=semantic_json,
    )
    if kind == "crosscheck":
        if evidence_map is None:
            evidence_map = load_evidence_map()
        rid = str(rule.get("rule_id") or "")
        doc_matched = [m for m in (evidence_map.get("mappings") or [])
                       if str(m.get("measure_kind")) == kind
                       and rid in (m.get("rule_ids") or [])]
        if doc_matched:
            mapped = _apply_evidence_map(rule, detail, evidence_map)
            if mapped and mapped.get("confidence_tier") in ("inferred_candidate", "review_required"):
                return mapped
            return None
    if obs is not None and obs.get("confidence_tier") != "review_required":
        return obs
    if evidence_map is None and kind in KINDS:
        evidence_map = load_evidence_map()
    mapped = _apply_evidence_map(rule, detail, evidence_map)
    if mapped and mapped.get("confidence_tier") == "inferred_candidate":
        return mapped
    if semantic_json:
        semantic_map = load_semantic_map()
        semantic_obs = _apply_semantic_map(rule, semantic_json, semantic_map)
        if semantic_obs:
            return semantic_obs
    return obs if obs is not None else mapped
