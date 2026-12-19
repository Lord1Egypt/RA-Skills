#!/usr/bin/env python3
"""Lint final video prompts against budgets, Higgsfield leaks, structure depth, optics, continuity, and previs."""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

BUDGET_SCRIPT = Path(__file__).resolve().parents[2] / "00-cinema-pipeline" / "scripts" / "check_prompt_budget.py"
spec = importlib.util.spec_from_file_location("check_prompt_budget", BUDGET_SCRIPT)
budget_mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(budget_mod)

LEAKAGE_PATTERNS = [
    r"\bscene\s+\d+\b",
    r"\bprevious\s+shot\b",
    r"\blast\s+shot\b",
    r"\bas\s+above\b",
    r"\bsame\s+as\s+before\b",
    r"\bcontinues\s+from\b",
]

BANNED_OPTICS_PATTERNS = [
    r"\b\d{2,3}\s?mm\b",
    r"\bf/\d(\.\d)?\b",
    r"\bISO\s*\d+\b",
    r"\bCooke\s*S4\b",
    r"\bMaster\s*Prime\b",
    r"\bHelios\b",
    r"\bSigma\b",
]

WEAK_SPATIAL_WORDS = [
    r"\bsomewhere\b",
    r"\bin\s+the\s+area\b",
    r"\bnearby\b",
    r"\baround\s+there\b",
    r"\bsomeplace\b",
]

CORE_STRUCTURE_GROUPS = [
    ("Space/First-Frame", r"(first\s+frame|foreground|midground|background|spatial\s+layout)"),
    ("Optics/FOV", r"(diagonal\s+FOV|field\s+of\s+view|\bFOV\b|\d+\s*(?:°|deg(?:rees?)?))"),
    (
        "Camera/Movement",
        r"(camera\s+position|camera\s+move|locked-off|static|dolly|track|pan|tilt|handheld|steadicam|push-in|pull-back)",
    ),
    ("Physics/Lighting", r"(gravity|physics|contact|key\s+light|rim\s+light|exposure|shadow|specular)"),
    ("Audio/Dialogue", r"(no\s+dialogue|dialogue|room\s+tone|foley|audio|silence|ambient)"),
]

EMPTY_PROP_MARKERS = {"none", "[none]", "empty", "n/a", "-"}


def lint_video_prompt(
    text: str,
    platform: str,
    lang: str = "en",
    ledger_path: Path | None = None,
    segment_id: str | None = None,
    previs_path: Path | None = None,
) -> dict:
    budget_res = budget_mod.evaluate_budget(text, platform, lang)
    errors: list[str] = []
    warnings: list[str] = []

    if budget_res["status"] == "FAIL_BRAND_LEAK":
        errors.append(budget_res["advice"])
    elif budget_res["status"] != "PASS":
        warnings.append(budget_res["advice"])

    baked_transitions = budget_mod.find_baked_transition_violations(text)
    if baked_transitions:
        errors.append(
            f"Baked-in post-production transitions / black frames are forbidden {baked_transitions}: "
            "AI video prompts must output clean, native raw footage only—never write fade-in/out, "
            "dissolves, dip-to-black, or transition effects (all editorial transitions belong in post)!"
        )

    for pat in LEAKAGE_PATTERNS:
        m = re.search(pat, text, re.I)
        if m:
            errors.append(
                f"Context leakage violation '{m.group(0)}': output prompt must be self-contained and "
                "must never reference a previous shot or scene number."
            )

    for pat in BANNED_OPTICS_PATTERNS:
        m = re.search(pat, text, re.I)
        if m:
            warnings.append(
                f"Legacy lens metadata detected '{m.group(0)}': replace with diagonal FOV degrees + observable optical physics."
            )

    for pat in WEAK_SPATIAL_WORDS:
        m = re.search(pat, text, re.I)
        if m:
            warnings.append(
                f"Vague spatial wording detected '{m.group(0)}': replace with measurable distance/placement "
                "(e.g., 'within 1 meter', 'left third of frame')."
            )

    if platform in {"seedance2.5", "magi2"} and lang == "en":
        missing_groups = [label for label, pat in CORE_STRUCTURE_GROUPS if not re.search(pat, text, re.I)]
        if len(missing_groups) >= 2:
            errors.append(
                f"Incomplete prompt architecture (4-line shorthand risk): Seedance/MAGI-2 full-spec prompt is "
                f"missing critical dimensions {missing_groups}!"
            )
        elif missing_groups:
            warnings.append(f"Consider reinforcing prompt structure dimensions: {missing_groups}")

    if ledger_path and segment_id:
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        seg = next((s for s in ledger.get("segments", []) if s.get("segment_id") == segment_id), None)
        if not seg:
            errors.append(f"Segment {segment_id} not found in continuity ledger.")
        else:
            for c_tag in seg.get("active_characters", []):
                if c_tag.startswith("@") and c_tag not in text:
                    errors.append(f"Continuity omission: ledger requires active character {c_tag}, missing from prompt.")
            loc_tag = seg.get("location_tag", "")
            if isinstance(loc_tag, str) and loc_tag.startswith("@") and loc_tag not in text:
                warnings.append(f"Ledger location tag {loc_tag} does not appear in prompt.")
            for c_tag, hand_info in seg.get("props_in_hands", {}).items():
                if isinstance(hand_info, dict):
                    for slot in ("left_hand", "right_hand", "both_hands"):
                        prop = str(hand_info.get(slot, "")).strip()
                        if prop and prop.lower() not in EMPTY_PROP_MARKERS:
                            keywords = [w for w in re.split(r"[\s_@(),]+", prop) if len(w) >= 2]
                            if keywords and not any(k.lower() in text.lower() for k in keywords):
                                errors.append(
                                    f"Continuity omission: {c_tag}'s {slot} holds '{prop}', missing from prompt!"
                                )

    if previs_path:
        previs = json.loads(previs_path.read_text(encoding="utf-8"))
        if not re.search(
            r"(@PREVIS|previs|blockout|motion\s+reference|video\s+reference|V2V|video-to-video)",
            text,
            re.I,
        ):
            errors.append(
                "On-demand Blender V2V omission: --previs was provided, but prompt does not explicitly "
                "bind the previs reference video (e.g., @PREVIS_S05)."
            )
        if not re.search(r"(replace|photoreal|100%\s*match|100%\s*matches|re-skin)", text, re.I):
            warnings.append(
                "On-demand Blender V2V reminder: explicitly state that 'color-coded 3D previs geometry "
                "is 100% replaced with photorealistic still-frame assets'."
            )
        previs_fov = previs.get("fov_deg")
        if isinstance(previs_fov, (int, float)):
            fov_matches = [int(x) for x in re.findall(r"(?<!\d)(\d{1,3})\s*(?:°|-?\s*deg(?:ree)?s?)", text, re.I)]
            if fov_matches and not any(abs(f - float(previs_fov)) <= 8.0 for f in fov_matches):
                errors.append(
                    f"V2V optical drift: Blender previs specifies diagonal FOV={previs_fov} deg, "
                    f"but video prompt states {fov_matches} deg (deviation > +/-8 deg). Must match previs camera!"
                )

    return {
        "passed": len(errors) == 0,
        "budget": budget_res,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Lint video generation prompts for detail floor (unlimited length), structural completeness, "
        "Higgsfield sanitization, self-contained sealing, and Blender previs alignment."
    )
    parser.add_argument("--platform", required=True)
    parser.add_argument("--lang", default="en", choices=["zh", "en"])
    parser.add_argument("--file", required=True, help="Path to video prompt file")
    parser.add_argument("--ledger", default=None, help="Optional continuity ledger JSON path")
    parser.add_argument("--segment", default=None, help="Target segment ID, e.g. S02")
    parser.add_argument("--previs", default=None, help="Optional on-demand Blender previs_spec.json path")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    text = Path(args.file).read_text(encoding="utf-8")
    res = lint_video_prompt(
        text,
        args.platform,
        args.lang,
        Path(args.ledger) if args.ledger else None,
        args.segment,
        Path(args.previs) if args.previs else None,
    )
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"[{'PASS' if res['passed'] else 'FAIL'}] chars={res['budget']['char_count']} (unlimited)")
        for e in res["errors"]:
            print("  ERROR:", e)
        for w in res["warnings"]:
            print("  WARN:", w)
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
