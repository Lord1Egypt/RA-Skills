"""幻觉控制回溯可视化 - 展示 source_span 溯源能力。"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))


def main():
    expected_path = os.path.join(os.path.dirname(__file__), "..", "expected_output", "single_zh.json")
    with open(expected_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    os.makedirs(os.path.join(os.path.dirname(__file__), "..", "reports", "innovations"), exist_ok=True)

    md_lines = ["# 幻觉控制回溯演示", "", "## 决议项 source_span 溯源", ""]
    for d in data.get("decisions", []):
        span = d.get("source_span", {})
        seg_id = span.get("segment_id", -1)
        md_lines.append(f"- 决议: {d['text']}")
        md_lines.append(f"  - source_span → 逐字稿片段 #{seg_id} ({span.get('start_ms', 0)}-{span.get('end_ms', 0)}ms)")
        for seg in data.get("transcript", []):
            if seg["segment_id"] == seg_id:
                md_lines.append(f"  - 原文: \"{seg['text'][:50]}...\"")
        md_lines.append("")

    md_lines.append("## 待办项 source_span 溯源")
    for item in data.get("action_items", []):
        span = item.get("source_span", {})
        seg_id = span.get("segment_id", -1)
        md_lines.append(f"- 待办: {item['text']} (负责人: {item.get('assignee', '待指派')})")
        md_lines.append(f"  - source_span → 逐字稿片段 #{seg_id}")
        md_lines.append("")

    md_path = os.path.join(os.path.dirname(__file__), "..", "reports", "innovations", "hallucination.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))

    html_lines = [
        "<!DOCTYPE html><html><head><meta charset='UTF-8'><title>幻觉控制回溯</title>",
        "<style>.span{background:#ffeb3b;padding:2px 4px;cursor:pointer}.span:hover{background:#fdd835}</style></head><body>",
        "<h1>幻觉控制回溯可视化</h?".replace("</?", "</body>"),
        "<h1>幻觉控制回溯可视化</h1>",
    ]
    for d in data.get("decisions", []):
        span = d.get("source_span", {})
        seg_id = span.get("segment_id", -1)
        html_lines.append(f"<p>决议: {d['text']} → <span class='span' onclick=\"alert('片段#{seg_id}')\">查看原文</span></p>")
    for item in data.get("action_items", []):
        span = item.get("source_span", {})
        seg_id = span.get("segment_id", -1)
        html_lines.append(f"<p>待办: {item['text']} → <span class='span' onclick=\"alert('片段#{seg_id}')\">查看原文</span></p>")
    html_lines.append("</body></html>")

    html_path = os.path.join(os.path.dirname(__file__), "..", "reports", "innovations", "hallucination.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write("\n".join(html_lines))

    print(f"Generated: {md_path}")
    print(f"Generated: {html_path}")


if __name__ == "__main__":
    main()