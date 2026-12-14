#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修复 UTF-8 被误读为 Latin-1 的乱码（mojibake），如 ç¬¬ä¸€ -> 第一章。"""
from pathlib import Path

CORPUS = Path("/Users/wdj/WorkBuddy/2026-12-13-20-13-24/.equity-build/corpus")
TARGETS = [
    "43__私募股权投资基金风险防控操作实务_杨春宝_孙瑱_Z-Library.txt",
    "26__一本书读懂私募股权投资_卢明明_Z-Library.txt",
    "45__第二章_股权融资工具.txt",
    "33__公司控制权_用小股权控制公司的九种模式_卢庆华_Z-Library.txt",
]


def score(text):
    """乱码特征字符计数"""
    return sum(text.count(c) for c in "çåæè©®°³")


def repair(text):
    try:
        fixed = text.encode("latin-1").decode("utf-8")
        return fixed if score(fixed) < score(text) else text
    except (UnicodeEncodeError, UnicodeDecodeError):
        # 混合文本：逐行修复
        lines = []
        for line in text.split("\n"):
            try:
                f = line.encode("latin-1").decode("utf-8")
                lines.append(f if score(f) < score(line) else line)
            except (UnicodeEncodeError, UnicodeDecodeError):
                lines.append(line)
        return "\n".join(lines)


def main():
    for name in TARGETS:
        p = CORPUS / name
        if not p.exists():
            print(f"跳过（不存在）: {name}")
            continue
        before = p.read_text(encoding="utf-8", errors="ignore")
        after = repair(before)
        b, a = score(before), score(after)
        p.write_text(after, encoding="utf-8")
        print(f"{'修复' if a < b else '无需'} | 乱码字符 {b} -> {a} | {name[:45]}")


if __name__ == "__main__":
    main()
