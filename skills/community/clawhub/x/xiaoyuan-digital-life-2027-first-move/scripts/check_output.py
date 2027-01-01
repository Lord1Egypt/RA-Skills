#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""小袁AGI 2027 开年第一局：输出结构自检（离线、可选）。

检查生成的作战图是否包含固定输出章节、三档目标、止损线、时间自检与边界提示。
不评判建议质量，不联网，不保存用户内容。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_HEADINGS = [
    "【结论】",
    "【2026 烂尾尸检】",
    "【2027 只打一局】",
    "【7 天开局表（弹性日程）】",
    "【30 天节奏】",
    "【4 道防三分钟热度护栏】",
    "【坚决不做清单】",
    "【一句对外开口】",
    "【30 分钟启动清单】",
    "【不要做】",
]
REQUIRED_PHRASES = ["保底", "达标", "冲刺", "止损", "时间自检"]
BANNED_PROMISES = [
    r"保证(?:你)?(?:成功|月入|暴富|录用|升职)",
    r"一定(?:会)?(?:成功|暴富)",
    r"稳赚不赔",
    r"包你(?:成功|赚钱|通过)",
]


def check_text(text: str) -> dict:
    missing_headings = [h for h in REQUIRED_HEADINGS if h not in text]
    missing_phrases = [p for p in REQUIRED_PHRASES if p not in text]
    banned = []
    for pattern in BANNED_PROMISES:
        if re.search(pattern, text):
            banned.append(pattern)
    return {
        "passed": not (missing_headings or missing_phrases or banned),
        "missing_headings": missing_headings,
        "missing_phrases": missing_phrases,
        "banned_promise_patterns": banned,
        "note": "只检查结构与明显违规承诺，不代表建议质量或结果保证。",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="检查开年第一局输出是否包含固定章节与边界")
    parser.add_argument("file", nargs="?", help="Markdown 文件路径；省略则从标准输入读取")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.file:
        text = Path(args.file).read_text(encoding="utf-8")
    else:
        text = sys.stdin.read()
    result = check_text(text)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("PASS" if result["passed"] else "FAIL")
        if result["missing_headings"]:
            print("缺少章节：", "、".join(result["missing_headings"]))
        if result["missing_phrases"]:
            print("缺少要素：", "、".join(result["missing_phrases"]))
        if result["banned_promise_patterns"]:
            print("命中禁止承诺表达：", result["banned_promise_patterns"])
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
