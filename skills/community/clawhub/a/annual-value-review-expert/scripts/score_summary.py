#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""100 分年度总结质量评分算分器（只做算术、封顶与等级判断）。

用法示例：
    python scripts/score_summary.py --truth 21 --value 20 --contribution 17 --logic 13 --plan 12
    python scripts/score_summary.py --truth 20 --value 20 --contribution 17 --logic 13 --plan 12 --plan-as-result
    python scripts/score_summary.py --truth 21 --value 20 --contribution 17 --logic 13 --plan 12 --json

评分锚点与封顶规则见 references/evidence-and-scoring.md。
该工具不生成扣分原因，也不替代人工/模型核验。
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

DIMENSIONS = (
    ("truth", "成果真实性", 25),
    ("value", "业务价值", 25),
    ("contribution", "个人贡献", 20),
    ("logic", "逻辑表达", 15),
    ("plan", "未来规划", 15),
)

FLAG_LABELS = {
    "fabricated": "明确编造/材料证伪 (真实性<=5, 总分<=59)",
    "plan_as_result": "计划/预期当已完成成果 (真实性<=14, 总分<=79)",
    "team_as_individual": "核心团队成果写成个人独立/主导 (个人贡献<=8, 总分<=79)",
}


def grade_of(total: int) -> tuple[str, str, str]:
    """Return (grade, label, advice) for a final total."""
    if total >= 90:
        return "A", "优秀", "真实、有力、可信；可直接汇报/答辩，仅做事实性微调。"
    if total >= 80:
        return "B", "良好", "主线清楚、证据大体扎实；补齐标注的 1–2 个缺口即可定稿。"
    if total >= 70:
        return "C", "合格", "有真实成果，但价值/证据/结构有明显硬伤；需要一轮结构性修改。"
    if total >= 60:
        return "D", "待大修", "可信度、价值或规划不足；先补证据与重构价值链，再优化表达。"
    return "E", "不可用", "存在严重真实性、证据或表达问题；不建议直接提交，先处理红旗。"


def validate_scores(scores: dict[str, int]) -> list[str]:
    errors: list[str] = []
    for key, label, maximum in DIMENSIONS:
        value = scores[key]
        if isinstance(value, bool) or not isinstance(value, int):
            errors.append(f"{label} 必须是整数，当前为 {value!r}")
        elif value < 0 or value > maximum:
            errors.append(f"{label} 必须在 0–{maximum} 之间，当前为 {value}")
    return errors


def score_summary(
    scores: dict[str, int],
    fabricated: bool = False,
    plan_as_result: bool = False,
    team_as_individual: bool = False,
) -> dict[str, Any]:
    """Apply dimension caps and overall cap, then compute total and grade.

    When no cap is triggered, ``total == dimension_sum``. When a cap is triggered,
    ``total == min(dimension_sum, overall_cap)``; this can be lower than the
    dimension sum, and the output records both values explicitly.
    """
    errors = validate_scores(scores)
    if errors:
        raise ValueError("; ".join(errors))

    raw = {key: scores[key] for key, _, _ in DIMENSIONS}
    adjusted = dict(raw)
    flags: list[str] = []
    notes: list[str] = []
    overall_cap = 100

    def apply_dim_cap(dim: str, limit: int, flag: str, note: str) -> None:
        flags.append(flag)
        if adjusted[dim] > limit:
            notes.append(f"{flag}：{note}，由 {adjusted[dim]} 调整为 {limit}。")
            adjusted[dim] = limit
        else:
            notes.append(f"{flag}：{note}（原分 {adjusted[dim]} 未超过上限）。")

    if fabricated:
        apply_dim_cap("truth", 5, FLAG_LABELS["fabricated"].split(" ")[0], "成果真实性不高于 5")
        overall_cap = min(overall_cap, 59)
    if plan_as_result:
        apply_dim_cap("truth", 14, FLAG_LABELS["plan_as_result"].split(" ")[0], "成果真实性不高于 14")
        overall_cap = min(overall_cap, 79)
    if team_as_individual:
        apply_dim_cap("contribution", 8, FLAG_LABELS["team_as_individual"].split(" ")[0], "个人贡献不高于 8")
        overall_cap = min(overall_cap, 79)

    dimension_sum = sum(adjusted.values())
    total = min(dimension_sum, overall_cap)
    grade, grade_label, advice = grade_of(total)

    return {
        "raw": raw,
        "adjusted": adjusted,
        "dimension_sum": dimension_sum,
        "overall_cap": overall_cap,
        "total": total,
        "grade": grade,
        "grade_label": grade_label,
        "advice": advice,
        "flags": flags,
        "cap_notes": notes,
        "dimensions": [
            {
                "key": key,
                "label": label,
                "score": adjusted[key],
                "max": maximum,
            }
            for key, label, maximum in DIMENSIONS
        ],
    }


def render_text(result: dict[str, Any]) -> str:
    lines = ["年度总结质量评分（材料质量自检，不代表公司绩效结论）", ""]
    for dim in result["dimensions"]:
        lines.append(f"{dim['label']}：{dim['score']}/{dim['max']}")
    lines.append("")
    lines.append(f"维度合计：{result['dimension_sum']}/100")
    if result["flags"]:
        lines.append(f"适用封顶：{result['overall_cap']} 分")
    lines.append(f"最终总分：{result['total']}/100　等级：{result['grade']} {result['grade_label']}")
    lines.append(f"使用建议：{result['advice']}")
    if result["cap_notes"]:
        lines.append("")
        lines.append("封顶说明：")
        for note in result["cap_notes"]:
            lines.append(f"- {note}")
    if result["total"] != result["dimension_sum"]:
        lines.append(f"- 最终总分 = min(维度合计 {result['dimension_sum']}, 封顶线 {result['overall_cap']}) = {result['total']}。")
    lines.append("")
    lines.append("提醒：请另行写出每个失分维度的扣分原因与前三项修改动作；本工具不生成理由。")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="年度总结质量评分算分器：五维合计 100 分；支持红旗封顶。"
    )
    parser.add_argument("--truth", type=int, required=True, help="成果真实性 0–25")
    parser.add_argument("--value", type=int, required=True, help="业务价值 0–25")
    parser.add_argument("--contribution", type=int, required=True, help="个人贡献 0–20")
    parser.add_argument("--logic", type=int, required=True, help="逻辑表达 0–15")
    parser.add_argument("--plan", type=int, required=True, help="未来规划 0–15")
    parser.add_argument("--fabricated", action="store_true", help="明确编造/材料证伪：真实性<=5，总分<=59")
    parser.add_argument("--plan-as-result", action="store_true", help="计划/预期写成已完成：真实性<=14，总分<=79")
    parser.add_argument("--team-as-individual", action="store_true", help="核心团队成果写成个人独立/主导：个人贡献<=8，总分<=79")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass

    parser = build_parser()
    args = parser.parse_args(argv)
    scores = {
        "truth": args.truth,
        "value": args.value,
        "contribution": args.contribution,
        "logic": args.logic,
        "plan": args.plan,
    }
    try:
        result = score_summary(
            scores,
            fabricated=args.fabricated,
            plan_as_result=args.plan_as_result,
            team_as_individual=args.team_as_individual,
        )
    except ValueError as exc:
        parser.error(str(exc))
        return 2

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_text(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
