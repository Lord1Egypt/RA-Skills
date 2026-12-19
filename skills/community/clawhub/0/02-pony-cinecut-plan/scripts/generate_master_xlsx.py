#!/usr/bin/env python3
"""Generate the unified 8-Sheet Master AI Film Production XLSX ({ProjectName}_AI_Production_Master.xlsx)."""

import argparse
import json
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

SHEET_NAMES = [
    "Sheet1_Shot_Plan_And_Prompts",
    "Sheet2_Characters_And_T2I",
    "Sheet3_Locations_And_T2I",
    "Sheet4_Props_Vehicles_And_T2I",
    "Sheet5_Brand_Visuals_And_T2I",
    "Sheet6_Edit_Seams_And_Rhythm",
    "Sheet7_Score_And_Audio_Prompts",
    "Sheet8_Script_Coverage_Audit",
]

SHEET1_HEADERS = [
    "Segment ID", "Timecode", "Duration (s)", "Narrative Function", "Formula Source",
    "Location @TAG", "Active Elements", "Shot Size", "Camera Movement", "Lens & Optical Setup",
    "Visual Content", "First-Frame State", "End-Frame State", "Incoming State", "Outgoing State",
    "Emotional Intensity", "Music Beat", "Audio Key Points", "Actor Dialogue", "Original Script Ref",
    "Script Element IDs", "Omission / Compression Reason", "Special Effects", "Transition Type",
    "Cut-Point", "AI Difficulty", "Target Platform", "Downgrade Plan", "Full Segment Elaboration",
    "Integrity Self-Check", "Notes", "Shot Category", "In-Shot Acting Guidance (04)",
    "Full Video Generation Prompt (05)", "Blender Hero Previs Controls (07 Optional)",
]

SHEET2_HEADERS = [
    "@TAG", "Name", "Age", "Appearance Keywords", "Detailed Appearance & Scars",
    "Character Acting Master Profile (04)", "Locked Voice Prompt (04)",
    "Universal High-Detail T2I Prompt (03)", "Appearing Segments", "Emotional Arc",
    "State Stage / Variant", "Parent Asset @TAG (I2I Link)", "Character Card Layout (16:9 6-Grid / 9:16 4-Grid)",
]

SHEET3_HEADERS = [
    "@TAG", "Location", "Time of Day", "Lighting Tone", "Detailed Spatial Description",
    "Universal High-Detail T2I Prompt (03)", "Appearing Segments",
    "State Stage / Variant", "Parent Asset @TAG (I2I Link)",
]

SHEET4_HEADERS = [
    "@TAG", "Name", "Category", "Appearance & Cross-Scene State Evolution",
    "Universal High-Detail T2I Prompt (03)", "Appearing Segments",
    "State Stage / Variant", "Parent Asset @TAG (I2I Link)",
]

SHEET5_HEADERS = [
    "@TAG", "Element Name", "Presentation Spec",
    "Universal High-Detail T2I Prompt (03)", "Appearing Segments",
]

SHEET6_HEADERS = [
    "Seam ID", "Prev -> Next", "Cut Type", "Prev End-Frame Constraint", "Next First-Frame Constraint",
    "Cut-Point", "Axis / 180-Rule", "Audio Transition (J/L-Cut)", "Editor & Atmosphere Notes",
]

SHEET7_HEADERS = [
    "Scene / Segment Range", "Time Range", "Emotional Intensity (1-10)",
    "Anti-References & Score Direction", "Silence Spot", "Foley & Ambience Design",
    "Suno/Udio Safe Instrumental Prompt (06)",
]

SHEET8_HEADERS = [
    "Element ID (F/E)", "Element Category", "Script Excerpt",
    "Mapped Segments", "Coverage Status", "Director Audit Notes",
]


def _clean_cell(val: object, default: str = "[None]", strip_newlines: bool = True) -> object:
    if val is None:
        return default
    if isinstance(val, (int, float)):
        return val
    text = str(val).replace("\r\n", "\n").strip()
    if strip_newlines:
        text = text.replace("\n", " ")
    return text if text else default


def _style_header(ws, row_idx: int, col_count: int) -> None:
    fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    font = Font(bold=True, color="FFFFFF", size=11)
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row_idx, column=col)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _auto_widths(ws, max_w: int = 56) -> None:
    for col in ws.columns:
        col_letter = col[0].column_letter
        longest = 10
        for c in col:
            val = str(c.value or "")
            first_line = max((len(line) for line in val.splitlines()), default=10)
            longest = max(longest, first_line)
            c.alignment = Alignment(vertical="top", wrap_text=True)
        ws.column_dimensions[col_letter].width = min(max(longest + 4, 12), max_w)


def _row_from_item(
    item: object,
    keys: list[str],
    allow_nl_indices: set[int] | None = None,
    defaults: dict[str, str] | None = None,
) -> list:
    allow_nl = allow_nl_indices or set()
    dmap = defaults or {}
    if isinstance(item, list):
        vals = [_clean_cell(v, "[None]", strip_newlines=(idx not in allow_nl)) for idx, v in enumerate(item)]
        while len(vals) < len(keys):
            k = keys[len(vals)]
            vals.append(dmap.get(k, "[None]"))
        return vals
    if isinstance(item, dict):
        return [
            _clean_cell(item.get(k, dmap.get(k, "[None]")), "[None]", strip_newlines=(idx not in allow_nl))
            for idx, k in enumerate(keys)
        ]
    raise TypeError("Row item must be list or dict.")


def build_master_xlsx(data: dict, output_path: Path) -> None:
    wb = Workbook()

    # Sheet 1 (35 cols)
    ws1 = wb.active
    ws1.title = SHEET_NAMES[0]
    ws1.append(SHEET1_HEADERS)
    ws1.freeze_panes = "A2"

    s1_keys = [
        "segment_id", "timecode", "duration_s", "narrative_function", "formula_source", "scene_tag",
        "active_elements", "shot_size", "camera_move", "shot_group_config", "visual_content",
        "first_frame_state", "end_frame_state", "incoming_state", "outgoing_state", "emotional_intensity",
        "music_beat", "audio_key_points", "actor_dialogue", "original_script_ref", "script_element_ids",
        "omission_reason", "special_effects", "transition_type", "cut_point",
        "ai_difficulty", "generation_platform", "downgrade_plan", "full_segment_elaboration",
        "integrity_check", "notes", "shot_category", "acting_guidance", "video_prompt", "blender_previs_prompt",
    ]
    # Allow newlines in cols 33..35 (0-based 32, 33, 34) for human readability of 12-section Seedance prompts
    for seg in data.get("segments", []):
        row = _row_from_item(seg, s1_keys, allow_nl_indices={32, 33, 34})
        if len(row) != 35:
            raise ValueError(f"Sheet1 row has {len(row)} columns; expected strictly 35 columns.")
        ws1.append(row)
    _style_header(ws1, 1, len(SHEET1_HEADERS))
    _auto_widths(ws1)

    asset_defaults = {"state_stage": "Base State", "parent_tag": "[None]"}
    sheet2_defaults = {"state_stage": "Base State", "parent_tag": "[None]", "card_layout": "16:9 6-Grid"}
    sheet_specs = [
        (
            1, "characters", SHEET2_HEADERS,
            ["tag", "name", "age", "keywords", "detailed_description", "acting_master", "locked_voice", "t2i_prompt", "segments", "emotional_arc", "state_stage", "parent_tag", "card_layout"],
            {5, 7},
            sheet2_defaults,
        ),
        (
            2, "scenes", SHEET3_HEADERS,
            ["tag", "location", "time", "lighting", "detailed_description", "t2i_prompt", "segments", "state_stage", "parent_tag"],
            {5},
            asset_defaults,
        ),
        (
            3, "props", SHEET4_HEADERS,
            ["tag", "name", "category", "detailed_description", "t2i_prompt", "segments", "state_stage", "parent_tag"],
            {4},
            asset_defaults,
        ),
        (
            4, "brand_elements", SHEET5_HEADERS,
            ["tag", "element", "spec", "t2i_prompt", "segments"],
            {3},
            None,
        ),
        (
            5, "transitions", SHEET6_HEADERS,
            ["seam_id", "pair", "cut_type", "prev_end", "next_first", "cut_point", "axis", "audio_transition", "editor_notes"],
            set(),
            None,
        ),
        (
            6, "score_plan", SHEET7_HEADERS,
            ["section", "time_range", "intensity", "anti_ref_and_direction", "silence_spot", "foley_design", "music_prompt"],
            {6},
            None,
        ),
        (
            7, "coverage_audit", SHEET8_HEADERS,
            ["element_id", "category", "script_excerpt", "segment_ids", "status", "director_notes"],
            set(),
            None,
        ),
    ]

    for idx, data_key, headers, dict_keys, nl_cols, defaults in sheet_specs:
        ws = wb.create_sheet(title=SHEET_NAMES[idx])
        ws.append(headers)
        ws.freeze_panes = "A2"
        rows = data.get(data_key, [])
        if not rows and data_key in {"brand_elements"}:
            ws.append(["[None]"] * len(headers))
        else:
            for item in rows:
                r = _row_from_item(item, dict_keys, allow_nl_indices=nl_cols, defaults=defaults)
                if len(r) != len(headers):
                    raise ValueError(f"{SHEET_NAMES[idx]} row has {len(r)} columns; expected {len(headers)}.")
                ws.append(r)
        _style_header(ws, 1, len(headers))
        _auto_widths(ws)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(output_path))


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate the 8-Sheet Master AI Film Production XLSX workbook.")
    parser.add_argument("--input", required=True, help="Input JSON file path")
    parser.add_argument("--output", required=True, help="Output XLSX file path")
    args = parser.parse_args()

    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    build_master_xlsx(payload, Path(args.output))
    print(f"Generated 8-Sheet Master XLSX -> {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
