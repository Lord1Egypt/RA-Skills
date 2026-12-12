"""Fact-bounded structured/Markdown resume tailoring; never synthesizes credentials."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .candidate_match import aliases_for
from .resume_match import resume_text


def _matches_requirement(value: Any, requirement: str) -> bool:
    text = str(value).lower()
    return any(alias.lower() in text for alias in aliases_for(requirement))


def _profile_project_map(profile: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(project.get("name", "")): project for project in profile.get("projects", []) if isinstance(project, dict)}


def _rank_projects(resume: dict[str, Any], profile: dict[str, Any], requirements: list[str]) -> list[dict[str, Any]]:
    profile_projects = _profile_project_map(profile)
    ranked = []
    for index, project in enumerate(resume.get("projects", [])):
        if not isinstance(project, dict):
            continue
        project_copy = deepcopy(project)
        profile_source = profile_projects.get(str(project_copy.get("name", "")), {})
        facts = project_copy.get("facts", []) + profile_source.get("facts", [])
        score = sum(_matches_requirement(" ".join(map(str, facts)), requirement) for requirement in requirements)
        ranked.append((score, -index, project_copy))
    return [item[2] for item in sorted(ranked, reverse=True, key=lambda item: (item[0], item[1]))]


def _markdown(resume: dict[str, Any]) -> str:
    lines = ["# 岗位定制简历（结构化草稿）", "", "## 个人总结", str(resume.get("summary", "")), "", "## 技能"]
    for skill in resume.get("skills", []):
        if isinstance(skill, dict):
            lines.append(f"- {skill.get('name', '')}：{skill.get('level', '')}")
        else:
            lines.append(f"- {skill}")
    lines += ["", "## 项目经历"]
    for project in resume.get("projects", []):
        if not isinstance(project, dict):
            continue
        lines += [f"### {project.get('name', '匿名项目')}"]
        lines.extend(f"- {fact}" for fact in project.get("facts", []))
    return "\n".join(lines).strip() + "\n"


def tailor_resume(
    profile: dict[str, Any], resume_version: str, structured_job: dict[str, Any], optimization_advice: list[dict[str, Any]],
) -> dict[str, Any]:
    if resume_version not in profile.get("resumes", {}):
        raise ValueError(f"Profile does not contain resume version {resume_version}")
    original = deepcopy(profile["resumes"][resume_version])
    requirements = list(structured_job.get("core_skills", []))
    tailored = deepcopy(original)
    tailored["projects"] = _rank_projects(original, profile, requirements)
    patches: list[dict[str, str]] = []
    if tailored["projects"] != original.get("projects", []):
        patches.append({
            "type": "reorder", "target": "projects", "original": ", ".join(str(item.get("name", "")) for item in original.get("projects", []) if isinstance(item, dict)),
            "suggestion": ", ".join(str(item.get("name", "")) for item in tailored["projects"]),
            "reason": "按已验证项目与 JD 核心能力的关联度重新排序。",
            "jd_evidence": "、".join(requirements), "profile_evidence": "仅重排当前简历与 Candidate Profile 已有项目。",
        })
    for advice in optimization_advice:
        if advice.get("type") not in {"emphasize", "weaken", "rewrite", "keep"}:
            continue
        patches.append({
            "type": str(advice["type"]), "target": str(advice.get("target", "")), "original": str(advice.get("original", "")),
            "suggestion": str(advice.get("suggestion", "")), "reason": str(advice.get("reason", "")),
            "jd_evidence": str(advice.get("jd_requirement", "")), "profile_evidence": str(advice.get("evidence_from_profile", "")),
        })
    return {
        "resume_version": resume_version,
        "original_resume": original,
        "tailored_resume": tailored,
        "markdown": _markdown(tailored),
        "resume_patch": patches,
        "safety_note": "该产物仅重排或解释 Profile 中已有事实；它不会新增技能、经历、能力等级或数据。",
    }


def compare_resume_versions(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    before_candidate = before["candidate_match"]["candidate_job_fit_score"]
    after_candidate = after["candidate_match"]["candidate_job_fit_score"]
    return {
        "candidate_fit_before_after": [before_candidate, after_candidate],
        "resume_fit_before_after": [before["resume_match"]["resume_fit_score"], after["resume_match"]["resume_fit_score"]],
        "candidate_fit_change": after_candidate - before_candidate,
        "resume_fit_change": after["resume_match"]["resume_fit_score"] - before["resume_match"]["resume_fit_score"],
        "invariant_ok": before_candidate == after_candidate,
        "note": "仅修改简历呈现时 Candidate Fit 必须不变；否则说明候选能力输入或计算路径被改变。",
    }
