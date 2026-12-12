"""Read a conservative local autopilot policy. Defaults always preserve human control."""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_POLICY = ROOT / "config" / "autopilot_policy.yaml"


def load_policy(path: str | Path | None = None) -> dict[str, Any]:
    policy_path = Path(path or DEFAULT_POLICY)
    policy = yaml.safe_load(policy_path.read_text(encoding="utf-8")) or {}
    policy.setdefault("auto_submit", False)
    policy.setdefault("dry_run", True)
    policy.setdefault("auto_apply_grades", [])
    policy.setdefault("daily_limit", 0)
    policy.setdefault("company_blacklist", [])
    policy.setdefault("job_blacklist", [])
    policy.setdefault("resume_policy", "recommended")
    return policy


def _contains_any(haystack: str, values: list[Any]) -> bool:
    lowered = haystack.lower()
    return any(str(value).lower() in lowered for value in values if str(value).strip())


def _degree_rank(value: str) -> int:
    if "博士" in value:
        return 3
    if "硕士" in value:
        return 2
    if "本科" in value or "学士" in value:
        return 1
    return 0


def evaluate_job_policy(
    job: dict[str, Any], direction: str, grade: str, policy: dict[str, Any], profile: dict[str, Any] | None = None,
    applied_today: int = 0,
) -> tuple[bool, str]:
    """Evaluate every local policy gate before the separate submit-authorization gate."""
    if job.get("company") in policy.get("company_blacklist", []):
        return False, "company_blacklist"
    title = str(job.get("job_title", ""))
    if any(word.lower() in title.lower() for word in policy.get("job_blacklist", [])):
        return False, "job_blacklist"
    target_cities = policy.get("target_cities", [])
    if target_cities and not _contains_any(str(job.get("city", "")), target_cities):
        return False, "city_not_targeted"
    target_directions = policy.get("target_directions", [])
    if target_directions and not (_contains_any(direction, target_directions) or _contains_any(" ".join(map(str, target_directions)), [direction])):
        # Agent/Agent应用 and FDE/FDE相邻 are direction families, not a strict display-label equality.
        canonical = {"agent应用": "agent", "fde相邻": "fde", "ai测试/评测": "ai测试/评测"}
        if canonical.get(direction.lower(), direction.lower()) not in {str(item).lower() for item in target_directions}:
            return False, "direction_not_targeted"
    year = policy.get("graduation_year")
    cycle = str(job.get("cycle", ""))
    cycle_year = re.search(r"20\d{2}", cycle)
    if year and cycle_year and cycle_year.group(0) != str(year):
        return False, "graduation_year_not_eligible"
    if profile:
        education = profile.get("education") or []
        education_year = education[0].get("graduation_year") if education and isinstance(education[0], dict) else ""
        profile_year = str(profile.get("graduation_year") or education_year or "")
        if year and profile_year and profile_year != str(year):
            return False, "graduation_year_mismatch"
        degrees = [str(item.get("degree", "")) for item in profile.get("education", []) if isinstance(item, dict)]
        profile_rank = max((_degree_rank(value) for value in degrees), default=0)
        required_rank = _degree_rank(str(job.get("degree_requirement", "")))
        if required_rank and profile_rank and profile_rank < required_rank:
            return False, "degree_not_eligible"
    limit = int(policy.get("daily_limit", 0) or 0)
    if limit and applied_today >= limit:
        return False, "daily_limit_reached"
    if grade not in set(policy.get("auto_apply_grades", [])):
        return False, "grade_not_authorized"
    return True, "eligible"


def eligible_for_autopilot(
    job: dict[str, Any], grade: str, policy: dict[str, Any], direction: str = "", profile: dict[str, Any] | None = None,
    applied_today: int = 0,
) -> tuple[bool, str]:
    eligible, reason = evaluate_job_policy(job, direction, grade, policy, profile, applied_today)
    if not eligible:
        return False, reason
    if not policy.get("auto_submit", False):
        return False, "auto_submit_disabled"
    if policy.get("dry_run", True):
        return False, "dry_run_enabled"
    return True, "authorized"
