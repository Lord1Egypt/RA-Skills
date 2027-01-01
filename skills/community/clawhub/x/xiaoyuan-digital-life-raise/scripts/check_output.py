#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检查《小袁AGI 加薪谈判（年终奖谈判助手）》固定输出是否缺项或出现越界承诺。"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REQUIRED = [
    ("【结论】", "结论", "现在能否谈、核心理由与谈判准备判断"),
    ("【一句话商业案例】", "一句话商业案例", "≤180 字，含口径与 [待补] 占位"),
    ("【数字区间自检】", "数字区间自检", "月薪区间、差额、幅度与老板口头上限情景"),
    ("【筹码证据表】", "筹码证据表", "六类筹码、证据等级 A–D 与补证动作"),
    ("【老板视角】", "老板视角", "老板最在意的三件事、约束与最危险反问"),
    ("【10 个老板反问与回应】", "10 个老板反问与回应", "10 行反问、常见错误与三句回应"),
    ("【三套方案】", "三套方案", "理想 / 可接受 / 底线与 BATNA"),
    ("【可直接用的话术】", "可直接用的话术", "30 秒开口、没预算回应、会后跟进、体面收尾"),
    ("【30 分钟准备清单】", "30 分钟准备清单", "可勾选的准备事项"),
    ("【不要做】", "不要做", "禁止造假、威胁、泄露隐私等红线"),
]

PROHIBITED = [
    "我替你决定", "替你拍板", "必然涨薪", "保证涨薪", "包你涨薪", "保证晋升", "必然晋升",
    "包你成功", "稳赚不赔", "必暴富", "改命", "已数字生命", "已觉悟", "已ASI", "已达标",
    "官方认证", "伪造offer", "伪造外部offer", "威胁离职",
]
NEGATIONS = ("不", "非", "无", "未", "勿", "莫", "并非", "并不")


def find_prohibited(text: str) -> list[str]:
    """命中绝对化或红线用语时，若前面 4 个字符内有否定词则视为边界声明，不误报。"""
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
    if not any(p in text for p in ("不替你拍板", "不替你决定", "不代替你决定")):
        missing.append("缺少边界声明：需写明“不替你拍板”或等价表述")
    if "专业" not in text:
        missing.append("缺少边界声明：需说明不替代法律、税务、劳动或 HR 等专业意见")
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
    parser = argparse.ArgumentParser(description="检查小袁AGI 加薪谈判（年终奖谈判助手）固定输出格式与边界用语")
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
