#!/usr/bin/env python3
"""Validate cross-scene and cross-segment continuity in Master XLSX (Sheet1) or legacy JSON."""

import argparse
import importlib.util
import json
import sys
from pathlib import Path

MASTER_VAL = Path(__file__).resolve().parent / "validate_master_xlsx.py"
_mspec = importlib.util.spec_from_file_location("validate_master_xlsx", MASTER_VAL)
master_mod = importlib.util.module_from_spec(_mspec)
assert _mspec and _mspec.loader
_mspec.loader.exec_module(master_mod)

REQUIRED_SEG_FIELDS = [
    "segment_id",
    "scene_id",
    "time_delta_from_prev",
    "location_tag",
    "active_characters",
    "props_in_hands",
    "physical_state",
    "emotional_state",
]

CONTINUOUS_MARKERS = {"continuous", "0s", "immediate", "seamless"}
EMPTY_PROP_MARKERS = {"none", "[none]", "empty", "n/a", "-"}


def _norm_prop(p: object) -> str:
    if isinstance(p, str):
        return p.strip()
    if isinstance(p, dict):
        return str(p.get("prop_tag") or p.get("name") or "").strip()
    return str(p).strip()


def _extract_hand_props(props_in_hands: dict) -> dict[str, set[str]]:
    result: dict[str, set[str]] = {}
    if not isinstance(props_in_hands, dict):
        return result
    for char_tag, hand_info in props_in_hands.items():
        held: set[str] = set()
        if isinstance(hand_info, dict):
            for slot in ("left_hand", "right_hand", "both_hands", "carried"):
                val = hand_info.get(slot)
                if isinstance(val, str) and val.strip() and val.strip().lower() not in EMPTY_PROP_MARKERS:
                    held.add(_norm_prop(val))
                elif isinstance(val, list):
                    for item in val:
                        s = _norm_prop(item)
                        if s and s.lower() not in EMPTY_PROP_MARKERS:
                            held.add(s)
        elif isinstance(hand_info, list):
            for item in hand_info:
                s = _norm_prop(item)
                if s and s.lower() not in EMPTY_PROP_MARKERS:
                    held.add(s)
        result[char_tag] = held
    return result


def validate_ledger(data: dict) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    segments = data.get("segments")
    if not isinstance(segments, list) or not segments:
        return {"passed": False, "errors": ["Missing or empty 'segments' list."], "warnings": []}

    tag_registry = set(data.get("tag_registry", []))

    for idx, seg in enumerate(segments):
        sid = seg.get("segment_id", f"index_{idx}")
        for field in REQUIRED_SEG_FIELDS:
            if field not in seg:
                errors.append(f"[{sid}] Missing required field: {field}")

        if tag_registry:
            loc = seg.get("location_tag")
            if isinstance(loc, str) and loc.startswith("@") and loc not in tag_registry:
                errors.append(f"[{sid}] Orphan location tag {loc} is not registered in tag_registry.")
            for c in seg.get("active_characters", []):
                if isinstance(c, str) and c.startswith("@") and c not in tag_registry:
                    errors.append(f"[{sid}] Orphan character tag {c} is not registered in tag_registry.")

        if idx == 0:
            continue

        prev = segments[idx - 1]
        prev_sid = prev.get("segment_id", f"index_{idx - 1}")
        delta = str(seg.get("time_delta_from_prev", "")).strip().lower()
        is_continuous = delta in CONTINUOUS_MARKERS

        prev_hands = _extract_hand_props(prev.get("props_in_hands", {}))
        curr_hands = _extract_hand_props(seg.get("props_in_hands", {}))
        active_curr = set(seg.get("active_characters", []))
        active_prev = set(prev.get("active_characters", []))

        exit_events = {_norm_prop(e.get("prop", e) if isinstance(e, dict) else e) for e in seg.get("prop_exit_events", [])}
        pickup_events = {_norm_prop(e.get("prop", e) if isinstance(e, dict) else e) for e in seg.get("prop_pickup_events", [])}

        if is_continuous:
            for char_tag in active_prev & active_curr:
                prev_props = prev_hands.get(char_tag, set())
                curr_props = curr_hands.get(char_tag, set())
                dropped = prev_props - curr_props
                for p in sorted(dropped):
                    if p not in exit_events:
                        errors.append(
                            f"[{prev_sid} -> {sid}] ERROR: DROPPED_PROP — {char_tag} held '{p}' in {prev_sid}, "
                            f"but it vanished in continuous segment {sid} without a prop_exit_events entry!"
                        )

                appeared = curr_props - prev_props
                for p in sorted(appeared):
                    if p not in pickup_events:
                        warnings.append(
                            f"[{prev_sid} -> {sid}] WARNING: UNTRACKED_PROP_APPEARANCE — {char_tag} suddenly holds '{p}' "
                            f"in continuous segment {sid}; consider adding a prop_pickup_events entry."
                        )

            prev_phys = prev.get("physical_state", {})
            curr_phys = seg.get("physical_state", {})
            state_changes = {str(x) for x in seg.get("state_change_events", [])}
            if isinstance(prev_phys, dict) and isinstance(curr_phys, dict):
                for char_tag in active_prev & active_curr:
                    p_markers = set(prev_phys.get(char_tag, [])) if isinstance(prev_phys.get(char_tag), list) else set()
                    c_markers = set(curr_phys.get(char_tag, [])) if isinstance(curr_phys.get(char_tag), list) else set()
                    lost_markers = p_markers - c_markers
                    for m in sorted(lost_markers):
                        if not any(m in sc or char_tag in sc for sc in state_changes):
                            errors.append(
                                f"[{prev_sid} -> {sid}] ERROR: PHYSICAL_STATE_RESET — {char_tag}'s state marker '{m}' "
                                f"reset between continuous segments; retain the state or document it in state_change_events."
                            )

            if prev.get("location_tag") != seg.get("location_tag"):
                if not str(seg.get("transition_bridge", "")).strip():
                    warnings.append(
                        f"[{prev_sid} -> {sid}] WARNING: SPATIAL_JUMP — Continuous segment jumped from "
                        f"{prev.get('location_tag')} to {seg.get('location_tag')} without a transition_bridge."
                    )

            p_emo = prev.get("emotional_state", {})
            c_emo = seg.get("emotional_state", {})
            if isinstance(p_emo, dict) and isinstance(c_emo, dict):
                p_int = p_emo.get("intensity")
                c_int = c_emo.get("intensity")
                if isinstance(p_int, (int, float)) and isinstance(c_int, (int, float)):
                    if abs(p_int - c_int) >= 5 and not str(seg.get("emotional_shift_trigger", "")).strip():
                        warnings.append(
                            f"[{prev_sid} -> {sid}] WARNING: EMOTIONAL_RESET — Emotional intensity jumped from "
                            f"{p_int} to {c_int} without an emotional_shift_trigger bridge event."
                        )

    return {
        "passed": len(errors) == 0,
        "segment_count": len(segments),
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate cross-segment continuity in Master Production XLSX or JSON continuity ledger."
    )
    parser.add_argument("target", help="Path to Master .xlsx workbook or .json continuity ledger")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    p = Path(args.target)
    if p.suffix.lower() == ".xlsx":
        report = master_mod.validate_master_xlsx(p, stage="g2")
    else:
        data = json.loads(p.read_text(encoding="utf-8"))
        report = validate_ledger(data)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        status = "PASS" if report["passed"] else "FAIL"
        print(
            f"[{status}] Segments={report.get('segment_count', 0)} "
            f"| Errors={len(report['errors'])} | Warnings={len(report['warnings'])}"
        )
        for e in report["errors"]:
            print("  " + e)
        for w in report["warnings"]:
            print("  " + w)

    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
