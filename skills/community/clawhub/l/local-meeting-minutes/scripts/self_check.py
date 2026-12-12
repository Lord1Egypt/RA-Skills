"""证据物校验脚本 - 解析 SELF_CHECK.md → 校验证据物存在性。"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from typing import List


@dataclass
class SelfCheckReport:
    total: int = 0
    passed: int = 0
    failed: int = 0
    results: List[dict] = field(default_factory=list)


def _parse_self_check_md(path: str) -> List[dict]:
    items = []
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    for line in lines:
        if line.startswith("|") and not line.startswith("| 评分") and not line.startswith("|---"):
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 5:
                items.append({
                    "item": parts[1],
                    "weight": parts[2],
                    "evidence": parts[3],
                    "conclusion": parts[4],
                    "note": parts[5] if len(parts) > 5 else "",
                })
    return items


def _check_evidence(evidence_path: str) -> bool:
    paths = [p.strip() for p in evidence_path.split("+")]
    for p in paths:
        p = p.strip()
        if not p:
            continue
        if not os.path.exists(p):
            if os.path.exists(os.path.join(os.path.dirname(__file__), "..", p)):
                continue
            return False
    return True


def main(self_check_md: str = "SELF_CHECK.md", output_report: str = "reports/self_check_report.md") -> SelfCheckReport:
    report = SelfCheckReport()

    if not os.path.exists(self_check_md):
        print(f"ERROR: {self_check_md} not found")
        return report

    items = _parse_self_check_md(self_check_md)
    report.total = len(items)

    for item in items:
        evidence = item["evidence"]
        exists = _check_evidence(evidence)
        status = "通过" if exists else "未通过"
        if exists:
            report.passed += 1
        else:
            report.failed += 1
        report.results.append({
            "item": item["item"],
            "weight": item["weight"],
            "evidence": evidence,
            "status": status,
            "exists": exists,
        })
        print(f"  [{status}] {item['item']} → {evidence}")

    os.makedirs(os.path.dirname(output_report), exist_ok=True)
    lines = [
        "# 评分自检校验报告",
        "",
        f"**总项数**: {report.total}",
        f"**通过**: {report.passed}",
        f"**未通过**: {report.failed}",
        f"**通过率**: {report.passed/report.total*100:.1f}%" if report.total > 0 else "**通过率**: N/A",
        "",
        "## 详细结果",
        "",
        "| 评分项 | 权重 | 证据物 | 状态 |",
        "|--------|------|--------|------|",
    ]
    for r in report.results:
        lines.append(f"| {r['item']} | {r['weight']} | {r['evidence']} | {r['status']} |")

    with open(output_report, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"\nReport saved to {output_report}")
    print(f"Passed: {report.passed}/{report.total}")
    return report


if __name__ == "__main__":
    main()