#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Structural self-check for Xiaoyuan AGI Job Jump Audit drafts (stdlib only).

Usage:
  python scripts/check_output.py draft.md
  python scripts/check_output.py draft.md --mode compact
  python scripts/check_output.py draft.md --mode full
"""
import argparse
import os
import re
import sys

FULL_SECTIONS = [
    "## 【结论】",
    "## 【最可能让你后悔的一件事】",
    "## 【去留对比表】",
    "## 【事实 / 假设 / 未知】",
    "## 【10 个反方拷问】",
    "## 【现金安全线与退路】",
    "## 【30 天可逆试验】",
    "## 【最小行动清单】",
]
COMPACT_SECTIONS = [
    "## 【结论】",
    "## 【最可能让你后悔的一件事】",
    "## 【最小行动清单】",
]
VERDICT_RE = re.compile(r"(建议跳|可试水后再跳|建议暂缓|信息不足)")
SCORE_RE = re.compile(r"(\d{1,3})\s*/\s*100")


def section(text, head):
    start = text.find(head)
    if start < 0:
        return ""
    body = text[start + len(head):]
    nxt = re.search(r"^## 【", body, re.M)
    return body[:nxt.start()] if nxt else body


def list_items(body):
    return re.findall(r"(?m)^\s*(?:\d+[.、)]|[-*])\s+\S", body)


def check_common(text, heads, errors):
    for h in heads:
        if h not in text:
            errors.append(f"缺少标题 {h}")
    conclusion = section(text, heads[0]).strip()
    if not VERDICT_RE.search(conclusion):
        errors.append("结论缺少判定（建议跳/可试水后再跳/建议暂缓/信息不足）")
    m = SCORE_RE.search(conclusion)
    if not m:
        errors.append("结论缺少风险分 XX/100")
    elif not 0 <= int(m.group(1)) <= 100:
        errors.append("风险分必须在 0–100")


def main():
    p = argparse.ArgumentParser(description="Check job-jump audit draft structure")
    p.add_argument("draft")
    p.add_argument("--mode", choices=["auto", "full", "compact"], default="auto")
    a = p.parse_args()
    if not os.path.isfile(a.draft):
        print(f"FAIL: 文件不存在: {a.draft}")
        return 1
    text = open(a.draft, encoding="utf-8").read()
    errors = []
    mode = a.mode
    if mode == "auto":
        mode = "full" if "## 【去留对比表】" in text else "compact"

    if mode == "full":
        check_common(text, FULL_SECTIONS, errors)
        questions = list_items(section(text, "## 【10 个反方拷问】"))
        if len(questions) != 10:
            errors.append(f"反方拷问应为 10 条，实际 {len(questions)} 条")
        experiments = list_items(section(text, "## 【30 天可逆试验】"))
        if not 3 <= len(experiments) <= 5:
            errors.append(f"30 天可逆试验应为 3–5 条，实际 {len(experiments)} 条")
        actions = list_items(section(text, "## 【最小行动清单】"))
        if not 3 <= len(actions) <= 6:
            errors.append(f"最小行动清单应为 3–6 条，实际 {len(actions)} 条")
    else:
        check_common(text, COMPACT_SECTIONS, errors)
        actions = list_items(section(text, "## 【最小行动清单】"))
        if not 3 <= len(actions) <= 5:
            errors.append(f"精简模式最小行动清单应为 3–5 条，实际 {len(actions)} 条")
        compact_chars = len(re.sub(r"\s", "", text))
        if compact_chars > 450:
            errors.append(f"精简模式去空白后 {compact_chars} 字，超过 450 字")

    if errors:
        print("FAIL: " + "；".join(errors))
        return 1
    print(f"PASS: {mode} 模式结构自检通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
