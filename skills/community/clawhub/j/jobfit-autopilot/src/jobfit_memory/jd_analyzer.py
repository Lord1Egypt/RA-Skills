"""Deterministic, local-first JD extraction for the first project phase."""

from __future__ import annotations

import re
from typing import Any

from .job_priority import score_job_priority

COMMON_SKILLS = [
    "Python", "Java", "C++", "Shell", "SQL", "Linux", "Docker", "k8s", "Kubernetes",
    "pytest", "CI/CD", "RAG", "LangChain", "Agent", "智能体", "AI Coding", "大模型",
    "LLM", "Prompt", "测试", "自动化", "交付", "解决方案", "客户", "数据分析",
]


def _clean_item(value: str) -> str:
    return re.sub(r"^\s*\d+[、.]\s*", "", value).strip(" ；;。")


def _unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if value))


def _numbered_items(text: str) -> list[str]:
    compact = re.sub(r"\s+", " ", text).strip()
    pieces = re.split(r"(?=\d+[、.])", compact)
    return [_clean_item(piece) for piece in pieces if _clean_item(piece)]


def _split_responsibilities_and_requirements(jd_text: str) -> tuple[list[str], list[str]]:
    items = _numbered_items(jd_text)
    requirement_start = next(
        (index for index, item in enumerate(items)
         if re.match(r"(?:(?:20\d{2}届)?(?:本科|硕士|博士|学历|专业)|熟悉|熟练|了解|掌握|具备|有|能)", item)),
        len(items),
    )
    return items[:requirement_start], items[requirement_start:]


def _extract_skills(text: str, priority: dict[str, Any]) -> list[str]:
    lower = text.lower()
    conventional = [skill for skill in COMMON_SKILLS if skill.lower() in lower]
    return _unique(priority["strong_hits"] + priority["medium_hits"] + conventional)


def analyze_job(job: dict[str, str]) -> dict[str, Any]:
    """Create the phase-one structured job analysis without cloud calls."""
    required_fields = ("company", "job_title", "city", "jd_text")
    missing = [field for field in required_fields if not job.get(field, "").strip()]
    if missing:
        raise ValueError(f"Missing required job fields: {', '.join(missing)}")
    jd_text = job["jd_text"].strip()
    priority = score_job_priority(
        title=job["job_title"].strip(), jd_text=jd_text, location=job["city"].strip(),
        degree_requirement=job.get("degree_requirement", ""), cycle=job.get("cycle", ""),
    )
    responsibilities, requirements = _split_responsibilities_and_requirements(jd_text)
    nice_to_have = [item for item in requirements if "优先" in item or "加分" in item]
    must_have = [item for item in requirements if item not in nice_to_have]
    return {
        "job": {
            "company": job["company"].strip(), "job_title": job["job_title"].strip(),
            "city": job["city"].strip(), "degree_requirement": priority["normalized"]["degree_requirement"],
            "cycle": priority["normalized"]["cycle"],
        },
        "responsibilities": responsibilities,
        "must_have": must_have,
        "nice_to_have": nice_to_have,
        "core_skills": _extract_skills(jd_text, priority),
        "job_direction": {"id": priority["direction_id"], "label": priority["direction"]},
        "job_priority": priority,
        "scope_note": "job_priority 是复用的岗位侧优先级，尚不是 Candidate Job Fit 或 Resume Presentation Fit。",
    }
