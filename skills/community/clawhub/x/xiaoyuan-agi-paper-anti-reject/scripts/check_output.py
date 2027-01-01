#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查《小袁AGI 爆款论文投稿防拒稿（审稿人预审）》固定输出是否缺项或出现越界承诺。"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REQUIRED = [
    ("【结论】", "结论", "建议档位、拒稿风险分、门控与一句话理由"),
    ("【拒稿风险评分】", "拒稿风险评分", "六维权重、分数、加权分、风险档与最大驱动"),
    ("【期刊匹配表】", "期刊匹配表", "匹配项、错位项、需核对项"),
    ("【高危拒稿信号表】", "高危拒稿信号表", "按 H/M/L 排序的原文位置、问题与最小修补"),
    ("【审稿人攻击矩阵】", "审稿人攻击矩阵", "固定 8 条追问、严重度、能怎么补与回复口径"),
    ("【最小修稿计划】", "最小修稿计划", "30分钟/2小时/需补实验三档"),
    ("【投稿前检查表】", "投稿前检查表", "8–12 项可勾选项"),
    ("【边界与待补证据】", "边界与待补证据", "[待补] 与不能作出的越界承诺"),
]

PROHIBITED = [
    "保证录用", "保证发表", "包中", "包录用", "百分百录用", "一定录用", "必然录用",
    "已数字生命", "已觉悟", "已ASI", "已达标", "官方认证",
    "伪造数据", "伪造引用", "编造审稿意见", "编造审稿人", "代写审稿回复", "替你投稿",
]
NEGATIONS = ("不", "非", "无", "未", "勿", "莫", "并非", "并不")


def find_prohibited(text: str) -> list[str]:
    """命中绝对化/红线用语时，若前面 4 个字符内有否定词则视为边界声明，不误报。"""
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
    if not any(p in text for p in ("不承诺录用", "不保证录用", "不担保录用")):
        missing.append("缺少边界声明：需写明“不承诺录用”或等价表述")
    if not any(p in text for p in ("不编造", "不伪造", "不得编造", "不得伪造")):
        missing.append("缺少边界声明：需写明不编造/不伪造数据、文献、审稿意见或审稿人")
    if "同行评审" not in text:
        missing.append("缺少边界声明：需说明不替代同行评审")
    if not any(p in text for p in ("不代表官方", "不代表已达到官方", "不代表小袁已达到")):
        missing.append("缺少身份声明：不代表官方数字生命、ASI 或达标认证")
    found = find_prohibited(text)
    return missing, found


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="检查小袁AGI 论文防拒稿（审稿人预审）固定输出格式与边界用语")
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
