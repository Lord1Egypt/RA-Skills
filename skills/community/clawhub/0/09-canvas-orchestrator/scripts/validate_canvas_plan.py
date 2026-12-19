#!/usr/bin/env python3
"""Validate Infinite Canvas Execution Plan JSON against the Master XLSX (1:1 parity, zero overlap, clean zones, full edges)."""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

from openpyxl import load_workbook

BUDGET_SCRIPT = Path(__file__).resolve().parents[2] / "00-cinema-pipeline" / "scripts" / "check_prompt_budget.py"
_spec = importlib.util.spec_from_file_location("check_prompt_budget", BUDGET_SCRIPT)
budget_mod = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
_spec.loader.exec_module(budget_mod)

TAG_RE = re.compile(r"@[A-Z][A-Z0-9_]*")
SEG_RANGE_RE = re.compile(r"S(\d{2,3})([a-z]?)\s*[-~to]+\s*S(\d{2,3})([a-z]?)", re.I)
SEG_SINGLE_RE = re.compile(r"\bS(\d{2,3}[a-z]?)\b", re.I)
IDEMPOTENCY_RE = re.compile(r"^[A-Za-z0-9._:-]{8,255}$")
LEGACY_3VIEW_RE = re.compile(
    r"(三视图|三张并排|三联照|3-view\s*turnaround|three[- ]view|three\s+side[- ]by[- ]side)",
    re.I,
)
MIN_DX = 460
MIN_DY = 380
MIN_SUPERZONE_GAP_X = 600

ATOMIC_PANEL_SUFFIXES = {
    "6grid_16_9": ["P01_HEAD_FRONT", "P02_HEAD_LEFT", "P03_HEAD_BACK", "P04_BODY_FRONT", "P05_BODY_LEFT", "P06_BODY_BACK"],
    "4grid_9_16": ["P01_HEAD_FRONT", "P02_HEAD_LEFT", "P03_BODY_FRONT", "P04_BODY_BACK"],
}


def _detect_card_layout(layout_raw: str, prompt_text: str) -> str:
    combined = f"{layout_raw} {prompt_text}".lower()
    if any(k in combined for k in ("4grid", "9:16", "9/16", "四宫格", "4-grid", "4 grid")):
        return "4grid_9_16"
    return "6grid_16_9"


def _clean(val: object) -> str:
    return "" if val is None else str(val).strip()


def _is_empty_marker(val: str) -> bool:
    return val.strip().lower() in {"", "[none]", "none", "[tbd]", "-"}


def _parse_segment_targets(section_str: str, all_seg_ids: list[str]) -> list[str]:
    if not section_str or _is_empty_marker(section_str):
        return []
    if re.search(r"(\ball\b|\bfull\s*film\b|\bentire\s*film\b)", section_str, re.I):
        return list(all_seg_ids)
    matched: list[str] = []
    seen: set[str] = set()
    for m in SEG_RANGE_RE.finditer(section_str):
        lo, hi = sorted((int(m.group(1)), int(m.group(3))))
        for sid in all_seg_ids:
            sm = re.match(r"^S(\d{2,3})", sid, re.I)
            if sm and lo <= int(sm.group(1)) <= hi and sid not in seen:
                matched.append(sid)
                seen.add(sid)
    for m in SEG_SINGLE_RE.finditer(section_str):
        tok = f"S{m.group(1).upper()}"
        for sid in all_seg_ids:
            if sid.upper() == tok and sid not in seen:
                matched.append(sid)
                seen.add(sid)
    return matched


def _expected_from_xlsx(
    xlsx_path: Path, character_mode: str = "card"
) -> tuple[set[str], set[str], set[str], list[tuple[str, str]], list[tuple[str, list[str]]]]:
    wb = load_workbook(xlsx_path, data_only=True)
    if len(wb.sheetnames) != 8:
        raise ValueError(f"Expected 8 standard sheets, found {len(wb.sheetnames)}.")

    asset_tags: set[str] = set()
    parent_edges: list[tuple[str, str]] = []
    parent_map: dict[str, list[str]] = {}
    map_tags: set[str] = set()
    loc_rows: list[tuple[str, str]] = []

    # Sheet 2 Characters (col 11 = parent, col 12 = card_layout)
    for row in list(wb.worksheets[1].iter_rows(values_only=True))[1:]:
        if not row or not row[0]:
            continue
        tag = _clean(row[0])
        if _is_empty_marker(tag):
            continue
        asset_tags.add(tag)
        t2i = _clean(row[7]) if len(row) > 7 else ""
        p_raw = _clean(row[11]) if len(row) > 11 else ""
        layout_raw = _clean(row[12]) if len(row) > 12 else ""
        parents = [p for p in TAG_RE.findall(p_raw) if p != tag] if not _is_empty_marker(p_raw) else []
        parent_map[tag] = parents
        for p in parents:
            parent_edges.append((p, tag))
        if character_mode == "atomic":
            lkey = _detect_card_layout(layout_raw, t2i)
            for sfx in ATOMIC_PANEL_SUFFIXES[lkey]:
                pkey = f"{tag}__{sfx}"
                asset_tags.add(pkey)
                parent_edges.append((pkey, tag))
                for p in parents:
                    parent_edges.append((p, pkey))

    # Sheet 3 Floorplans, Route Maps & Locations (col 8 = parent)
    route_rows: list[tuple[str, str, str]] = []
    for row in list(wb.worksheets[2].iter_rows(values_only=True))[1:]:
        if not row or not row[0]:
            continue
        tag = _clean(row[0])
        if _is_empty_marker(tag):
            continue
        asset_tags.add(tag)
        t2i = _clean(row[5]) if len(row) > 5 else ""
        segs_raw = _clean(row[6]) if len(row) > 6 else ""
        p_raw = _clean(row[8]) if len(row) > 8 else ""
        parents = [p for p in TAG_RE.findall(p_raw) if p != tag] if not _is_empty_marker(p_raw) else []
        parent_map[tag] = parents
        for p in parents:
            parent_edges.append((p, tag))
        if tag.startswith("@MAP_"):
            map_tags.add(tag)
        elif tag.startswith("@ROUTE_"):
            route_rows.append((tag, t2i, segs_raw))
        else:
            loc_rows.append((tag, t2i))

    # Sheet 4 Props (col 7 = parent)
    for row in list(wb.worksheets[3].iter_rows(values_only=True))[1:]:
        if not row or not row[0]:
            continue
        tag = _clean(row[0])
        if _is_empty_marker(tag):
            continue
        asset_tags.add(tag)
        p_raw = _clean(row[7]) if len(row) > 7 else ""
        parents = [p for p in TAG_RE.findall(p_raw) if p != tag] if not _is_empty_marker(p_raw) else []
        parent_map[tag] = parents
        for p in parents:
            parent_edges.append((p, tag))

    # Sheet 5 Brand/Visuals
    for row in list(wb.worksheets[4].iter_rows(values_only=True))[1:]:
        if not row or not row[0]:
            continue
        tag = _clean(row[0])
        if not _is_empty_marker(tag):
            asset_tags.add(tag)

    loc_to_maps: dict[str, list[str]] = {}
    for ltag, lt2i in loc_rows:
        found: list[str] = []
        seen: set[str] = set()
        q = list(parent_map.get(ltag, []))
        while q:
            cur = q.pop(0)
            if cur in seen:
                continue
            seen.add(cur)
            if cur in map_tags and cur not in found:
                found.append(cur)
            for up in parent_map.get(cur, []):
                q.append(up)
        for m in TAG_RE.findall(lt2i):
            if m in map_tags and m not in found:
                found.append(m)
                if (m, ltag) not in parent_edges:
                    parent_edges.append((m, ltag))
        loc_to_maps[ltag] = found

    for rtag, rt2i, _ in route_rows:
        for m in TAG_RE.findall(rt2i):
            if m in map_tags and (m, rtag) not in parent_edges:
                parent_edges.append((m, rtag))

    # Sheet 7 Audio
    audio_keys: set[str] = set()
    aud_idx = 0
    for row in list(wb.worksheets[6].iter_rows(values_only=True))[1:]:
        if not row or not any(row):
            continue
        mp = _clean(row[6]) if len(row) > 6 else ""
        if not _is_empty_marker(mp):
            aud_idx += 1
            audio_keys.add(f"AUD_{aud_idx:02d}")

    # Sheet 1 Video shots & required ref tags
    video_keys: set[str] = set()
    video_reqs: list[tuple[str, list[str]]] = []
    valid_s1_rows: list[tuple[str, tuple]] = []
    all_seg_ids: list[str] = []
    for row in list(wb.worksheets[0].iter_rows(values_only=True))[1:]:
        if not row or not row[0]:
            continue
        sid = _clean(row[0])
        if _is_empty_marker(sid):
            continue
        video_keys.add(sid)
        all_seg_ids.append(sid)
        valid_s1_rows.append((sid, row))

    route_seg_links: dict[str, list[str]] = {}
    for rtag, _, segs_raw in route_rows:
        for sid in _parse_segment_targets(segs_raw, all_seg_ids):
            route_seg_links.setdefault(sid, []).append(rtag)

    for sid, row in valid_s1_rows:
        sc = _clean(row[5])
        el = _clean(row[6])
        vp = _clean(row[33]) if len(row) > 33 else ""
        req_tags: list[str] = []
        seen_t: set[str] = set()
        for t in TAG_RE.findall(sc) + TAG_RE.findall(el) + TAG_RE.findall(vp):
            if t.startswith("@PREVIS_"):
                continue
            if t in asset_tags and t not in seen_t:
                req_tags.append(t)
                seen_t.add(t)
                for mt in loc_to_maps.get(t, []):
                    if mt in asset_tags and mt not in seen_t:
                        req_tags.append(mt)
                        seen_t.add(mt)
        for rt in sorted(route_seg_links.get(sid, [])):
            if rt in asset_tags and rt not in seen_t:
                req_tags.append(rt)
                seen_t.add(rt)
        video_reqs.append((sid, req_tags))

    return asset_tags, audio_keys, video_keys, parent_edges, video_reqs


def validate_canvas_plan(plan: dict, xlsx_path: Path | None = None) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    nodes = plan.get("nodes", [])
    edges = plan.get("edges", [])
    creation_order = plan.get("creation_order", [])
    character_mode = plan.get("character_mode", "card")

    if not nodes:
        errors.append("Canvas plan node list is empty.")
        return {"passed": False, "errors": errors, "warnings": warnings}

    node_map: dict[str, dict] = {}
    for nd in nodes:
        k = nd.get("node_key")
        if not k:
            errors.append("Node entry missing node_key.")
            continue
        if k in node_map:
            errors.append(f"Duplicate node_key detected: {k}")
        node_map[k] = nd

        if nd.get("node_type") not in {"image", "audio", "video"}:
            errors.append(f"[{k}] Invalid node_type: {nd.get('node_type')}")
        if not IDEMPOTENCY_RE.match(str(nd.get("idempotency_key", ""))):
            errors.append(f"[{k}] idempotency_key does not match provider regex: {nd.get('idempotency_key')}")
        prompt = str(nd.get("prompt", "")).strip()
        if not prompt or _is_empty_marker(prompt):
            errors.append(f"[{k}] Node prompt is empty!")
        leaks = budget_mod.find_higgsfield_leaks(prompt)
        if leaks:
            errors.append(f"[{k}] Node prompt leaked banned identifier(s) {leaks}!")
        if nd.get("zone") == "zone_c_characters":
            if LEGACY_3VIEW_RE.search(prompt):
                errors.append(
                    f"[{k}] Character node uses abolished legacy 3-view turnaround phrasing; use 16:9 6-Grid or 9:16 4-Grid Character Asset Card!"
                )
            clayout = nd.get("character_card_layout")
            ar = nd.get("aspect_ratio")
            if clayout == "6grid_16_9" and not nd.get("panel_view") and ar != "16:9":
                errors.append(f"[{k}] 6grid_16_9 Character Asset Card node aspect_ratio must be '16:9', got {ar}!")
            if clayout == "4grid_9_16" and not nd.get("panel_view") and ar != "9:16":
                errors.append(f"[{k}] 4grid_9_16 Character Asset Card node aspect_ratio must be '9:16', got {ar}!")

    # 1. Zero-Overlap AABB audit
    for i in range(len(nodes)):
        ni = nodes[i]
        for j in range(i + 1, len(nodes)):
            nj = nodes[j]
            dx = abs(float(ni.get("x", 0)) - float(nj.get("x", 0)))
            dy = abs(float(ni.get("y", 0)) - float(nj.get("y", 0)))
            if dx < MIN_DX and dy < MIN_DY:
                errors.append(
                    f"Node overlap risk: {ni['node_key']}({ni['x']},{ni['y']}) vs "
                    f"{nj['node_key']}({nj['x']},{nj['y']}) clearance is only (dx={dx}, dy={dy})!"
                )

    # 2. Clear Region Separation (Image/Audio Left vs Video Right, and Zone A..E vertical bands)
    left_nodes = [n for n in nodes if n.get("node_type") != "video"]
    video_nodes = [n for n in nodes if n.get("node_type") == "video"]
    if left_nodes and video_nodes:
        max_left_x = max(float(n["x"]) for n in left_nodes)
        min_vid_x = min(float(n["x"]) for n in video_nodes)
        if min_vid_x < max_left_x + MIN_SUPERZONE_GAP_X:
            errors.append(
                f"Image/Audio region overlaps Video region: max left x={max_left_x}, min video x={min_vid_x} "
                f"(requires >= {MIN_SUPERZONE_GAP_X} clearance)."
            )

    left_zone_order = ["zone_a_floorplans", "zone_b_locations", "zone_c_characters", "zone_d_props_visuals", "zone_e_audio"]
    prev_max_y = None
    prev_zone = None
    for zk in left_zone_order:
        zn = [n for n in nodes if n.get("zone") == zk]
        if not zn:
            continue
        cur_min_y = min(float(n["y"]) for n in zn)
        cur_max_y = max(float(n["y"]) for n in zn)
        if prev_max_y is not None and cur_min_y < prev_max_y + MIN_DY:
            errors.append(
                f"Vertical zone collision: {prev_zone} max y={prev_max_y} vs {zk} min y={cur_min_y} (< {MIN_DY})."
            )
        prev_max_y = cur_max_y
        prev_zone = zk

    # 3. DAG & topological order check
    order_pos = {k: idx for idx, k in enumerate(creation_order)}
    if set(creation_order) != set(node_map.keys()) or len(creation_order) != len(node_map):
        errors.append("creation_order does not match node_key set 1:1.")
    edge_pairs: set[tuple[str, str]] = set()
    for e in edges:
        src, dst = e.get("source"), e.get("target")
        if src not in node_map or dst not in node_map:
            errors.append(f"Edge references missing node(s): {src} -> {dst}")
            continue
        edge_pairs.add((src, dst))
        if order_pos.get(src, -1) >= order_pos.get(dst, -1):
            errors.append(f"Topological order error on edge {src} -> {dst}: downstream node precedes upstream!")

    # 4. Strict 1:1 Parity & Edge Completeness against Master XLSX
    if xlsx_path is not None:
        exp_assets, exp_audio, exp_videos, exp_parent_edges, video_reqs = _expected_from_xlsx(
            xlsx_path, character_mode=character_mode
        )
        expected_all = exp_assets | exp_audio | exp_videos
        actual_all = set(node_map.keys())
        missing = expected_all - actual_all
        extra = actual_all - expected_all
        if missing:
            errors.append(f"1:1 workbook parity mismatch — missing nodes {sorted(missing)}!")
        if extra:
            errors.append(f"1:1 workbook parity mismatch — unexpected extra nodes {sorted(extra)}!")

        for src, dst in exp_parent_edges:
            if (src, dst) not in edge_pairs:
                errors.append(f"Missing required I2I / floorplan parent edge: {src} -> {dst}!")

        for sid, req_tags in video_reqs:
            for t in req_tags:
                if (t, sid) not in edge_pairs:
                    errors.append(f"Video node {sid} is missing required reference edge: {t} -> {sid}!")

    return {
        "passed": len(errors) == 0,
        "character_mode": character_mode,
        "node_count": len(nodes),
        "edge_count": len(edges),
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Infinite Canvas Execution Plan JSON against Master XLSX.")
    parser.add_argument("plan", help="Path to canvas_plan.json")
    parser.add_argument("--xlsx", required=True, help="Path to Master .xlsx workbook (enforces 1:1 parity)")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    res = validate_canvas_plan(plan, Path(args.xlsx))
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(
            f"[{'PASS' if res['passed'] else 'FAIL'}] char_mode={res.get('character_mode')} | "
            f"nodes={res.get('node_count', 0)} | edges={res.get('edge_count', 0)} | errors={len(res['errors'])}"
        )
        for e in res["errors"]:
            print("  ERROR:", e)
        for w in res["warnings"]:
            print("  WARN:", w)
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
