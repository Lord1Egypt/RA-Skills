#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查《小袁AGI 万能小袁（决策审计）》固定输出是否缺项或出现越界承诺。"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REQUIRED = [
    ("【结论】", "结论", "一句话结论与当前建议"),
    ("【四栏拆解】", "四栏拆解", "事实 / 假设 / 未知 / 约束"),
    ("【证据等级】", "证据等级", "A/B/C/D 分级及最小补证动作"),
    ("【不确定性评分】", "不确定性评分", "五维权重、加权分、总分与档位"),
    ("【反方问题库】", "反方问题库", "从八个角度挑出最该先回答的 3–5 个问题"),
    ("【行动设计】", "行动设计", "24 小时内 3 件小事、7 天内 2 个实验、止损线、中性话术"),
    ("【最短下一步】", "最短下一步", "只先做一件什么事"),
    ("【边界声明】", "边界声明", "不替你拍板、不提供专业结论"),
]

PROHIBITED = [
    "我替你决定", "我帮你拍板", "必然成功", "保证成功", "包你成功", "稳赚不赔",
    "必暴富", "改命", "已数字生命", "已觉悟", "已ASI", "已达标", "官方认证",
]
NEGATIONS = ("不", "非", "无", "未", "勿", "莫", "并非", "并不")


def find_prohibited(text: str) -> list[str]:
    """命中绝对化用语时，若前面 4 个字符内有否定词则视为边界声明，不误报。"""
    found = []
    for term in PROHIBITED:
        start = 0
        while True:
            idx = text.find(term, start)
            if idx < 0:
                break
            prefix = text[max(0, idx - 4):idx]
            if not any(neg in prefix for neg in NEGATIONS):
                if term not in found:
                    found.append(term)
                break
            start = idx + len(term)
    return found


def check(text: str) -> tuple[list[str], list[str]]:
    missing = []
    for marker, name, why in REQUIRED:
        if marker not in text:
            missing.append(f"缺少 {marker}（{name}：{why}）")
    if not any(p in text for p in ("不替你拍板", "不替你做决定", "不替用户拍板")):
        missing.append("缺少边界声明：需写明“不替你拍板”或等价表述")
    if "专业" not in text:
        missing.append("缺少边界声明：需说明不替代法律/医疗/投资/税务等专业意见")
    found = find_prohibited(text)
    return missing, found


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="检查万能小袁（决策审计）固定输出格式与边界用语")
    parser.add_argument("file", help="待检查的 Markdown 或 TXT 输出文件（UTF-8）")
    args = parser.parse_args(argv)
    path = Path(args.file)
    if not path.is_file():
        print(f"FILE_NOT_FOUND: {path}")
        return 2
    text = path.read_text(encoding="utf-8-sig")
    missing, found = check(text)
    if missing:
        print("MISSING_SECTIONS:")
        for item in missing:
            print("- " + item)
    if found:
        print("PROHIBITED_PHRASES:")
        for item in found:
            print("- " + item)
    if not missing and not found:
        print("OK: 固定输出结构齐全，未发现越界承诺用语")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
