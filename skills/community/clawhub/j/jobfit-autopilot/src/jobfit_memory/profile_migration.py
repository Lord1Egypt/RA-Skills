"""One-time, local-only migration from ResumeBridge A/B backups.

This module intentionally carries facts into JobFit's candidate schema without
selecting a nicer conflicting value.  A/B resume presentation stays separate
under ``resumes``; Candidate Fit consumes only the fact fields outside it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_A = ROOT.parent / "apply-workflow" / "profiles" / "profile_A.json"
DEFAULT_B = ROOT.parent / "apply-workflow" / "profiles" / "profile_B.json"
PRIVATE_PROFILE = ROOT / "data" / "private" / "candidate_profile.json"
PRIVATE_AUDIT = ROOT / "data" / "private" / "candidate_profile_migration_audit.json"


def _read(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _sections(backup: dict[str, Any]) -> dict[str, Any]:
    sections = backup.get("profileV2", {}).get("sections")
    if not isinstance(sections, dict):
        raise ValueError("Expected ResumeBridge profileV2.sections")
    return sections


def _values(section: dict[str, Any] | None) -> dict[str, Any]:
    return (section or {}).get("values", {}) if isinstance((section or {}).get("values", {}), dict) else {}


def _items(section: dict[str, Any] | None) -> list[dict[str, Any]]:
    values = (section or {}).get("items", [])
    return values if isinstance(values, list) else []


def _unique(items: list[str]) -> list[str]:
    result: list[str] = []
    for item in items:
        cleaned = str(item).strip()
        if cleaned and cleaned not in result:
            result.append(cleaned)
    return result


def _project_facts(item: dict[str, Any]) -> list[str]:
    values = _values(item)
    # Existing ResumeBridge fields are direct resume facts. Keep every populated
    # field, rather than inventing an interpretation or synthetic metric.
    return _unique([str(values.get(key, "")) for key in ("项目内容", "本人职责", "项目成果")])


def _resume_view(sections: dict[str, Any]) -> dict[str, Any]:
    computer = [_values(item) for item in _items(sections.get("computer"))]
    skills = [
        {"name": values.get("证书名称（技能名称）", ""), "level": values.get("掌握程度", "")}
        for values in computer if values.get("证书名称（技能名称）")
    ]
    projects = []
    for item in _items(sections.get("project")):
        values = _values(item)
        if values.get("项目名称"):
            projects.append({"name": values["项目名称"], "facts": _project_facts(item)})
    self_values = _values(sections.get("self"))
    other_values = _values(sections.get("other"))
    return {
        "summary": str(self_values.get("自我描述", "")), "skills": skills, "projects": projects,
        "ai_capabilities": _unique([str(self_values.get("自我评价", "")), str(other_values.get("爱好及专长", ""))]),
    }


def _education(sections: dict[str, Any]) -> list[dict[str, Any]]:
    values = _values((_items(sections.get("education")) or [{}])[0])
    if not values:
        return []
    return [{
        "degree": str(values.get("学历", "")), "major": str(values.get("专业", "")),
        "school": str(values.get("学校", "")), "city": str(values.get("城市", "")),
        "graduation_year": int(str(values.get("结束时间", ""))[:4]) if str(values.get("结束时间", ""))[:4].isdigit() else None,
    }]


def _merge_projects(a_sections: dict[str, Any], b_sections: dict[str, Any]) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for version, sections in (("A", a_sections), ("B", b_sections)):
        for item in _items(sections.get("project")):
            values = _values(item)
            name = str(values.get("项目名称", "")).strip()
            if not name:
                continue
            record = merged.setdefault(name, {"name": name, "facts": [], "evidence": []})
            for fact in _project_facts(item):
                if fact not in record["facts"]:
                    record["facts"].append(fact)
            record["evidence"].append(f"ResumeBridge profile {version}")
    return list(merged.values())


def validate_candidate_profile(profile: dict[str, Any]) -> dict[str, Any]:
    """Small local schema check for the deterministic JobFit profile contract."""
    errors: list[str] = []
    for field in ("profile_version", "education", "skills", "programming", "ai_capabilities", "projects", "target_cities", "target_directions", "resumes"):
        if field not in profile:
            errors.append(f"missing:{field}")
    if not isinstance(profile.get("education"), list) or not profile.get("education"):
        errors.append("education must be a non-empty list")
    elif not profile["education"][0].get("degree"):
        errors.append("education[0].degree missing")
    if profile.get("programming", {}).get("level") != "基础":
        errors.append("programming.level must preserve conservative value: 基础")
    if not isinstance(profile.get("resumes"), dict) or not {"A", "B"}.issubset(profile.get("resumes", {})):
        errors.append("resumes must include A and B")
    for version in ("A", "B"):
        resume = profile.get("resumes", {}).get(version, {})
        if not isinstance(resume, dict) or not isinstance(resume.get("projects"), list):
            errors.append(f"resumes.{version} must be a structured resume")
    return {"valid": not errors, "errors": errors, "schema": "jobfit-candidate-profile-v1"}


def migrate_resume_bridge_profiles(
    source_a: str | Path = DEFAULT_A, source_b: str | Path = DEFAULT_B,
    output: str | Path = PRIVATE_PROFILE, audit_output: str | Path = PRIVATE_AUDIT,
) -> dict[str, Any]:
    a_sections, b_sections = _sections(_read(source_a)), _sections(_read(source_b))
    a_education, b_education = _education(a_sections), _education(b_sections)
    if a_education != b_education:
        # The fact profile does not silently choose one education record.
        raise ValueError("A/B education records conflict; resolve manually before migration.")
    education = a_education
    a_computer = [_values(item) for item in _items(a_sections.get("computer"))]
    b_computer = [_values(item) for item in _items(b_sections.get("computer"))]
    python_levels = [str(item.get("掌握程度", "")) for item in a_computer + b_computer if item.get("证书名称（技能名称）") == "Python"]
    if not python_levels or not all("基础" in value for value in python_levels):
        raise ValueError("Python level is absent or conflicts; migration will not upgrade it.")
    a_self, b_self = _values(a_sections.get("self")), _values(b_sections.get("self"))
    a_other, b_other = _values(a_sections.get("other")), _values(b_sections.get("other"))
    profile = {
        "profile_version": "private-merged-resumebridge-A-B-v1",
        "privacy": {"contains_real_personal_data": True, "local_only": True, "source": "ResumeBridge A/B backups"},
        "education": education,
        "skills": ["Python"],
        "programming": {"languages": ["Python"], "level": "基础"},
        "ai_capabilities": _unique([
            str(a_self.get("自我评价", "")), str(b_self.get("自我评价", "")),
            str(a_other.get("爱好及专长", "")), str(b_other.get("爱好及专长", "")),
        ]),
        "projects": _merge_projects(a_sections, b_sections),
        "target_cities": _unique([
            str(_values((_items(a_sections.get("intention")) or [{}])[0]).get("期望工作城市", "")),
            str(_values((_items(b_sections.get("intention")) or [{}])[0]).get("期望工作城市", "")),
        ]),
        "graduation_year": education[0].get("graduation_year"),
        "target_directions": _unique([
            "AI应用", "Agent", "AI解决方案", "FDE",
        ]),
        "language_certifications": [{"language": "英语", "certificate": "CET-4", "status": "passed"}],
        # Only explicit non-sensitive user data is eligible for a later ATS field
        # plan.  We intentionally omit nationality, salary, transfer preference,
        # declarations, identity/family/health and any test score.
        "application_fields": {},
        "resumes": {"A": _resume_view(a_sections), "B": _resume_view(b_sections)},
    }
    validation = validate_candidate_profile(profile)
    if not validation["valid"]:
        raise ValueError("Migrated profile failed schema validation: " + "; ".join(validation["errors"]))
    output_path, audit_path = Path(output), Path(audit_output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    audit = {
        "migration": "ResumeBridge A/B → JobFit Candidate Profile", "source_files": [str(Path(source_a)), str(Path(source_b))],
        "validation": validation, "education_conflicts": [], "python_level": "基础",
        "language_result": "CET-4: passed (score deliberately omitted)",
        "merged_project_count": len(profile["projects"]), "resume_versions": ["A", "B"],
        "excluded_uninferred_fields": ["nationality", "salary", "transfer_preference", "internships", "awards", "work_experience", "sensitive_identity_fields"],
    }
    audit_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"profile_path": str(output_path), "audit_path": str(audit_path), "validation": validation,
            "project_count": len(profile["projects"]), "resume_versions": ["A", "B"]}
