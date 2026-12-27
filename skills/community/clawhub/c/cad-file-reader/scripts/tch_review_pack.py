#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 tch_semantic 拒收项整理成可审计复核包。

用法：
    python3 tch_review_pack.py <语义输出目录> [复核包输出目录]
输出：
    rejections.csv            逐对象拒收清单
    reasons.json              按通道/reason_code 汇总
    review_index.md           人读索引与处置建议
"""

from __future__ import annotations

import csv
import datetime
import json
import os
import sys
from collections import Counter
from pathlib import Path

CHANNELS = ("wall", "opening", "dimension", "multi")
ACTION = {
    "degenerate_geometry_rejected": "真实退化几何，保留拒收；不补造坐标。",
    "decode_rejected": "字段校验未过；导出对象字节样本后再逆向，不直接放宽闸门。",
    "field_prefix_mismatch": "对象头变体未覆盖；收集同 reason 的句柄样本做前缀比对。",
    "unsupported_native_wall_flags": "显示位变体；确认几何字段未错位后才可放宽。",
    "invalid_dimension_text": "标注文本异常；按原值留档，不替用户改写。",
}


def _load(path: Path):
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _action(reason: str) -> str:
    for key, value in ACTION.items():
        if key in reason:
            return value
    return "保留拒收；按 handle 导出证据，人工或后续样本驱动复核。"


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    run_dir = Path(sys.argv[1]).expanduser().resolve()
    out_dir = Path(sys.argv[2]).expanduser().resolve() if len(sys.argv) > 2 else run_dir / "review_pack"
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    reasons = {}
    summary = {}
    for channel in CHANNELS:
        data = _load(run_dir / (channel + ".json"))
        if not data:
            continue
        summary[channel] = {
            "schema": data.get("schema"),
            "source": data.get("source"),
            "semantic_coverage": data.get("semantic_coverage"),
            "review_required": data.get("review_required"),
            "reason_codes": data.get("reason_codes") or {},
        }
        per_reason = Counter()
        for item in data.get("failures") or []:
            reason = str(item.get("reason_code", "unknown"))
            per_reason[reason] += 1
            rows.append({
                "channel": channel,
                "source": data.get("source", ""),
                "handle": item.get("handle", ""),
                "reason_code": reason,
                "status": "rejected",
                "suggested_action": _action(reason),
                "diagnostic": item.get("diagnostic", ""),
            })
        reasons[channel] = dict(per_reason)

    csv_path = out_dir / "rejections.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=[
            "channel", "source", "handle", "reason_code", "status",
            "suggested_action", "diagnostic"])
        writer.writeheader()
        writer.writerows(rows)

    payload = {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "source_dir": str(run_dir),
        "rejected_total": len(rows),
        "summary": summary,
        "reasons_by_channel": reasons,
    }
    (out_dir / "reasons.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# 天正语义拒收项复核包", "",
        "- 生成时间：%s" % payload["generated_at"],
        "- 来源目录：%s" % run_dir,
        "- 拒收总数：%d" % len(rows), "",
        "## 分通道", "",
    ]
    for channel, info in summary.items():
        cov = info.get("semantic_coverage")
        cov_txt = ("%.2f%%" % (cov * 100)) if isinstance(cov, (int, float)) else "未知"
        lines.append("- `%s`：覆盖 %s；reason=%s" %
                     (channel, cov_txt, json.dumps(info.get("reason_codes") or {},
                                                   ensure_ascii=False)))
    lines += ["", "## 处置原则", "",
              "1. `degenerate_geometry_rejected` 多为真实退化对象，不补造几何。",
              "2. `field_prefix_mismatch` / `decode_rejected` 按 handle 聚集后再做样本逆向。",
              "3. 任何放宽都必须在 golden 回归库上通过，禁止以覆盖率单一指标放行。",
              "", "逐对象清单见 `rejections.csv`，机器可读汇总见 `reasons.json`。", ""]
    (out_dir / "review_index.md").write_text("\n".join(lines), encoding="utf-8")

    print("复核包: %s" % out_dir)
    print("拒收总数: %d" % len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
