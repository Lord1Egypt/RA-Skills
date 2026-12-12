"""Candidate Job Fit: deterministic evidence matching, independent of resumes."""

from __future__ import annotations

import re
from typing import Any

ALIASES: dict[str, tuple[str, ...]] = {
    "Python": ("python",), "Shell": ("shell", "bash"), "Linux": ("linux",),
    "Docker": ("docker",), "k8s": ("k8s", "kubernetes"), "pytest": ("pytest",),
    "RAG": ("rag", "检索增强", "向量检索", "知识库"),
    "LangChain": ("langchain", "langgraph"), "Agent": ("agent", "智能体", "工具调用", "function call", "工作流"),
    "智能体": ("agent", "智能体", "工具调用", "function call", "工作流"),
    "AI Coding": ("ai coding", "代码生成", "编码助手"), "大模型": ("大模型", "llm"),
    "LLM": ("llm", "大模型"), "Prompt": ("prompt", "提示词"),
    "测试": ("测试", "评测", "pytest"), "自动化": ("自动化", "工作流"),
    "交付": ("交付", "落地", "部署"), "解决方案": ("解决方案", "方案设计"),
    "客户": ("客户", "需求调研", "技术支持"), "数据分析": ("数据分析", "指标", "评测"),
    "编排": ("编排", "工作流", "workflow"),
}
DEGREE_RANK = {"本科": 1, "学士": 1, "硕士": 2, "硕士研究生": 2, "博士": 3}


def aliases_for(requirement: str) -> tuple[str, ...]:
    for key, aliases in ALIASES.items():
        if key.lower() in requirement.lower():
            return aliases
    return (requirement.lower(),)


def _records(profile: dict[str, Any]) -> list[dict[str, str]]:
    records: list[dict[str, str]] = []
    for skill in profile.get("skills", []):
        records.append({"source": "skills", "text": str(skill)})
    programming = profile.get("programming", {})
    level = str(programming.get("level", ""))
    for language in programming.get("languages", []):
        records.append({"source": "programming", "text": f"{language}：{level}"})
    for capability in profile.get("ai_capabilities", []):
        records.append({"source": "ai_capabilities", "text": str(capability)})
    for project in profile.get("projects", []):
        name = str(project.get("name", "匿名项目"))
        for fact in project.get("facts", []):
            records.append({"source": f"project:{name}", "text": str(fact)})
    return records


def _declared_gap(profile: dict[str, Any], aliases: tuple[str, ...]) -> str | None:
    for gap in profile.get("declared_gaps", []):
        if any(alias in str(gap).lower() for alias in aliases):
            return str(gap)
    return None


def _matches(text: str, aliases: tuple[str, ...]) -> bool:
    lowered = text.lower()
    return any(alias.lower() in lowered for alias in aliases)


def _assessment(requirement: str, profile: dict[str, Any]) -> dict[str, Any]:
    aliases = aliases_for(requirement)
    declared_gap = _declared_gap(profile, aliases)
    if declared_gap:
        return {"requirement": requirement, "status": "explicitly_missing", "evidence": [declared_gap]}
    evidence = [record for record in _records(profile) if _matches(record["text"], aliases)]
    if not evidence:
        return {"requirement": requirement, "status": "no_evidence", "evidence": []}
    texts = [f"{item['source']}: {item['text']}" for item in evidence]
    combined = " ".join(item["text"] for item in evidence).lower()
    programming_level = str(profile.get("programming", {}).get("level", "")).lower()
    basic_signal = any(token in combined or token in programming_level for token in ("基础", "入门", "了解", "课程"))
    direct_project = any(item["source"].startswith("project:") for item in evidence)
    if requirement == "Python" and basic_signal:
        status = "partial_match"
    elif basic_signal and not direct_project:
        status = "partial_match"
    elif requirement in {"Agent", "智能体"} and not direct_project and "基础" in combined:
        status = "partial_match"
    else:
        status = "matched"
    return {"requirement": requirement, "status": status, "evidence": texts}


def _degree_assessment(profile: dict[str, Any], degree_requirement: str) -> dict[str, Any] | None:
    if degree_requirement == "不限":
        return None
    required = 3 if degree_requirement == "仅博士" else 2 if "硕士" in degree_requirement else 1
    degrees = [str(item.get("degree", "")) for item in profile.get("education", [])]
    rank = max((DEGREE_RANK.get(degree, 0) for degree in degrees), default=0)
    if rank >= required:
        return {"requirement": f"学历：{degree_requirement}", "status": "matched", "evidence": [f"education: {', '.join(degrees)}"]}
    if degrees:
        return {"requirement": f"学历：{degree_requirement}", "status": "partial_match", "evidence": [f"education: {', '.join(degrees)}"]}
    return {"requirement": f"学历：{degree_requirement}", "status": "no_evidence", "evidence": []}


def evaluate_candidate_job_fit(structured_job: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    """Score only facts in the profile. Resume text is intentionally never read."""
    technical = [_assessment(requirement, profile) for requirement in structured_job.get("core_skills", [])]
    degree = _degree_assessment(profile, structured_job["job"]["degree_requirement"])
    all_requirements = technical + ([degree] if degree else [])
    matched = [item for item in all_requirements if item["status"] == "matched"]
    partial = [item for item in all_requirements if item["status"] == "partial_match"]
    explicitly_missing = [item for item in all_requirements if item["status"] == "explicitly_missing"]
    unverified = [item for item in all_requirements if item["status"] == "no_evidence"]
    weights = {"matched": 1.0, "partial_match": 0.55, "explicitly_missing": 0.0, "no_evidence": 0.0}
    technical_score = sum(weights[item["status"]] for item in technical) / max(len(technical), 1)
    degree_score = 1.0 if degree is None else weights[degree["status"]]
    target_directions = " ".join(profile.get("target_directions", [])).lower()
    direction_label = structured_job["job_direction"]["label"].lower()
    negative_direction = structured_job["job_priority"]["priority"] == "D"
    direction_score = 0.0 if negative_direction else (1.0 if direction_label in target_directions else 0.4 if any(
        token in target_directions for token in ("ai应用", "agent", "大模型", "解决方案", "测试")
    ) else 0.0)
    project_bonus = 0.0 if negative_direction else (1.0 if any(
        any("project:" in value for value in item["evidence"]) for item in matched
    ) else 0.0)
    score = round(min(100, technical_score * 70 + degree_score * 15 + direction_score * 10 + project_bonus * 5))
    strengths = [f"{item['requirement']}：{item['evidence'][0]}" for item in matched]
    gaps = [f"{item['requirement']}：仅有部分证据（{'; '.join(item['evidence'])}）" for item in partial]
    gaps += [f"{item['requirement']}：暂无证据，需后续补充或核实" for item in unverified]
    gaps += [f"{item['requirement']}：已明确缺失（{'; '.join(item['evidence'])}）" for item in explicitly_missing]
    risks = [f"{item['requirement']} 的要求高于当前可证实水平" for item in partial + explicitly_missing]
    if unverified:
        risks.append("部分要求在 Profile 中没有证据；这不等于不会，但不能在匹配分中当作已具备。")
    if negative_direction:
        risks.append("岗位被职业路线规则识别为不主动投递方向；通用 AI/Python 关键词不应掩盖方向错配。")
    return {
        "candidate_job_fit_score": score,
        "matched_requirements": matched,
        "partial_matches": partial,
        "missing_requirements": explicitly_missing,
        "unverified_requirements": unverified,
        "strengths": strengths,
        "gaps": gaps,
        "risks": risks,
    }
