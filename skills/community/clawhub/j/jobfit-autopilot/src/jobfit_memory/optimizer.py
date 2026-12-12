"""Conservative resume suggestions generated solely from verified profile evidence."""

from __future__ import annotations

from typing import Any


def generate_optimization_advice(
    structured_job: dict[str, Any], candidate_match: dict[str, Any], resume_match: dict[str, Any], resume: dict[str, Any],
) -> list[dict[str, str]]:
    advice: list[dict[str, str]] = []
    resume_text = " ".join(str(value) for value in resume.values()).lower()
    if structured_job["job_direction"]["id"] == "agent" and "工具调用" not in resume_text and "工作流" not in resume_text:
        agent_evidence = []
        for record in candidate_match["matched_requirements"]:
            if "Agent" in record["requirement"] or record["requirement"] in {"工具调用", "编排"}:
                agent_evidence.extend(record["evidence"])
        if agent_evidence:
            evidence = "；".join(dict.fromkeys(agent_evidence))
            advice.append({
                "type": "emphasize", "target": "Agent 项目的工具调用 / 工作流实现", "original": "当前简历只笼统提及 Agent 项目",
                "suggestion": f"在已有 Agent 项目中具体补充：{evidence}。",
                "reason": "岗位明确要求 Agent 核心能力，已有项目证据需要被具体表达。",
                "jd_requirement": "Agent、工具调用、工作流编排", "evidence_from_profile": evidence,
            })
    for record in resume_match["underrepresented_strengths"]:
        evidence = "；".join(record["evidence"])
        advice.append({
            "type": "emphasize", "target": record["requirement"], "original": "当前简历未清晰呈现该已有证据",
            "suggestion": f"在对应项目或技能栏补充并具体说明：{evidence}。",
            "reason": "该能力已经有 Profile 证据，但尚未被当前简历用于回应岗位要求。",
            "jd_requirement": record["requirement"], "evidence_from_profile": evidence,
        })
    for record in candidate_match["partial_matches"]:
        evidence = "；".join(record["evidence"])
        advice.append({
            "type": "keep", "target": record["requirement"], "original": "",
            "suggestion": f"如实保留为当前水平（{evidence}）；不要改写为“熟练”或“精通”。",
            "reason": "这是部分匹配，优化简历不能提高真实能力等级。",
            "jd_requirement": record["requirement"], "evidence_from_profile": evidence,
        })
    for record in resume_match["overemphasized_content"]:
        advice.append({
            "type": "weaken", "target": record["requirement"], "original": record["original"],
            "suggestion": "删除夸大等级，或改为与 Profile 一致的事实性表述。",
            "reason": "当前表述超过了 Profile 可证实的水平。",
            "jd_requirement": record["requirement"], "evidence_from_profile": "；".join(record["evidence"]),
        })
    relevant_projects = [item for item in resume.get("projects", []) if isinstance(item, dict)]
    if relevant_projects and resume_match["underrepresented_strengths"]:
        first = relevant_projects[0]
        first_name = str(first.get("name", "首个项目"))
        advice.append({
            "type": "reorder", "target": "项目经历顺序", "original": first_name,
            "suggestion": "将包含上述岗位相关真实证据的项目移动到项目经历首位。",
            "reason": "先呈现与 JD 最相关的已有项目，提升可读性而不改变事实。",
            "jd_requirement": structured_job["job_direction"]["label"], "evidence_from_profile": "Profile 中已验证的项目事实",
        })
    return advice
