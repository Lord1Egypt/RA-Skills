"""产物对比模块 - 比较实际产出与预置参考产物。"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class CompareReport:
    topic_count_match: bool = True
    decision_count_match: bool = True
    action_count_match: bool = True
    summary_length_match: bool = True
    differences: List[str] = field(default_factory=list)
    reasons: List[str] = field(default_factory=list)


def _load_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _count_from_json(data: dict) -> dict:
    return {
        "topics": len(data.get("topics", [])),
        "decisions": len(data.get("decisions", [])),
        "action_items": len(data.get("action_items", [])),
        "summary_len": len(data.get("summary", "")),
    }


def _count_from_md(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    return {
        "topics": content.count("## 议题"),
        "decisions": content.count("- ") if "## 决议" in content else 0,
        "action_items": content.count("- ") if "## 待办" in content else 0,
        "summary_len": len(content),
    }


def compare(actual_path: str, expected_path: str) -> CompareReport:
    report = CompareReport()

    try:
        if actual_path.endswith(".json"):
            actual = _count_from_json(_load_json(actual_path))
        else:
            actual = _count_from_md(actual_path)

        if expected_path.endswith(".json"):
            expected = _count_from_json(_load_json(expected_path))
        else:
            expected = _count_from_md(expected_path)
    except Exception as exc:
        report.differences.append(f"Failed to load: {exc}")
        return report

    report.topic_count_match = actual["topics"] == expected["topics"]
    report.decision_count_match = actual["decisions"] == expected["decisions"]
    report.action_count_match = actual["action_items"] == expected["action_items"]
    report.summary_length_match = abs(actual["summary_len"] - expected["summary_len"]) < max(expected["summary_len"] * 0.5, 50)

    if not report.topic_count_match:
        report.differences.append(f"议题数: actual={actual['topics']} vs expected={expected['topics']}")
        report.reasons.append("可能与模型版本/后端有关")
    if not report.decision_count_match:
        report.differences.append(f"决议数: actual={actual['decisions']} vs expected={expected['decisions']}")
        report.reasons.append("可能与模型版本/后端有关")
    if not report.action_count_match:
        report.differences.append(f"待办数: actual={actual['action_items']} vs expected={expected['action_items']}")
        report.reasons.append("可能与模型版本/后端有关")
    if not report.summary_length_match:
        report.differences.append(f"摘要长度差异较大: actual={actual['summary_len']} vs expected={expected['summary_len']}")

    return report


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("Usage: python compare_output.py <actual> <expected>")
        sys.exit(1)
    r = compare(sys.argv[1], sys.argv[2])
    print(f"Topic match: {r.topic_count_match}")
    print(f"Decision match: {r.decision_count_match}")
    print(f"Action match: {r.action_count_match}")
    print(f"Summary match: {r.summary_length_match}")
    if r.differences:
        print(f"Differences: {r.differences}")