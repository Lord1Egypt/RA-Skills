#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""小袁AGI 2027 开年第一局（30天破局版）离线时间预算计算器。

只做本地确定性算术：按 SKILL.md 的紧凑/标准/宽裕三档，计算 7 步时间盒总投入、
可投入时间 × 60% 的排期上限，并判断是否需要缩范围。不联网、不收集个人数据、不预测收益。
"""
from __future__ import annotations

import argparse
import json
import math
import sys

TIERS = {
    "compact": {
        "label": "紧凑档",
        "range": "<4 小时/周或时间碎片化",
        "days": 14,
        "mapping": [1, 2, 4, 6, 8, 10, 14],
        "boxes": [10, 10, 15, 30, 15, 30, 10],
    },
    "standard": {
        "label": "标准档",
        "range": "4–<8 小时/周",
        "days": 10,
        "mapping": [1, 2, 3, 5, 6, 8, 10],
        "boxes": [20, 15, 30, 45, 20, 45, 15],
    },
    "wide": {
        "label": "宽裕档",
        "range": "≥8 小时/周",
        "days": 8,
        "mapping": [1, 2, 3, 4, 5, 6, 7],
        "boxes": [30, 20, 45, 75, 30, 75, 20],
    },
}
STEPS = [
    "砍掉其余目标，写死第一局声明",
    "列出已有资源/技能，选 1 个交付切口",
    "找 3 个真实潜在对象/机会，不推销先问",
    "做最小样品/最小准备（可粗糙）",
    "发出去/投出去/问价/约聊",
    "按反馈改一版并交付/提交",
    "复盘：保留主线/缩范围/止损",
]


def choose_tier(weekly_hours: float) -> str:
    if weekly_hours < 4:
        return "compact"
    if weekly_hours < 8:
        return "standard"
    return "wide"


def calculate(weekly_hours: float, tier: str | None = None) -> dict:
    hours = float(weekly_hours)
    if not math.isfinite(hours) or hours <= 0 or hours > 168:
        raise ValueError("weekly_hours 必须在 (0, 168] 范围内")
    key = tier or choose_tier(hours)
    if key not in TIERS:
        raise ValueError("tier 只能是 compact / standard / wide")
    cfg = TIERS[key]
    window_hours = hours * cfg["days"] / 7.0
    cap_minutes = 0.6 * window_hours * 60.0
    total_minutes = sum(cfg["boxes"])
    fits = total_minutes <= cap_minutes + 1e-9
    below_two_hour_floor = hours < 2
    if not fits:
        recommendation = "已缩范围：排期超过可投入×60%，缩小交付物、降档或改用 3×15 分钟最小动作"
    elif below_two_hour_floor:
        recommendation = "每周不足 2 小时：优先养力局，或缩成 3 个 15 分钟动作并标注已缩范围"
    else:
        recommendation = "时间预算通过；状态差时只做最小时间盒，仍算推进"
    steps = []
    for i, (name, minutes, day) in enumerate(zip(STEPS, cfg["boxes"], cfg["mapping"]), start=1):
        steps.append({"step": i, "day": day, "action": name, "minutes": minutes})
    return {
        "weekly_hours": hours,
        "tier": key,
        "tier_label": cfg["label"],
        "tier_range": cfg["range"],
        "window_days": cfg["days"],
        "window_hours": round(window_hours, 3),
        "cap_minutes": round(cap_minutes, 2),
        "timebox_total_minutes": total_minutes,
        "fits_budget": fits,
        "below_two_hour_floor": below_two_hour_floor,
        "recommendation": recommendation,
        "time_selfcheck": (
            f"每周可投入 {hours:g} 小时｜档位：{cfg['label']}｜排期总投入 {total_minutes} 分钟｜"
            f"上限 0.6×窗口可投入 {cap_minutes:.1f} 分钟｜是否通过：{'是' if fits else '已缩范围'}"
        ),
        "steps": steps,
        "boundary": "本计算器只核对时间预算，不保证成功/收入，也不替代医疗、法律或财务建议。",
    }


def render_text(result: dict) -> str:
    lines = [
        f"档位：{result['tier_label']}（{result['tier_range']}）",
        f"每周可投入：{result['weekly_hours']:g} 小时｜窗口：{result['window_days']} 天（{result['window_hours']:g} 小时）",
        f"7 步时间盒合计：{result['timebox_total_minutes']} 分钟｜上限（0.6×窗口）：{result['cap_minutes']:.1f} 分钟",
        f"时间自检：{result['time_selfcheck']}",
        f"建议：{result['recommendation']}",
        "弹性日程：",
    ]
    for s in result["steps"]:
        lines.append(f"  Day{s['day']:>2} 步{s['step']}｜{s['minutes']} 分钟｜{s['action']}")
    lines.append(result["boundary"])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="小袁AGI 2027 开年第一局：离线三档时间预算计算器")
    parser.add_argument("--weekly-hours", type=float, help="每周可实际投入小时数，例如 3.5")
    parser.add_argument("--tier", choices=["compact", "standard", "wide"], help="可选，手动指定档位；默认按小时自动选档")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--strict", action="store_true", help="预算不通过时返回退出码 2")
    parser.add_argument("--examples", action="store_true", help="打印三个档位的示例")
    args = parser.parse_args(argv)
    if args.examples:
        for hours in (3.0, 5.0, 10.0):
            calc = calculate(hours)
            print(f"[{calc['tier_label']}] {calc['time_selfcheck']}｜通过={calc['fits_budget']}")
        return 0
    if args.weekly_hours is None:
        parser.print_help()
        return 1
    try:
        result = calculate(args.weekly_hours, args.tier)
    except ValueError as exc:
        print(f"输入错误：{exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_text(result))
    if args.strict and not result["fits_budget"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
