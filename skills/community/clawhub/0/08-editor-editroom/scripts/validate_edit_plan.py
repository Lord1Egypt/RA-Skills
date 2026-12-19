#!/usr/bin/env python3
"""Validate Editroom AI assembly plan JSON and verify prompt MCP tool calls against real 43-tool schema."""

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_TOP = [
    "project_name",
    "sequence",
    "tracks",
    "timeline_clips",
    "audio_mix",
    "color_grade_plan",
    "export_spec",
]

VALID_FPS = {23.976, 24.0, 25.0, 29.97, 30.0, 50.0, 59.94, 60.0, 100.0, 119.88, 120.0}
VALID_TRANSITIONS = {"none", "dissolve", "dipToBlack", "wipe"}
VALID_CODECS = {"h264", "hevc"}
VALID_FORMATS = {"video", "audio"}
VALID_SHAPES = {"original", "vertical", "square", "portrait"}

# Exact schema whitelist for all 43 editroom MCP tools
EDITROOM_TOOL_PARAMS: dict[str, set[str]] = {
    "add_clip": {"asset_id", "duration", "source_start", "start", "track"},
    "add_solid": {"color", "duration", "start", "track"},
    "add_title": {"duration", "start", "text", "track"},
    "add_track": {"kind"},
    "analyze_media": {"asset_id", "moment_length"},
    "auto_edit": set(),
    "delete_clips": {"clip_ids", "ripple"},
    "delete_markers": {"all", "marker_ids"},
    "detach_audio": {"clip_id"},
    "download_media": {"licence", "name", "source_page", "url"},
    "duplicate_clip": {"clip_id", "start"},
    "export": {
        "codec", "format", "height", "include_audio", "loudness", "name",
        "quality", "range_only", "reframe_x", "reframe_y", "shape", "wait",
    },
    "export_status": set(),
    "freeze_frame": {"at", "clip_id", "seconds"},
    "get_frame": {"time"},
    "get_project": set(),
    "get_transcript": {"asset_id", "words"},
    "history": {"action"},
    "import_media": {"paths"},
    "list_looks": set(),
    "list_media": set(),
    "look_at_media": {"asset_id", "frames", "times"},
    "move_clip": {"clip_id", "start", "track"},
    "note_media": {"asset_id", "notes"},
    "playback": {"action", "time"},
    "reverse_clip": {"clip_id"},
    "save_project": set(),
    "search_media": {"said", "shows"},
    "set_audio": {"clip_id", "fade_in", "fade_out", "gain_db"},
    "set_captions": {"clip_ids", "edit", "hidden", "highlight", "position", "remove", "size"},
    "set_grade": {
        "clip_ids", "contrast", "enabled", "exposure", "highlights_level",
        "look", "look_intensity", "midtones_level", "saturation", "shadows_level", "temperature", "tint",
    },
    "set_in_out": {"clear", "in", "out"},
    "set_marker": {"color", "marker_id", "name", "time"},
    "set_sequence": {"fps", "hdr", "height", "width"},
    "set_solid_color": {"clip_id", "color"},
    "set_speed": {"clip_id", "speed"},
    "set_speed_ramp": {"around", "clip_id", "ease", "from", "remove", "speed", "to"},
    "set_title_style": {"bold", "clip_id", "color", "font", "size", "text", "x", "y"},
    "set_track": {"gain_db", "hidden", "locked", "muted", "solo", "track"},
    "set_transform": {"clip_id", "focus_x", "focus_y", "reset", "scale", "x", "y", "zoom", "zoom_seconds", "zoom_smooth", "zoom_start"},
    "set_transition": {"clip_id", "duration", "kind"},
    "split_clip": {"at", "clip_id"},
    "trim_clip": {"clip_id", "end", "start"},
}


def lint_editroom_prompt(prompt_text: str) -> list[str]:
    errs: list[str] = []
    call_re = re.compile(r"\b([a-z][a-z0-9_]+)\(([^()\n]{0,300})\)")
    kw_re = re.compile(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\s*=")
    for idx, line in enumerate(prompt_text.splitlines(), start=1):
        for m in call_re.finditer(line):
            tool, args = m.group(1), m.group(2)
            if tool in EDITROOM_TOOL_PARAMS:
                valid = EDITROOM_TOOL_PARAMS[tool]
                for kw in kw_re.findall(args):
                    if kw not in valid:
                        errs.append(
                            f"Editroom prompt line {idx}: tool {tool}() has hallucinated parameter '{kw}' "
                            f"(allowed: {sorted(valid)})."
                        )
    return errs


def validate_edit_plan(plan: dict, prompt_text: str | None = None) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    for f in REQUIRED_TOP:
        if f not in plan:
            errors.append(f"Missing required top-level field: {f}")

    if errors:
        return {"passed": False, "errors": errors, "warnings": warnings}

    seq = plan.get("sequence", {})
    fps = seq.get("fps")
    try:
        fps_val = float(fps)
        if not any(abs(fps_val - vf) < 0.01 for vf in VALID_FPS):
            errors.append(f"Sequence frame rate fps={fps} is not in Editroom's supported list.")
    except (TypeError, ValueError):
        errors.append(f"Invalid sequence frame rate fps='{fps}'.")

    for dim in ("width", "height"):
        if not isinstance(seq.get(dim), (int, float)) or seq[dim] <= 0:
            errors.append(f"sequence.{dim} must be a positive number.")

    clips = plan.get("timeline_clips", [])
    if not isinstance(clips, list) or not clips:
        errors.append("timeline_clips cannot be empty.")
    else:
        v1_clips = []
        for idx, c in enumerate(clips):
            cid = c.get("clip_id", f"clip_{idx}")
            track = str(c.get("track", "")).strip()
            try:
                start = float(c["start"])
                dur = float(c["duration"])
                if dur <= 0:
                    errors.append(f"[{cid}] duration must be greater than 0.")
                end = start + dur
            except (KeyError, TypeError, ValueError):
                errors.append(f"[{cid}] Missing or invalid start/duration.")
                continue

            tr = c.get("transition_in", {"kind": "none", "duration": 0})
            if isinstance(tr, dict):
                kind = tr.get("kind", "none")
                tr_dur = float(tr.get("duration", 0))
                if kind not in VALID_TRANSITIONS:
                    errors.append(
                        f"[{cid}] Transition kind '{kind}' is not supported by Editroom (allowed: {sorted(VALID_TRANSITIONS)})."
                    )
                elif kind != "none" and not (0.1 <= tr_dur <= 2.0):
                    warnings.append(f"[{cid}] Transition duration {tr_dur}s should normally stay within 0.1-2.0s.")

            if track == "V1":
                v1_clips.append((cid, start, end, bool(c.get("black_gap", False))))

        v1_clips.sort(key=lambda x: x[1])
        for i in range(1, len(v1_clips)):
            prev_id, _, prev_end, _ = v1_clips[i - 1]
            curr_id, curr_start, _, allow_gap = v1_clips[i]
            if curr_start < prev_end - 0.02:
                errors.append(
                    f"Unintended V1 track overlap: {prev_id} ends at {prev_end:.2f}s, "
                    f"while {curr_id} starts at {curr_start:.2f}s."
                )
            elif curr_start - prev_end > 0.05 and not allow_gap:
                warnings.append(
                    f"Unmarked gap on V1 track: {prev_id} -> {curr_id} has a {curr_start - prev_end:.2f}s gap."
                )

    amix = plan.get("audio_mix", {})
    if isinstance(amix, dict):
        dlg_db = amix.get("dialogue_gain_db")
        mus_db = amix.get("music_gain_db")
        if isinstance(dlg_db, (int, float)) and isinstance(mus_db, (int, float)):
            if mus_db > dlg_db - 8:
                errors.append(
                    f"Audio mix level conflict: music gain ({mus_db} dB) is not ducked at least 8 dB below dialogue ({dlg_db} dB)!"
                )
        if not amix.get("silence_spots_honored", False):
            warnings.append("audio_mix.silence_spots_honored is not true; verify silence spots are properly cut.")

    exp = plan.get("export_spec", {})
    if not isinstance(exp, dict):
        errors.append("export_spec must be an object.")
    else:
        if exp.get("codec") not in VALID_CODECS:
            errors.append(f"Invalid export_spec.codec '{exp.get('codec')}' (allowed: h264 / hevc).")
        if exp.get("format", "video") not in VALID_FORMATS:
            errors.append(f"Invalid export_spec.format '{exp.get('format')}' (allowed: video / audio).")
        if exp.get("shape", "original") not in VALID_SHAPES:
            errors.append(f"Invalid export_spec.shape '{exp.get('shape')}'.")
        loud = exp.get("loudness")
        if loud is not None:
            try:
                lv = float(loud)
                if not (-24.0 <= lv <= -12.0):
                    errors.append(f"export_spec.loudness={lv} LUFS is outside safe broadcast/web range [-24, -12].")
            except (TypeError, ValueError):
                errors.append(f"Invalid export_spec.loudness='{loud}'.")

    if prompt_text:
        errors.extend(lint_editroom_prompt(prompt_text))

    return {
        "passed": len(errors) == 0,
        "clip_count": len(clips) if isinstance(clips, list) else 0,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate Editroom AI assembly plan JSON and master prompt MCP tool arguments."
    )
    parser.add_argument("plan", help="Path to edit_plan.json")
    parser.add_argument("--prompt", default=None, help="Optional Editroom prompt .txt/.md file to check against tool schema")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    prompt_text = Path(args.prompt).read_text(encoding="utf-8") if args.prompt else None
    res = validate_edit_plan(plan, prompt_text)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(
            f"[{'PASS' if res['passed'] else 'FAIL'}] clips={res.get('clip_count', 0)} "
            f"| errors={len(res['errors'])} | warnings={len(res['warnings'])}"
        )
        for e in res["errors"]:
            print("  ERROR:", e)
        for w in res["warnings"]:
            print("  WARN:", w)
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
