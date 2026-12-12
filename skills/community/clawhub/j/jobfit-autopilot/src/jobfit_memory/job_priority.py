"""Reusable job-side priority engine, refactored from apply-workflow/score_job.py.

The result ranks a JD against the existing career-route rules.  It deliberately
does not inspect a candidate profile and must not be presented as a human-job
fit score.
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any

import yaml

RULES_PATH = Path(__file__).parent / "rules" / "matching_rules.yaml"
CYCLE_KEYWORDS = [
    (r"2027\s*届.*(正式|校招|秋招)", "2027届正式校招"),
    (r"2027\s*届", "2027届正式校招"),
    (r"提前批", "2027届提前批"),
    (r"实习.*转正|转正.*实习|可转正", "2027届实习转正"),
    (r"实习", "实习"),
    (r"社招|社会招聘", "社招"),
    (r"不限", "不限"),
]
DEGREE_KEYWORDS = [
    (r"本科及以上|本科以上|本科或以上", "本科及以上"),
    (r"本科", "本科"),
    (r"不限学历|学历不限", "不限"),
    (r"硕士及以上|硕士以上", "硕士及以上"),
    (r"硕士", "硕士"),
    (r"博士", "仅博士"),
]
CITY_KEYWORDS = ["北京", "上海", "深圳", "杭州"]
TITLE_OVERRIDES = [
    (re.compile(r"FDE", re.IGNORECASE), "fde"),
    (re.compile(r"产品经理|产品运营"), "ai_product_tech"),
    (re.compile(r"评测|测试"), "ai_test_eval"),
]
P1_TITLE_HINTS = re.compile(r"Agent|智能体|Harness|应用|Workflow|Coding", re.IGNORECASE)


def load_rules() -> dict[str, Any]:
    with RULES_PATH.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def match_first(text: str, keywords: list[tuple[str, str]]) -> str | None:
    return next((key for pattern, key in keywords if re.search(pattern, text)), None)


def extract_degree_requirement(jd_text: str) -> str:
    """Reuse the old batch scorer's 'widest valid lower bound wins' behaviour."""
    found = [key for pattern, key in DEGREE_KEYWORDS if re.search(pattern, jd_text[:1500])]
    for preferred in ("本科及以上", "本科", "不限", "硕士及以上", "硕士", "仅博士"):
        if preferred in found:
            return preferred
    return "不限"


def decide_dynamic_version(rules: dict[str, Any], title: str, jd_text: str) -> tuple[str, str]:
    ab = rules.get("dynamic_ab", {})
    haystack, title_lower = f"{title} {jd_text}".lower(), title.lower()
    a_hits = [key for key in ab.get("a_keywords", []) if key.lower() in haystack]
    b_hits = [key for key in ab.get("b_keywords", []) if key.lower() in haystack]
    title_a = [key for key in ab.get("a_keywords", []) if key.lower() in title_lower]
    title_b = [key for key in ab.get("b_keywords", []) if key.lower() in title_lower]
    if len(a_hits) != len(b_hits):
        version = "A" if len(a_hits) > len(b_hits) else "B"
        return version, f"JD 命中偏 A 信号 {len(a_hits)} 个、偏 B 信号 {len(b_hits)} 个 → {version}"
    version = "A" if len(title_a) >= len(title_b) else "B"
    if not title_a and not title_b and not a_hits:
        return version, "JD 与标题没有明显 A/B 信号，默认 A；建议人工复核"
    return version, f"JD 中 A/B 信号持平，按标题命中（A {len(title_a)} / B {len(title_b)}）判定 → {version}"


def score_direction(rules: dict[str, Any], title: str, jd_text: str) -> dict[str, Any]:
    haystack, title_lower = f"{title} {jd_text}", title.lower()
    best: tuple[int, dict[str, Any]] | None = None
    for direction in rules["directions"]:
        strong = [item for item in direction["strong"] if item.lower() in haystack.lower()]
        medium = [item for item in direction["medium"] if item.lower() in haystack.lower()]
        title_strong = [item for item in strong if item.lower() in title_lower]
        title_medium = [item for item in medium if item.lower() in title_lower]
        score = min(len(strong) * 4, 36) + min(len(medium) * 2, 14)
        score += min(len(title_strong) * 4, 12) + min(len(title_medium) * 2, 8)
        candidate = (min(score, 50), direction)
        if best is None or candidate[0] > best[0]:
            best = candidate
    assert best is not None
    raw_score, direction = best
    for pattern, direction_id in TITLE_OVERRIDES:
        if pattern.search(title):
            direction = next(item for item in rules["directions"] if item["id"] == direction_id)
            raw_score = max(raw_score, 30)
            break
    version, dynamic_reason = direction["resume_version"], ""
    if version == "dynamic":
        version, dynamic_reason = decide_dynamic_version(rules, title, jd_text)
    return {
        "id": direction["id"], "label": direction["label"], "raw_score": raw_score,
        "strong_hits": [item for item in direction["strong"] if item.lower() in haystack.lower()],
        "medium_hits": [item for item in direction["medium"] if item.lower() in haystack.lower()],
        "resume_version": version, "dynamic_reason": dynamic_reason,
    }


def detect_negative(rules: dict[str, Any], title: str, jd_text: str) -> tuple[str | None, str]:
    title_lower, jd_lower = title.lower(), jd_text.lower()
    title_has_p1_hint = bool(P1_TITLE_HINTS.search(title))
    for key, keywords in rules.get("negative_directions", {}).items():
        title_hits = [word for word in keywords if word.lower() in title_lower]
        if title_hits:
            return key, f"标题命中不主动投递方向 [{key}]：{', '.join(title_hits)}"
        jd_hits = [word for word in keywords if word.lower() in jd_lower]
        if len(jd_hits) >= 2 and not title_has_p1_hint:
            return key, f"JD 命中不主动投递方向 [{key}]：{', '.join(jd_hits[:3])}"
    return None, ""


def assign_priority(rules: dict[str, Any], direction_id: str, title: str, jd_text: str) -> tuple[str, float, str, str | None]:
    negative_key, negative_reason = detect_negative(rules, title, jd_text)
    if negative_key:
        return "D", rules["priority_factor"]["D"], negative_reason, negative_key
    for priority, directions in rules["priority"].items():
        if priority != "D" and direction_id in directions:
            return priority, rules["priority_factor"][priority], f"方向 [{direction_id}] 属于 {priority} 优先级", None
    return "P4", rules["priority_factor"]["P4"], "方向未配置优先级，按低优先级处理", None


def grade(total: float, priority: str, degree: str, negative_key: str | None) -> str:
    if negative_key or total < 50:
        return "D"
    if priority == "P1":
        result = "S" if total >= 80 else ("A" if total >= 65 else "B")
    elif priority == "P2":
        result = "A" if total >= 72 else ("B" if total >= 58 else "C")
    elif priority == "P3":
        result = "B" if total >= 62 else "C"
    else:
        result = "C" if total >= 60 else "D"
    if degree == "仅博士":
        return "D"
    if degree in {"硕士及以上", "硕士"}:
        order = ["S", "A", "B", "C", "D"]
        return order[min(order.index(result) + 1, len(order) - 1)]
    return result


def score_job_priority(title: str, jd_text: str, location: str, degree_requirement: str = "", cycle: str = "") -> dict[str, Any]:
    """Return job-side priority only; no candidate or resume data is consumed."""
    rules = load_rules()
    direction = score_direction(rules, title, jd_text)
    priority, factor, priority_reason, negative_key = assign_priority(rules, direction["id"], title, jd_text)
    direction_score = round(direction["raw_score"] * factor, 1)
    city_key = next((city for city in CITY_KEYWORDS if city in location), None)
    city_key = city_key or ("远程" if "远程" in location else "全国" if "全国" in location else "其他")
    degree_key = match_first(degree_requirement, DEGREE_KEYWORDS) or extract_degree_requirement(jd_text)
    cycle_key = match_first(cycle or jd_text, CYCLE_KEYWORDS) or "不限"
    city_score = rules["city"].get(city_key, rules["city"]["其他"])
    degree_score = rules["degree"].get(degree_key, rules["degree"]["不限"])
    cycle_score = rules["cycle"].get(cycle_key, rules["cycle"]["不限"])
    total = min(100, direction_score + city_score + degree_score + cycle_score)
    thresholds = rules["thresholds"]
    level = "高优先" if total >= thresholds["高优先"] else "可投" if total >= thresholds["可投"] else "低匹配" if total >= thresholds["低匹配"] else "建议放弃"
    return {
        "total": total, "level": level, "grade": grade(total, priority, degree_key, negative_key),
        "priority": priority, "priority_factor": factor, "priority_reason": priority_reason,
        "direction_id": direction["id"], "direction": direction["label"],
        "recommended_resume": direction["resume_version"],
        "resume_reason": direction["dynamic_reason"] or f"{direction['label']} 方向固定使用 {direction['resume_version']} 版",
        "strong_hits": direction["strong_hits"], "medium_hits": direction["medium_hits"],
        "breakdown": {"direction": direction_score, "city": city_score, "degree": degree_score, "cycle": cycle_score},
        "normalized": {"city": city_key, "degree_requirement": degree_key, "cycle": cycle_key},
    }
