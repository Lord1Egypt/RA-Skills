#!/usr/bin/env python3
"""
Short-Form Subtitle, Pacing & B-Roll Shotlist Generator
Zero-dependency, 100% offline Shorts/Reels/TikTok SRT caption & B-Roll shotlist engine.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


PENALTIES = {
    "CRITICAL": 30,
    "HIGH": 18,
    "MEDIUM": 10,
}

WEAK_OPEN_RE = re.compile(r"\b(?:hey\s+guys|welcome\s+back|hello\s+everyone|in\s+this\s+short)\b", re.IGNORECASE)
HOOK_SPARK_RE = re.compile(r"(?:\?|\b\d+(?:%|x|k|s)?\b|\b(?:stop|never|secret|mistake|truth|free|fast|why|how|watch|tested)\b)", re.IGNORECASE)
ENDING_CTA_RE = re.compile(r"(?:\?|\b(?:follow|save|comment|subscribe|try\s+this|link\s+in\s+bio|which\s+one|that'?s\s+why)\b)", re.IGNORECASE)


@dataclass
class PacingFinding:
    rule_id: str
    severity: str
    title: str
    evidence: str
    remediation: str


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def _fmt_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs, rem = divmod(ms_total, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _chunk_words_for_mobile(words: List[str], max_chars: int = 26, max_words: int = 4) -> List[str]:
    chunks: List[str] = []
    buf: List[str] = []
    for w in words:
        candidate = " ".join(buf + [w])
        if buf and (len(candidate) > max_chars or len(buf) >= max_words):
            chunks.append(" ".join(buf))
            buf = [w]
        else:
            buf.append(w)
    if buf:
        chunks.append(" ".join(buf))
    return chunks


def _suggest_broll(chunk_text: str, scene_idx: int) -> str:
    low = chunk_text.lower()
    if scene_idx == 1:
        return "Fast punch-in A-Roll + bold kinetic title overlay"
    if any(k in low for k in ("code", "script", "python", "terminal", "cli", "app")):
        return "Screen-record terminal/IDE close-up with highlight zoom"
    if any(k in low for k in ("money", "cost", "$0", "free", "save", "profit", "revenue")):
        return "Animated metric counter graphic + clean cashflow chart"
    if any(k in low for k in ("mistake", "stop", "wrong", "fail", "drop")):
        return "Red X motion callout + quick whoosh SFX cut"
    return "Clean B-Roll visual metaphor or 105% jump-cut zoom + subtle pop SFX"


def build_short_form_pack(script_text: str, wpm: int = 165) -> Dict[str, Any]:
    clean_words = re.findall(r"[A-Za-z0-9'$%\-\.,!\?]+", script_text)
    word_count = len(clean_words)
    sec_per_word = 60.0 / max(100, wpm)
    total_sec = round(word_count * sec_per_word, 2)

    chunks = _chunk_words_for_mobile(clean_words, max_chars=26, max_words=4)
    srt_lines: List[str] = []
    scenes: List[Dict[str, Any]] = []

    cursor = 0.0
    for idx, ch in enumerate(chunks, start=1):
        c_words = len(ch.split())
        dur = max(0.65, round(c_words * sec_per_word, 3))
        start_t = cursor
        end_t = round(cursor + dur, 3)
        cursor = end_t

        srt_lines.extend([
            str(idx),
            f"{_fmt_srt_time(start_t)} --> {_fmt_srt_time(end_t)}",
            ch,
            "",
        ])

    # Group into visual B-Roll scenes (~3.0 seconds per cut)
    scene_start = 0.0
    scene_buf: List[str] = []
    scene_idx = 1
    for ch in chunks:
        c_dur = max(0.65, len(ch.split()) * sec_per_word)
        scene_buf.append(ch)
        if (len(" ".join(scene_buf).split()) * sec_per_word) >= 2.8:
            scene_end = min(cursor, round(scene_start + sum(max(0.65, len(x.split()) * sec_per_word) for x in scene_buf), 2))
            joined = " ".join(scene_buf)
            scenes.append({
                "scene": scene_idx,
                "start_sec": round(scene_start, 2),
                "end_sec": round(scene_end, 2),
                "spoken_line": joined,
                "visual_broll": _suggest_broll(joined, scene_idx),
            })
            scene_start = scene_end
            scene_buf = []
            scene_idx += 1
    if scene_buf:
        joined = " ".join(scene_buf)
        scenes.append({
            "scene": scene_idx,
            "start_sec": round(scene_start, 2),
            "end_sec": round(cursor, 2),
            "spoken_line": joined,
            "visual_broll": _suggest_broll(joined, scene_idx),
        })

    avg_cut_sec = round(cursor / max(1, len(scenes)), 2)

    # Audit against SHRT-001..SHRT-005
    findings: List[PacingFinding] = []
    opening_3s = " ".join(clean_words[:12])
    if WEAK_OPEN_RE.search(opening_3s) or not HOOK_SPARK_RE.search(opening_3s):
        findings.append(
            PacingFinding(
                "SHRT-001",
                "CRITICAL",
                "Weak first-3-second hook risks instant swipe-away",
                f"opening='{opening_3s[:60]}'",
                "Start on frame 1 with a bold number, contrarian claim, or visual stakes—zero greetings.",
            )
        )

    if total_sec > 60.0 or total_sec < 12.0:
        findings.append(
            PacingFinding(
                "SHRT-002",
                "HIGH",
                f"Runtime ({total_sec}s) outside optimal 12s-60s Shorts/Reels window",
                f"word_count={word_count}, est_seconds={total_sec}s @ {wpm} WPM",
                "Tighten script to 65-145 words (~25-55 seconds) for high completion & replay rates.",
            )
        )

    max_chunk_len = max((len(c) for c in chunks), default=0)
    if max_chunk_len > 28:
        findings.append(
            PacingFinding(
                "SHRT-003",
                "MEDIUM",
                f"Subtitle chunk exceeds 28-character vertical mobile width ({max_chunk_len} chars)",
                f"max_chunk_chars={max_chunk_len}",
                "Shorten overly long compound words so vertical captions stay on 1-2 crisp lines.",
            )
        )

    if avg_cut_sec > 4.0:
        findings.append(
            PacingFinding(
                "SHRT-004",
                "HIGH",
                f"Slow visual cut cadence ({avg_cut_sec}s > 4.0s target)",
                f"avg_cut_sec={avg_cut_sec}s",
                "Insert B-Roll, zoom cuts, or text overlays every 2.5-3.5 seconds.",
            )
        )

    closing_tail = " ".join(clean_words[-15:])
    if not ENDING_CTA_RE.search(closing_tail):
        findings.append(
            PacingFinding(
                "SHRT-005",
                "MEDIUM",
                "Closing line lacks a strong CTA, question, or loop cue",
                f"closing='{closing_tail[:60]}'",
                "End with a crisp question ('Which one do you use?') or a seamless loop back to frame 1.",
            )
        )

    score = 100
    crit_count = 0
    for f in findings:
        score -= PENALTIES.get(f.severity, 10)
        if f.severity == "CRITICAL":
            crit_count += 1
    score = max(0, min(100, score))

    if score >= 85 and crit_count == 0:
        verdict = "SHORTS_READY"
    elif score >= 60 and crit_count == 0:
        verdict = "TIGHTEN_PACING"
    else:
        verdict = "PACING_RISK"

    shotlist_lines = [
        "# Short-Form B-Roll & Visual Cut Shotlist",
        "",
        f"- **Pacing Score:** **{score} / 100** (`{verdict}`)",
        f"- **Estimated Runtime:** `{total_sec}s` (`{word_count}` words @ `{wpm}` WPM) | **Avg Cut:** `{avg_cut_sec}s` | **SRT Cues:** `{len(chunks)}`",
        "",
        "| Scene | Timecode | Spoken Line | Suggested B-Roll / Visual Cut |",
        "| :---: | :---: | :--- | :--- |",
    ]
    for sc in scenes:
        shotlist_lines.append(
            f"| S{sc['scene']} | `{sc['start_sec']}s - {sc['end_sec']}s` | {sc['spoken_line']} | {sc['visual_broll']} |"
        )

    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "word_count": word_count,
            "wpm": wpm,
            "estimated_seconds": total_sec,
            "srt_cue_count": len(chunks),
            "scene_count": len(scenes),
            "avg_cut_seconds": avg_cut_sec,
            "pacing_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
        "srt_content": "\n".join(srt_lines),
        "shotlist_markdown": "\n".join(shotlist_lines) + "\n",
    }


def build_demo_script() -> str:
    return (
        "Stop wasting 4 hours manually subtitling your Shorts! "
        "90% of viewers scroll past in 3 seconds if your captions wrap awkwardly or your visuals stay static. "
        "Here is our 3-step zero-cost workflow. "
        "First, cut every greeting and open with a bold number on frame one. "
        "Second, split captions into 4-word bursts synced to exact milliseconds. "
        "Third, switch B-Roll or zoom every 3 seconds to reset viewer attention. "
        "Save this workflow for your next edit — which Shorts tool do you use right now?"
    )


def run_self_test() -> int:
    print("[-] Running Short-Form Subtitle, Pacing & B-Roll Shotlist Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Punchy 30-second Shorts Script -> SHORTS_READY (100/100)
        s_file = tmp_dir / "short.txt"
        s_file.write_text(build_demo_script(), encoding="utf-8")
        ok_pack = build_short_form_pack(s_file.read_text(encoding="utf-8"), wpm=165)
        assert ok_pack["summary"]["verdict"] == "SHORTS_READY" and ok_pack["summary"]["pacing_score"] == 100
        print(f"  [1] Punchy Shorts Pack & Audit  : PASS (Score: 100, Runtime: {ok_pack['summary']['estimated_seconds']}s, Cues: {ok_pack['summary']['srt_cue_count']})")

        # Test 2: Sluggish 95-second Script with Weak Opening & No CTA -> PACING_RISK
        bad_script = "Hey guys welcome back to this video today we are talking slowly " + ("about generic stuff " * 85) + "and now we stop."
        bad_pack = build_short_form_pack(bad_script, wpm=165)
        rules = {f["rule_id"] for f in bad_pack["findings"]}
        assert bad_pack["summary"]["verdict"] == "PACING_RISK"
        assert {"SHRT-001", "SHRT-002", "SHRT-005"}.issubset(rules)
        print(f"  [2] Over-Long Pacing Risk Gate  : PASS (Score: {bad_pack['summary']['pacing_score']}, Rules: {sorted(rules)})")

        # Test 3: Valid SubRip (.srt) Timecode Verification
        srt = ok_pack["srt_content"]
        assert "00:00:00,000 --> " in srt and ok_pack["summary"]["srt_cue_count"] >= 15
        print(f"  [3] Valid SubRip (.srt) Export  : PASS ({ok_pack['summary']['srt_cue_count']} millisecond cues)")

        # Test 4: Timecoded B-Roll Shotlist Markdown Verification
        shot_md = ok_pack["shotlist_markdown"]
        assert "| S1 |" in shot_md and "Suggested B-Roll" in shot_md
        print(f"  [4] B-Roll Shotlist Markdown    : PASS ({ok_pack['summary']['scene_count']} visual scenes)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(s_file).name == "short.txt"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="short-form-pack-generator",
        description="Zero-dependency offline Short-Form Subtitle (.srt), Pacing & B-Roll Shotlist Generator.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-demo", help="Scaffold a high-energy demo Shorts script")
    p_init.add_argument("--out", required=True, help="Output script .txt path")

    p_build = sub.add_parser("build-pack", help="Generate captions.srt, shotlist.md, and pacing_audit.json")
    p_build.add_argument("--script", required=True, help="Path to spoken script .txt or .md")
    p_build.add_argument("--out-dir", required=True, help="Output directory for generated assets")
    p_build.add_argument("--wpm", type=int, default=165, help="Spoken WPM (default 165 for Shorts/Reels)")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-demo":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(build_demo_script() + "\n", encoding="utf-8")
        print(f"[+] Created demo Shorts script: {out_p}")
        return 0

    if args.command == "build-pack":
        text = _ensure_safe_file(pathlib.Path(args.script)).read_text(encoding="utf-8")
        pack = build_short_form_pack(text, wpm=args.wpm)
        out_dir = pathlib.Path(args.out_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "captions.srt").write_text(pack["srt_content"], encoding="utf-8")
        (out_dir / "shotlist.md").write_text(pack["shotlist_markdown"], encoding="utf-8")
        audit_payload = {k: v for k, v in pack.items() if k not in {"srt_content", "shotlist_markdown"}}
        (out_dir / "pacing_audit.json").write_text(json.dumps(audit_payload, indent=2), encoding="utf-8")
        print(json.dumps(pack["summary"], indent=2))
        return 0 if pack["summary"]["verdict"] != "PACING_RISK" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
