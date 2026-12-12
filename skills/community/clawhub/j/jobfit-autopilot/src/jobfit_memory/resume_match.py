"""Resume Presentation Fit: measures evidence visibility, never candidate capability."""

from __future__ import annotations

import json
from typing import Any

from .candidate_match import aliases_for


def _flatten(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [item for value_item in value for item in _flatten(value_item)]
    if isinstance(value, dict):
        return [item for value_item in value.values() for item in _flatten(value_item)]
    return []


def resume_text(resume: dict[str, Any]) -> str:
    return " ".join(_flatten(resume)).lower()


def _is_presented(record: dict[str, Any], text: str) -> bool:
    aliases = aliases_for(record["requirement"])
    if any(alias in text for alias in aliases):
        return True
    return any(evidence.split(": ", 1)[-1].lower() in text for evidence in record["evidence"] if evidence)


def _claim_text(resume: dict[str, Any], requirement: str) -> str:
    aliases = aliases_for(requirement)
    for item in resume.get("skills", []):
        item_text = json.dumps(item, ensure_ascii=False) if isinstance(item, dict) else str(item)
        if any(alias in item_text.lower() for alias in aliases):
            return item_text
    return ""


def _score_resume(candidate_match: dict[str, Any], resume: dict[str, Any]) -> dict[str, Any]:
    text = resume_text(resume)
    relevant = candidate_match["matched_requirements"] + candidate_match["partial_matches"]
    values = {"matched": 1.0, "partial_match": 0.55}
    presented, underrepresented = [], []
    supported_weight = 0.0
    presented_weight = 0.0
    for record in relevant:
        weight = values[record["status"]]
        supported_weight += weight
        target = presented if _is_presented(record, text) else underrepresented
        target.append(record)
        if target is presented:
            presented_weight += weight
    overemphasized = []
    for record in candidate_match["partial_matches"] + candidate_match["unverified_requirements"] + candidate_match["missing_requirements"]:
        claim = _claim_text(resume, record["requirement"])
        if claim and any(word in claim.lower() for word in ("熟练", "精通", "专家", "主导")):
            overemphasized.append({"requirement": record["requirement"], "original": claim, "evidence": record["evidence"]})
    score = round(100 * presented_weight / max(supported_weight, 1))
    score = max(0, score - min(30, len(overemphasized) * 12))
    return {
        "score": score,
        "well_presented": presented,
        "underrepresented_strengths": underrepresented,
        "overemphasized_content": overemphasized,
    }


def evaluate_resume_presentation(
    profile: dict[str, Any], candidate_match: dict[str, Any], current_resume: dict[str, Any], current_version: str,
) -> dict[str, Any]:
    if current_version not in {"A", "B"}:
        raise ValueError("current_version must be A or B")
    current = _score_resume(candidate_match, current_resume)
    alternatives: dict[str, int] = {current_version: current["score"]}
    for version, resume in profile.get("resumes", {}).items():
        if version in {"A", "B"} and version != current_version:
            alternatives[version] = _score_resume(candidate_match, resume)["score"]
    recommended = max(alternatives, key=lambda version: (alternatives[version], version == current_version))
    unrepresented = current["underrepresented_strengths"]
    # A range communicates uncertainty and is capped: wording cannot promise a
    # perfect presentation score merely because existing evidence was reorganized.
    max_improvement = min(100, current["score"] + min(30, 10 * len(unrepresented)))
    lower = min(max_improvement, current["score"] + (8 if unrepresented else 0))
    return {
        "resume_fit_score": current["score"],
        "recommended_resume": recommended,
        "resume_scores_by_version": alternatives,
        "well_presented": current["well_presented"],
        "underrepresented_strengths": unrepresented,
        "overemphasized_content": current["overemphasized_content"],
        "missing_evidence_in_resume": unrepresented,
        "resume_optimization_potential": {
            "current_score": current["score"], "reasonable_after_range": [lower, max_improvement],
            "basis": "只重新组织已在 Candidate Profile 中存在、但当前简历未呈现的证据。",
        },
    }
