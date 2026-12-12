"""Candidate onboarding: normalize a local profile and request only missing decisions."""

from __future__ import annotations

from typing import Any


REQUIRED_DECISIONS = (
    ("target_cities", "你优先投递哪些城市？"),
    ("graduation_year", "你的毕业届别（例如 2027）是什么？"),
)


def _first_education(profile: dict[str, Any]) -> dict[str, Any]:
    education = profile.get("education") or []
    return education[0] if education and isinstance(education[0], dict) else {}


def normalize_candidate_profile(profile: dict[str, Any]) -> dict[str, Any]:
    """Return the existing public profile shape without inventing missing facts."""
    result = dict(profile)
    education = _first_education(result)
    preferences = result.get("preferences") if isinstance(result.get("preferences"), dict) else {}
    target_cities = result.get("target_cities") or preferences.get("target_cities") or preferences.get("cities") or []
    if isinstance(target_cities, str):
        target_cities = [target_cities]
    graduation_year = result.get("graduation_year") or education.get("graduation_year")
    result["target_cities"] = list(target_cities)
    if graduation_year:
        result["graduation_year"] = int(graduation_year)
    result.setdefault("target_directions", [])
    result.setdefault("skills", [])
    result.setdefault("ai_capabilities", [])
    result.setdefault("projects", [])
    result.setdefault("education", [])
    result.setdefault("resumes", {})
    return result


def build_candidate_career_profile(profile: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_candidate_profile(profile)
    education = _first_education(normalized)
    missing = [
        {"field": field, "question": question}
        for field, question in REQUIRED_DECISIONS
        if not normalized.get(field)
    ]
    # Degree is only asked if education is absent; it is otherwise derived.
    if not education.get("degree"):
        missing.append({"field": "degree", "question": "你的最高学历是什么？"})
    return {
        "profile_version": normalized.get("profile_version", "unversioned"),
        "education": normalized["education"],
        "skills": normalized["skills"],
        "projects": normalized["projects"],
        "ai_capabilities": normalized["ai_capabilities"],
        "target_cities": normalized["target_cities"],
        "graduation_year": normalized.get("graduation_year"),
        "target_directions": normalized["target_directions"],
        "missing_required_questions": missing,
        "ready_for_discovery": not missing,
        "privacy_note": "档案只在本机处理；缺失项不被猜测，也不会作为能力事实写入简历。",
    }
