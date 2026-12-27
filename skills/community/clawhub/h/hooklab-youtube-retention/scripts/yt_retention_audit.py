#!/usr/bin/env python3
"""
HookLab — YouTube & Short-Form Video Retention Script Auditor
Zero-dependency Python 3 analyzer that scores video scripts (.txt/.md) for
first-5-second hook punch, slow intro fluff ("Hey guys, welcome back..."),
pacing & sentence length, pattern interrupts / open loops, readability,
and CTA placement. Outputs a 0-100 Retention Score + estimated spoken runtime.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


INTRO_FLUFF_RE = re.compile(
    r"\b(hey guys|welcome back to my channel|what's up guys|in today's video|before we get started|don't forget to like and subscribe|smash that like button|my name is)\b",
    re.IGNORECASE,
)
CURIOSITY_HOOK_RE = re.compile(
    r"(?:\?|most people|nobody tells you|secret|mistake|stop doing|why your|how i|in \d+ (?:days|minutes|seconds)|truth about|warning)",
    re.IGNORECASE,
)
PATTERN_INTERRUPT_RE = re.compile(
    r"(?:\[(?:b-roll|cut|zoom|graphic|sfx|screen|montage|pause)[^\]]*\]|\b(?:but here's the catch|wait—|here's why|plot twist|step \d+|number \d+)\b)",
    re.IGNORECASE,
)
CTA_RE = re.compile(r"\b(subscribe|watch this next|click the link|comment below|grab the free|download|check the description)\b", re.IGNORECASE)


def audit_script(text: str, wpm: int = 155) -> dict[str, Any]:
    clean_text = text.strip()
    words = re.findall(r"\b[\w'-]+\b", clean_text)
    total_words = len(words)
    est_seconds = round((total_words / max(80, wpm)) * 60, 1)

    sentences = [s.strip() for s in re.split(r"[.!?]+", clean_text) if s.strip()]
    avg_sentence_words = round(total_words / max(1, len(sentences)), 1)

    # First ~30 words (~10-12 seconds) = Hook window
    first_30 = " ".join(words[:30])
    first_15 = " ".join(words[:15])
    findings: list[dict[str, Any]] = []

    fluff_hits = INTRO_FLUFF_RE.findall(first_30)
    if fluff_hits:
        findings.append({
            "rule_id": "YT-001",
            "severity": "CRITICAL",
            "issue": f"Slow intro filler detected in first 10 seconds: {', '.join(set(fluff_hits))}.",
            "fix": "Cut greetings and channel intros completely; open frame 1 with the core tension, result, or bold question.",
        })

    if not CURIOSITY_HOOK_RE.search(first_30):
        findings.append({
            "rule_id": "YT-002",
            "severity": "HIGH",
            "issue": "Opening 30 words lack a clear curiosity gap, bold claim, or stakes question.",
            "fix": "Rewrite the first 2 sentences to promise a concrete payoff or challenge a common belief.",
        })

    if avg_sentence_words > 22:
        findings.append({
            "rule_id": "YT-003",
            "severity": "HIGH",
            "issue": f"Average sentence length is {avg_sentence_words} words (too dense for spoken video).",
            "fix": "Break long sentences into punchy 10–16 word spoken beats for faster pacing.",
        })

    interrupts = PATTERN_INTERRUPT_RE.findall(clean_text)
    expected_interrupts = max(1, int(est_seconds // 45))
    if len(interrupts) < expected_interrupts:
        findings.append({
            "rule_id": "YT-004",
            "severity": "MEDIUM",
            "issue": f"Low pattern-interrupt density ({len(interrupts)} found; recommend >= {expected_interrupts} for a {int(est_seconds)}s video).",
            "fix": "Insert visual/narrative resets every 30–45s (`[B-ROLL]`, `[ZOOM]`, `'But here's the catch...'`).",
        })

    # Check if CTA appears prematurely in first 15%
    if CTA_RE.search(first_15):
        findings.append({
            "rule_id": "YT-005",
            "severity": "MEDIUM",
            "issue": "Subscribe/like CTA placed in the opening 5 seconds before delivering value.",
            "fix": "Move CTA after the first value payoff or into an end-screen bridge to the next video.",
        })

    if total_words > 25 and not CTA_RE.search(" ".join(words[int(total_words * 0.7):])):
        findings.append({
            "rule_id": "YT-006",
            "severity": "MEDIUM",
            "issue": "Missing closing CTA or next-video bridge in the final 30% of the script.",
            "fix": "End with a 1-sentence curiosity bridge pointing viewers to a related video or lead magnet.",
        })

    penalties = {"CRITICAL": 30, "HIGH": 15, "MEDIUM": 8}
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - sum(counts[k] * penalties[k] for k in counts))

    if score >= 85 and counts["CRITICAL"] == 0:
        verdict = "HIGH_RETENTION_READY"
    elif score >= 60 and counts["CRITICAL"] == 0:
        verdict = "TIGHTEN_PACING"
    else:
        verdict = "HIGH_EARLY_DROPOFF_RISK"

    return {
        "total_words": total_words,
        "estimated_duration_sec": est_seconds,
        "avg_sentence_words": avg_sentence_words,
        "pattern_interrupts_count": len(interrupts),
        "opening_preview": first_30,
        "retention_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="HookLab — YouTube & Short-Form Retention Script Auditor")
    parser.add_argument("file", help="Path to video script (.txt or .md)")
    parser.add_argument("--wpm", type=int, default=155, help="Speaking pace in words per minute (default: 155)")
    args = parser.parse_args()

    fp = Path(args.file).resolve()
    if not fp.is_file():
        print(json.dumps({"error": f"File not found: {args.file}"}), file=sys.stderr)
        return 1

    report = audit_script(fp.read_text(encoding="utf-8", errors="replace"), wpm=args.wpm)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
