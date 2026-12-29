# -*- coding: utf-8 -*-
"""发布状态归档：JSON 状态机 + Markdown 报告生成。

用法:
  python publish_state.py init <state.json>
  python publish_state.py set <state.json> <platform> <status> [--detail ...] [--url ...]
  python publish_state.py report <state.json> <report.md>

平台状态：published / pending / blocked / skipped
"""
import json
import sys
from datetime import datetime
from pathlib import Path

STATUS_MARK = {"published": "✅", "pending": "⏳", "blocked": "⚠️", "skipped": "⏸️"}


def report(state: dict) -> str:
    lines = [
        "# 多平台发布结果",
        "",
        f"> 最近更新：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} GMT+8",
        "",
        "| 平台 | 状态 | 地址 / 说明 |",
        "|---|---|---|",
    ]
    for platform, info in state.get("platforms", {}).items():
        st = info.get("status", "pending")
        extra = info.get("url") or info.get("detail") or ""
        lines.append(f"| {platform} | {STATUS_MARK.get(st, '⏳')} {st} | {extra} |")
    lines += ["", "## 详情", ""]
    for platform, info in state.get("platforms", {}).items():
        lines.append(f"### {platform}")
        lines.append("")
        lines.append("```json")
        lines.append(json.dumps(info, ensure_ascii=False, indent=2))
        lines.append("```")
        lines.append("")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    cmd = sys.argv[1]
    spath = Path(sys.argv[2])
    if cmd == "init":
        data = {"platforms": {}, "updated_at": datetime.now().isoformat()}
        spath.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print("INIT", spath)
    elif cmd == "set":
        data = json.loads(spath.read_text(encoding="utf-8")) if spath.exists() else {"platforms": {}}
        platform, status = sys.argv[3], sys.argv[4]
        entry = {"status": status, "updated_at": datetime.now().isoformat()}
        for i in range(5, len(sys.argv) - 1, 2):
            entry[sys.argv[i].lstrip("-")] = sys.argv[i + 1]
        data["platforms"][platform] = entry
        data["updated_at"] = datetime.now().isoformat()
        spath.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print("SET", platform, status)
    elif cmd == "report":
        out = Path(sys.argv[3])
        txt = report(json.loads(spath.read_text(encoding="utf-8")))
        out.write_text(txt, encoding="utf-8", newline="\n")
        print("WROTE", out)
    else:
        raise SystemExit(f"unknown command: {cmd}")
