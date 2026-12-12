"""Canonical Feishu form facts imported from the verified ResumeBridge schema.

This module deliberately reads the existing private ``profile_A/B.json``
format instead of inferring facts from an ATS-parsed resume.  The repeat
section configuration is copied from ResumeBridge's ``profile-utils.js`` so
the Autopilot has one source of truth for record counts and section meaning.
"""

from __future__ import annotations

import json
from collections import OrderedDict
from pathlib import Path
import re
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
LEGACY_PROFILE_ROOT = ROOT.parent / "apply-workflow" / "profiles"

# Direct extraction of ResumeBridge src/profile-utils.js's verified repeat
# sections.  ``project``, ``computer`` and ``awards`` exist in its V2 profile
# schema but do not have a dedicated REPEAT_CONFIGS entry; their UI may only
# expose the extension's verified *generic* add button scoped to an exact
# section heading.
REPEAT_CONFIGS: dict[str, dict[str, Any]] = {
    "education": {"section_labels": ["教育经历", "教育背景"], "action_labels": ["添加教育经历", "新增教育经历", "继续添加教育经历"], "anchor_labels": ["学校名称", "学校", "毕业院校"], "max_items": 6},
    "internship": {"section_labels": ["实习经历", "工作实习经历", "实践经历"], "action_labels": ["添加实习经历", "新增实习经历", "继续添加实习经历"], "anchor_labels": ["单位名称", "公司", "公司名称"], "max_items": 6},
    "work": {"section_labels": ["工作经历", "正式工作经历"], "action_labels": ["添加工作经历", "新增工作经历", "继续添加工作经历"], "anchor_labels": ["公司", "公司名称", "单位名称"], "max_items": 8},
    "language": {"section_labels": ["语言能力", "外语能力"], "action_labels": ["添加语言能力", "新增语言能力", "添加外语能力", "新增外语能力"], "anchor_labels": ["证书名称", "证书名称技能名称", "外语种类", "语言类型"], "max_items": 6},
    "awards": {"section_labels": ["获奖", "奖惩情况", "奖项"], "action_labels": [], "anchor_labels": [], "max_items": 8},
    "project": {"section_labels": ["项目经历", "项目经验", "科研项目"], "action_labels": [], "anchor_labels": ["项目名称", "项目标题", "项目名"], "max_items": 6},
    "computer": {"section_labels": ["计算机技能", "技能"], "action_labels": [], "anchor_labels": ["证书名称", "技能名称"], "max_items": 8},
}

FORM_SECTION_KEYS = ("education", "internship", "work", "project", "language", "computer", "awards")
SIMPLE_SECTION_KEYS = ("basic", "self")


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _non_empty_values(values: Any) -> dict[str, str]:
    if not isinstance(values, dict):
        return {}
    return {str(key): _clean(value) for key, value in values.items() if _clean(value)}


def _items(section: Any) -> list[dict[str, str]]:
    if not isinstance(section, dict):
        return []
    raw_items = section.get("items")
    if not isinstance(raw_items, list):
        return []
    return [_non_empty_values(item.get("values")) for item in raw_items if isinstance(item, dict) and _non_empty_values(item.get("values"))]


def _legacy_path(version: str) -> Path:
    normalized = str(version or "").upper()
    if normalized not in {"A", "B"}:
        raise ValueError("resume_version must be A or B")
    return LEGACY_PROFILE_ROOT / f"profile_{normalized}.json"


def load_legacy_profile(version: str, profile_path: str | Path | None = None) -> dict[str, Any]:
    """Load only the existing private ResumeBridge profile object."""
    path = Path(profile_path) if profile_path else _legacy_path(version)
    raw = json.loads(path.read_text(encoding="utf-8"))
    profile_v2 = raw.get("profileV2") if isinstance(raw, dict) else None
    if not isinstance(profile_v2, dict) or not isinstance(profile_v2.get("sections"), dict):
        raise ValueError(f"Invalid legacy ResumeBridge profile: {path}")
    return profile_v2


def _candidate_fallback(candidate: dict[str, Any]) -> dict[str, list[dict[str, str]]]:
    """Backfill only missing legacy values from confirmed merged candidate facts."""
    education = []
    for item in candidate.get("education", []) if isinstance(candidate.get("education"), list) else []:
        if isinstance(item, dict):
            education.append(_non_empty_values({
                "学校": item.get("school"), "专业": item.get("major"), "学历": item.get("degree"),
                "城市": item.get("city"), "结束时间": item.get("graduation_year"),
            }))
    projects = []
    for item in candidate.get("projects", []) if isinstance(candidate.get("projects"), list) else []:
        if isinstance(item, dict):
            projects.append(_non_empty_values({
                "项目名称": item.get("name"),
                "项目内容": "；".join(str(value) for value in item.get("facts", []) if _clean(value)),
                "项目成果": "；".join(str(value) for value in item.get("evidence", []) if _clean(value)),
            }))
    language = []
    for item in candidate.get("language_certifications", []) if isinstance(candidate.get("language_certifications"), list) else []:
        if isinstance(item, dict):
            language.append(_non_empty_values({
                "外语种类": item.get("language"), "证书名称（技能名称）": item.get("certificate"), "掌握程度": item.get("status"),
            }))
    return {"education": education, "project": projects, "language": language}


def build_canonical_form_profile(candidate: dict[str, Any], resume_version: str, *, profile_path: str | Path | None = None,
                                 temporary_fields: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build the only allowed fact source for Feishu form filling.

    Priority is verified legacy A/B profile, then the merged private candidate
    facts for fields absent from the selected resume, then explicitly provided
    temporary user-confirmed fields.  No ATS parser output is accepted here.
    """
    legacy = load_legacy_profile(resume_version, profile_path)
    source = legacy["sections"]
    fallback = _candidate_fallback(candidate)
    sections: dict[str, dict[str, Any]] = {}
    field_sources: dict[str, str] = {}
    for key in FORM_SECTION_KEYS:
        records = _items(source.get(key))
        if not records:
            records = fallback.get(key, [])
            origin = "private_candidate_profile" if records else "legacy_profile"
        else:
            origin = "legacy_profile"
        sections[key] = {"entries": records, "expected_count": len(records), "source": origin}
        for index, entry in enumerate(records):
            for label in entry:
                field_sources[f"{key}[{index}].{label}"] = origin
    for key in SIMPLE_SECTION_KEYS:
        values = _non_empty_values((source.get(key) or {}).get("values"))
        sections[key] = {"values": values, "source": "legacy_profile"}
        for label in values:
            field_sources[f"{key}.{label}"] = "legacy_profile"

    # Temporary data is accepted only when the user supplied it explicitly.
    # It may override an existing canonical field but never creates a record in
    # an otherwise-empty experience section.
    for path, value in (temporary_fields or {}).items():
        text = _clean(value)
        match = re.fullmatch(r"(basic|self)\.([^\.]+)", str(path))
        record_match = re.fullmatch(r"([a-z_]+)\[(\d+)]\.([^\.]+)", str(path))
        if not text:
            continue
        if match:
            section, label = match.groups()
            sections[section]["values"][label] = text
            field_sources[f"{section}.{label}"] = "user_temporary_confirmation"
        elif record_match:
            section, index_text, label = record_match.groups()
            index = int(index_text)
            entries = sections.get(section, {}).get("entries", [])
            if index < len(entries):
                entries[index][label] = text
                field_sources[f"{section}[{index}].{label}"] = "user_temporary_confirmation"
            else:
                # Do not make an empty internship/work/award section exist
                # merely because a caller supplied an ambiguous path.
                field_sources[f"temporary_rejected.{path}"] = "not_an_existing_canonical_record"
        else:
            field_sources[f"temporary_rejected.{path}"] = "invalid_canonical_path"
    return {
        "schema": "resume_bridge_profile_v2_feishu_canonical/v1", "resume_version": str(resume_version).upper(),
        "sections": sections, "field_sources": field_sources,
        "temporary_fields": {str(key): _clean(value) for key, value in (temporary_fields or {}).items() if _clean(value)},
        "provenance": "apply-workflow/profiles/profile_<version>.json; ATS prefill is untrusted",
    }


def _normal(value: Any) -> str:
    return re.sub(r"\s+", "", _clean(value)).lower()


# Feishu ATSX form label aliases: canonical ResumeBridge label -> real form
# label observed on the SenseTime apply page.  The canonical profile itself is
# never rewritten to suit one ATS.
LABEL_ALIASES: dict[str, str] = {
    # education
    "学校": "学校名称",
    "学历": "学历",
    "专业": "专业",
    "学历类型": "学历类型",
    "开始时间": "起止时间",
    "结束时间": "起止时间",
    # project
    "项目名称": "项目名称",
    "项目内容": "描述",
    "项目成果": "描述",
    "项目角色": "项目角色",
    # language
    "外语种类": "语言",
    # 掌握程度 (certificate status, e.g. CET-4 已通过) is intentionally NOT
    # mapped to the ATS 精通程度 (language proficiency).  The two are separate
    # concepts; proficiency is never inferred from a certificate pass status.
    # basic / self
    "姓名": "姓名",
    "电话": "手机号码",
    "邮箱": "邮箱",
    "自我评价": "自我评价",
}

REVERSE_LABEL_ALIASES: dict[str, str] = {}
for _canonical_label, _form_label in LABEL_ALIASES.items():
    REVERSE_LABEL_ALIASES.setdefault(_form_label, _canonical_label)


def form_label_for(canonical_label: str) -> str:
    """Canonical label -> real form label (identity when unmapped)."""
    return LABEL_ALIASES.get(canonical_label, canonical_label)


def normalize_value(value: Any) -> str:
    """Compare-safe normalization: date tokens, then phone (strip +86/sep)."""
    text = _normal(value)
    if not text:
        return text
    # Only treat as a date range when the value looks date-like (no letters/+).
    if re.search(r"\d{4}-\d{2}", text) and not re.search(r"[a-zA-Z\+]", text):
        # 至今 is meaningful for ongoing periods; never drop it.
        if re.search(r"至今|现在|目前", text):
            return text
        months = re.findall(r"\d{4}-\d{2}", text)
        if months:
            return "|".join(sorted(months))
    digits = re.sub(r"\D", "", text)
    if len(digits) >= 11:
        if digits.startswith("86"):
            digits = digits[2:]
        return digits
    return text


def audit_canonical_sections(canonical: dict[str, Any], actual_sections: dict[str, Any]) -> dict[str, Any]:
    """Intersection-based canonical audit.

    Only fields that the current ATS actually exposes AND that we have a
    canonical mapping for participate in the Gate.  Absent ATS fields are
    reported as NOT_APPLICABLE and never block.  A zero-entry canonical
    section is a hard rule: any parser-created content there blocks with
    UNEXPECTED_CONTENT.  Values are normalized before comparison so pure
    formatting differences (phone country code/separators, date tokens) never
    fail the Gate.
    """
    rows: list[dict[str, Any]] = []
    blocked: list[str] = []
    need_user_input: list[str] = []
    for key in FORM_SECTION_KEYS:
        expected = canonical.get("sections", {}).get(key, {})
        expected_entries = expected.get("entries", []) if isinstance(expected, dict) else []
        actual = actual_sections.get(key, {}) if isinstance(actual_sections, dict) else {}
        form_labels = [str(value) for value in (actual.get("form_labels") or [])]
        required_form_labels = [str(value) for value in (actual.get("required_form_labels") or [])]
        actual_entries = actual.get("entries", []) if isinstance(actual, dict) else []
        actual_entries = [entry for entry in actual_entries if isinstance(entry, dict) and any(_clean(value) for value in entry.values())]
        # Older snapshot callers did not carry the explicit marker.  Actual
        # values or exposed labels are themselves proof that a section exists.
        section_present = bool(actual.get("section_present")) or bool(form_labels) or bool(actual_entries)
        if not section_present:
            # Section has no real container on this ATS: nothing to fill, no
            # unexpected content can exist there either.
            rows.append({"section": key, "expected": f"{len(expected_entries)} entries" if expected_entries else "0 entries",
                         "actual": "ATS section absent", "status": "NOT_APPLICABLE"})
            continue
        if len(expected_entries) == 0 and actual_entries:
            rows.append({"section": key, "expected": "0 entries", "actual": f"{len(actual_entries)} entries", "status": "UNEXPECTED_CONTENT"})
            blocked.append(f"unexpected_{key}")
            continue
        if len(actual_entries) != len(expected_entries):
            rows.append({"section": key, "expected": f"{len(expected_entries)} entries", "actual": f"{len(actual_entries)} entries", "status": "COUNT_MISMATCH"})
            blocked.append(f"count_{key}")
            continue
        rows.append({"section": key, "expected": f"{len(expected_entries)} entries", "actual": f"{len(actual_entries)} entries", "status": "MATCH"})
        for index, expected_entry in enumerate(expected_entries):
            actual_entry = actual_entries[index] if index < len(actual_entries) else {}
            # Several canonical labels may map to one real form label (e.g.
            # 项目内容 + 项目成果 -> 描述, 开始时间 + 结束时间 -> 起止时间).
            # Compare per form label against the merged canonical value.
            groups: "OrderedDict[str, list[tuple[str, str]]]" = OrderedDict()
            for label, value in expected_entry.items():
                groups.setdefault(form_label_for(label), []).append((label, str(value)))
            mapped_form_labels = set(groups.keys())
            for form_label, members in groups.items():
                if form_label not in form_labels:
                    for label, _ in members:
                        rows.append({"section": key, "field": label, "expected": str(expected_entry.get(label)),
                                     "actual": "ATS field absent", "status": "NOT_APPLICABLE"})
                    continue
                first_canonical = members[0][0]
                expected_merged = "；".join(value for _, value in members if _clean(value))
                # Actual value merges every canonical label in the group (e.g.
                # 开始时间 + 结束时间 for 起止时间, 项目内容 + 项目成果 for 描述).
                actual_parts = [_clean(actual_entry.get(label)) for label, _ in members]
                actual_merged = "；".join(part for part in actual_parts if part)
                status = "MATCH" if normalize_value(expected_merged) == normalize_value(actual_merged) else "MISMATCH"
                rows.append({"section": key, "field": form_label, "expected": expected_merged, "actual": actual_merged, "status": status})
                if status != "MATCH":
                    blocked.append(f"{key}.{index}.{form_label}")
            # Language proficiency is a semantic checkpoint, deliberately
            # scoped to the language section only: certificate pass status
            # (掌握程度) must never be inferred as a proficiency level.  When
            # the ATS exposes 精通程度 and the profile holds no confirmed
            # proficiency, ask the user instead of guessing.
            if key == "language" and "精通程度" in form_labels and "精通程度" not in mapped_form_labels:
                if not _clean(actual_entry.get("精通程度")):
                    rows.append({"section": key, "field": "精通程度", "expected": "unconfirmed",
                                 "actual": "", "status": "NEED_USER_INPUT"})
                    need_user_input.append(f"{key}.精通程度")
    for key in SIMPLE_SECTION_KEYS:
        expected_values = canonical.get("sections", {}).get(key, {}).get("values", {})
        actual_values = actual_sections.get(key, {}).get("values", {}) if isinstance(actual_sections, dict) else {}
        form_labels = [str(value) for value in (actual_sections.get(key, {}).get("form_labels") or [])]
        for label, expected_value in expected_values.items():
            if form_label_for(label) not in form_labels:
                rows.append({"section": key, "field": label, "expected": expected_value,
                             "actual": "ATS field absent", "status": "NOT_APPLICABLE"})
                continue
            actual_value = _clean(actual_values.get(label))
            status = "MATCH" if normalize_value(expected_value) == normalize_value(actual_value) else "MISMATCH"
            rows.append({"section": key, "field": label, "expected": expected_value, "actual": actual_value, "status": status})
            if status != "MATCH":
                blocked.append(f"{key}.{label}")
    if blocked:
        status = "BLOCKED_UNEXPECTED_CONTENT" if any(item.startswith("unexpected_") for item in blocked) else "BLOCKED_MISMATCH"
    elif need_user_input:
        status = "NEED_USER_INPUT"
    else:
        status = "PASS"
    return {"status": status, "rows": rows, "blocked_fields": blocked, "need_user_input": need_user_input}
