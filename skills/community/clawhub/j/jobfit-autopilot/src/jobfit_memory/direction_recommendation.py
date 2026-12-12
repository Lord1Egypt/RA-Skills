"""Market-pool career direction recommendation based on deterministic candidate evidence."""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any

from .analysis_service import analyze_candidate_and_resume


BUCKETS = {
    "agent": "Agent",
    "ai_application": "AI应用",
    "llm_application": "AI应用",
    "ai_solution": "AI解决方案",
    "fde": "FDE",
    "ai_test_eval": "AI测试/评测",
}


def _bucket(job_result: dict[str, Any]) -> str:
    direction_id = job_result["job_analysis"]["job_direction"]["id"]
    return BUCKETS.get(direction_id, "其他")


def recommend_career_directions(profile: dict[str, Any], jobs: list[dict[str, Any]]) -> dict[str, Any]:
    """Analyze a pool without calling the explanation model or persisting each transient score."""
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    gap_counts: dict[str, Counter[str]] = defaultdict(Counter)
    for job in jobs:
        if not job.get("jd_text"):
            continue
        result = analyze_candidate_and_resume(job, profile, "A")
        bucket = _bucket(result)
        groups[bucket].append(result)
        for gap in result["candidate_match"]["gaps"]:
            gap_counts[bucket][gap.split("：", 1)[0]] += 1
    directions = []
    for label in ("AI应用", "Agent", "AI解决方案", "FDE", "AI测试/评测", "其他"):
        entries = groups.get(label, [])
        if not entries:
            directions.append({"direction": label, "job_count": 0, "degree_eligible_count": 0,
                               "average_candidate_fit": None, "recommended_priority": "暂无样本", "common_gaps": []})
            continue
        average_fit = round(sum(item["candidate_match"]["candidate_job_fit_score"] for item in entries) / len(entries), 1)
        # “本科可投” is an eligibility fact, not a job-priority grade.  A C job
        # may still be degree-eligible, while a master-only S job is not.
        def degree_eligible(item: dict[str, Any]) -> bool:
            records = [record for record in item["candidate_match"]["matched_requirements"] + item["candidate_match"]["partial_matches"]
                       if str(record.get("requirement", "")).startswith("学历：")]
            return not records or any(record.get("status") == "matched" for record in records)
        eligible = sum(degree_eligible(item) for item in entries)
        priority = "优先" if average_fit >= 65 and eligible else "可探索" if average_fit >= 45 else "低优先级"
        directions.append({"direction": label, "job_count": len(entries), "degree_eligible_count": eligible,
                           "average_candidate_fit": average_fit, "recommended_priority": priority,
                           "common_gaps": [name for name, _ in gap_counts[label].most_common(3)]})
    ranked = sorted((item for item in directions if item["job_count"]), key=lambda item: (-item["average_candidate_fit"], -item["job_count"]))
    return {"discovered_job_count": sum(item["job_count"] for item in directions), "directions": directions,
            "recommended_order": [item["direction"] for item in ranked],
            "method_note": "方向建议由现有确定性 Candidate Fit 与岗位优先级聚合得出，不使用 LLM 改分。"}
