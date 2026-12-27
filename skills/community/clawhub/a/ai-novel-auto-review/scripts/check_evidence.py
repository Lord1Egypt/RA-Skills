#!/usr/bin/env python3
"""证据校验：检查质检问题里的 evidence 是否真的出现在原文。

用法:
    python check_evidence.py --text chapters/C01.txt --issues chapters/C01.json \
        [--out chapters/C01.evidence.json] [--max-len 30]

判定三档：
    exact   —— 去空白后是原文连续子串
    lenient —— 去空白与标点后是原文连续子串（允许标点差异）
    none    —— 找不到，evidence_valid=false，应丢弃该问题
"""

import argparse
import json
import re
import sys
from pathlib import Path


def load_json(path: Path):
    text = path.read_text(encoding="utf-8-sig", errors="replace").strip()
    text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
    text = re.sub(r"\s*```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise


def squeeze(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


PUNCT = re.compile(r"[\s，。、“”‘’！？；：,.!?;:()（）\[\]【】《》<>\"'—\-…·~]+")


def strip_punct(s: str) -> str:
    return PUNCT.sub("", s or "")


def check(text: str, evidence: str):
    ev = squeeze(evidence)
    if not ev:
        return "none", ""
    body = squeeze(text)
    if ev in body:
        return "exact", ev
    ev2, body2 = strip_punct(evidence), strip_punct(text)
    if ev2 and ev2 in body2:
        return "lenient", ev2
    # 允许首尾被截断：取证据中段 12 字以上片段探针
    if len(ev2) >= 12:
        probe = ev2[: max(12, len(ev2) // 2)]
        if probe in body2:
            return "lenient", probe
    return "none", ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True, help="本章原文 txt/md")
    ap.add_argument("--issues", required=True, help="逐章质检 JSON（含 issues 数组）")
    ap.add_argument("--out", default="", help="输出校验结果 JSON 路径")
    ap.add_argument("--max-len", type=int, default=0, help="证据超过该长度视为过长（0=不检查）")
    args = ap.parse_args()

    text_path, issues_path = Path(args.text), Path(args.issues)
    if not text_path.is_file():
        print(f"[error] 原文不存在: {text_path}", file=sys.stderr)
        return 1
    if not issues_path.is_file():
        print(f"[error] 问题文件不存在: {issues_path}", file=sys.stderr)
        return 1

    text = text_path.read_text(encoding="utf-8-sig", errors="replace")
    data = load_json(issues_path)
    issues = data.get("issues") if isinstance(data, dict) else None
    if not isinstance(issues, list):
        print("[error] 找不到 issues 数组", file=sys.stderr)
        return 1

    results = []
    for it in issues:
        if not isinstance(it, dict):
            continue
        ev = it.get("evidence", "")
        kind, matched = check(text, ev)
        note = ""
        if kind == "none":
            note = "证据无法定位，应丢弃该问题或人工复核"
        elif kind == "lenient":
            note = "证据需去标点后才能定位，建议按原文改写引用"
        if args.max_len and len(strip_punct(ev)) > args.max_len:
            note = (note + "；" if note else "") + f"引用超过{args.max_len}字，请截短"
        results.append(
            {
                "issue_id": it.get("id", ""),
                "severity": it.get("severity", ""),
                "evidence": ev,
                "evidence_valid": kind != "none",
                "match_type": kind,
                "matched_text": matched,
                "note": note,
            }
        )

    bad = [r for r in results if not r["evidence_valid"]]
    payload = {
        "chapter_id": (data.get("chapter_id") if isinstance(data, dict) else "") or issues_path.stem,
        "total": len(results),
        "invalid": len(bad),
        "valid_rate": round((len(results) - len(bad)) / len(results), 3) if results else 0.0,
        "results": results,
    }

    print(f"证据校验：{len(results)} 条，无法定位 {len(bad)} 条")
    for r in results:
        flag = {"exact": "OK ", "lenient": "~  ", "none": "BAD"}[r["match_type"]]
        print(f"  [{flag}] {r['issue_id'] or '—'} {r['severity'] or ''} {r['evidence'][:30]}")
        if r["note"]:
            print(f"        {r['note']}")

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"结果已写入: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
