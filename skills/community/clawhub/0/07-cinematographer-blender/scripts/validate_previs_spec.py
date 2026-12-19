#!/usr/bin/env python3
"""Validate Blender 3D Color-Coded Lit EEVEE Previs specification JSON (v3.1)."""

import argparse
import json
import math
import re
import sys
from pathlib import Path

REQUIRED_FIELDS = [
    "segment_id",
    "duration_s",
    "fps",
    "frame_start",
    "frame_end",
    "aspect_ratio",
    "lens_mm",
    "fov_deg",
    "depth_layers",
    "actors",
    "camera",
    "render_engine",
    "output_video_path",
]

RECOMMENDED_LIT_ENGINES = {"BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"}
EMPTY_PROP_MARKERS = {"none", "[none]", "empty", "n/a", "-"}


def _norm_prop(p: object) -> str:
    if isinstance(p, str):
        return p.strip()
    if isinstance(p, dict):
        return str(p.get("prop_tag") or p.get("name") or "").strip()
    return str(p).strip()


def validate_previs(spec: dict, ledger_path: Path | None = None) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    for f in REQUIRED_FIELDS:
        if f not in spec:
            errors.append(f"Missing required field: {f}")

    if errors:
        return {"passed": False, "errors": errors, "warnings": warnings}

    sid = str(spec["segment_id"]).strip()
    try:
        dur = float(spec["duration_s"])
        fps = float(spec["fps"])
        f_start = int(spec["frame_start"])
        f_end = int(spec["frame_end"])
        if dur <= 0 or fps <= 0:
            errors.append(f"[{sid}] duration_s and fps must be greater than 0.")
        else:
            actual_frames = f_end - f_start + 1
            expected_frames = round(dur * fps)
            if abs(actual_frames - expected_frames) > 1:
                errors.append(
                    f"[{sid}] Frame count mismatch: frame_end - frame_start + 1 = {actual_frames}, "
                    f"but duration_s({dur}) * fps({fps}) = {expected_frames} (tolerance +/-1 frame)."
                )
    except (TypeError, ValueError) as exc:
        errors.append(f"[{sid}] Invalid duration or frame range value: {exc}")

    try:
        lens_mm = float(spec["lens_mm"])
        fov_deg = float(spec["fov_deg"])
        if lens_mm <= 0:
            errors.append(f"[{sid}] lens_mm must be greater than 0.")
        else:
            expected_fov = 2.0 * math.atan(43.2666 / (2.0 * lens_mm)) * 180.0 / math.pi
            if abs(expected_fov - fov_deg) > 8.0:
                errors.append(
                    f"[{sid}] Focal length / FOV mismatch: {lens_mm}mm (36mm full-frame) yields "
                    f"diagonal FOV ~ {expected_fov:.1f} deg, differing from declared {fov_deg} deg by > +/-8 deg."
                )
    except (TypeError, ValueError) as exc:
        errors.append(f"[{sid}] Invalid lens_mm or fov_deg: {exc}")

    depth = spec.get("depth_layers", {})
    if not isinstance(depth, dict):
        errors.append(f"[{sid}] depth_layers must be an object containing foreground/midground/background.")
    else:
        for layer in ("foreground", "midground", "background"):
            if not depth.get(layer):
                errors.append(f"[{sid}] depth_layers is missing '{layer}' spatial blocking.")

    actors = spec.get("actors", [])
    if not isinstance(actors, list) or not actors:
        warnings.append(
            f"[{sid}] actors list is empty (ignore if pure environmental empty shot; "
            "otherwise provide actor blocking start/end coordinates)."
        )
    else:
        for idx, act in enumerate(actors):
            if not isinstance(act, dict):
                errors.append(f"[{sid}] actors[{idx}] must be an object.")
                continue
            for k in ("tag", "start_pos", "end_pos"):
                if k not in act:
                    errors.append(f"[{sid}] actors[{idx}] is missing '{k}'.")

    cam = spec.get("camera", {})
    if not isinstance(cam, dict):
        errors.append(f"[{sid}] camera must be an object.")
    else:
        for k in ("start_pos", "end_pos", "height_m", "movement_type", "interpolation"):
            if k not in cam:
                errors.append(f"[{sid}] camera is missing '{k}'.")

    engine = str(spec.get("render_engine", "")).strip().upper()
    if engine == "BLENDER_WORKBENCH":
        errors.append(
            f"[{sid}] v3.1 forbids unlit gray BLENDER_WORKBENCH (renders wash out into unreadable mush)! "
            "Switch to BLENDER_EEVEE or BLENDER_EEVEE_NEXT with high-contrast color-coded materials and directional lighting."
        )
    elif engine == "CYCLES":
        warnings.append(
            f"[{sid}] Slow render engine CYCLES detected: prone to 3-minute timeouts. "
            "Strongly recommend low-sample BLENDER_EEVEE / BLENDER_EEVEE_NEXT."
        )
    elif engine not in RECOMMENDED_LIT_ENGINES:
        errors.append(
            f"[{sid}] Unsupported render_engine '{engine}' (must use BLENDER_EEVEE or BLENDER_EEVEE_NEXT)."
        )

    if not spec.get("color_coded_materials"):
        warnings.append(
            f"[{sid}] Recommend declaring color_coded_materials (high-contrast palette map) "
            "to keep foreground subjects separated from background walls."
        )
    if not spec.get("lighting"):
        warnings.append(
            f"[{sid}] Recommend declaring lighting (key/rim coordinates and direction) "
            "to preserve clear silhouette readability."
        )

    if ledger_path is not None:
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        seg = next((s for s in ledger.get("segments", []) if s.get("segment_id") == sid), None)
        if not seg:
            errors.append(f"[{sid}] Matching segment not found in continuity ledger.")
        else:
            actor_tags = {str(a.get("tag", "")).strip() for a in actors if isinstance(a, dict)}
            for c_tag in seg.get("active_characters", []):
                if c_tag not in actor_tags:
                    errors.append(f"[{sid}] Ledger sync error: character {c_tag} is active, but missing from Blender actors.")
            actor_props: dict[str, str] = {}
            for a in actors:
                if isinstance(a, dict):
                    t = str(a.get("tag", "")).strip()
                    p_list = a.get("carried_props", [])
                    actor_props[t] = " ".join(_norm_prop(x) for x in p_list) if isinstance(p_list, list) else str(p_list)
            global_props = " ".join(_norm_prop(x) for x in spec.get("props", []))
            for c_tag, hand_info in seg.get("props_in_hands", {}).items():
                if isinstance(hand_info, dict):
                    for slot in ("left_hand", "right_hand", "both_hands"):
                        val = str(hand_info.get(slot, "")).strip()
                        if val and val.lower() not in EMPTY_PROP_MARKERS:
                            keywords = [w for w in re.split(r"[\s_@()]+", val) if len(w) >= 2]
                            haystack = (actor_props.get(c_tag, "") + " " + global_props).lower()
                            if keywords and not any(k.lower() in haystack for k in keywords):
                                errors.append(
                                    f"[{sid}] Continuity omission: {c_tag}'s {slot} holds '{val}', "
                                    "but it is missing from Blender carried_props/props!"
                                )

    return {"passed": len(errors) == 0, "segment_id": sid, "errors": errors, "warnings": warnings}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate Blender 3D color-coded lit EEVEE previs specification JSON."
    )
    parser.add_argument("spec", help="Path to previs_spec.json")
    parser.add_argument("--ledger", default=None, help="Optional continuity ledger JSON path")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    res = validate_previs(spec, Path(args.ledger) if args.ledger else None)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(
            f"[{'PASS' if res['passed'] else 'FAIL'}] {res.get('segment_id', '?')} "
            f"| errors={len(res['errors'])} | warnings={len(res['warnings'])}"
        )
        for e in res["errors"]:
            print("  ERROR:", e)
        for w in res["warnings"]:
            print("  WARN:", w)
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
