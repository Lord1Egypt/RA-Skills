#!/usr/bin/env python3
"""
HumanScore — AI-Slop, Burstiness & Natural Writing Auditor
Zero-dependency Python 3 prose analyzer that scans Markdown/text drafts locally
for overused AI-generated cliches ("delve", "tapestry", "testament", "game-changer"),
low sentence-length burstiness (monotone cadence), excessive em-dashes, robotic
transitions ("In today's fast-paced world"), and passive filler.
Outputs a 0-100 Human Naturalness Score + exact rewrite cues.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any


AI_CLICHES = [
    "delve", "tapestry", "testament", "ever-evolving", "fast-paced world",
    "game-changer", "realm", "unlock the power", "harness the power",
    "in conclusion", "it is worth noting", "it's important to note",
    "navigate the complexities", "seamlessly", "elevate your", "foster",
    "beacon", "embark on a journey", "pivotal", "paramount", "holistic",
    "robust", "leverage", "synergy", "cutting-edge", "revolutionize",
    "not just", "more than just", "crucial role", "landscape",
]

ROBOTIC_OPENERS_RE = re.compile(
    r"(?m)^\s*(?:In today's|In the ever-evolving|Whether you're|When it comes to|Furthermore,|Moreover,|Additionally,|Ultimately,|In summary,)",
    re.IGNORECASE,
)


def std_dev(nums: list[int]) -> float:
    if len(nums) < 2:
        return 0.0
    mean = sum(nums) / len(nums)
    var = sum((x - mean) ** 2 for x in nums) / len(nums)
    return round(math.sqrt(var), 2)


def audit_prose(text: str) -> dict[str, Any]:
    clean = text.strip()
    words = re.findall(r"\b[\w'-]+\b", clean)
    total_words = len(words)
    sentences = [s.strip() for s in re.split(r"[.!?]+", clean) if len(s.strip().split()) >= 2]
    sent_lengths = [len(re.findall(r"\b[\w'-]+\b", s)) for s in sentences]
    burstiness = std_dev(sent_lengths)
    avg_len = round(sum(sent_lengths) / max(1, len(sent_lengths)), 1)

    low = clean.lower()
    cliche_hits: list[dict[str, Any]] = []
    for phrase in AI_CLICHES:
        cnt = len(re.findall(r"\b" + re.escape(phrase) + r"\b", low))
        if cnt > 0:
            cliche_hits.append({"phrase": phrase, "count": cnt})
    cliche_hits.sort(key=lambda x: x["count"], reverse=True)
    total_cliches = sum(c["count"] for c in cliche_hits)

    em_dashes = clean.count("—") + clean.count(" -- ")
    robotic_openers = ROBOTIC_OPENERS_RE.findall(clean)
    contractions = len(re.findall(r"\b(?:don't|can't|won't|it's|you're|we're|they're|isn't|aren't|that's|I'm|here's)\b", low))

    findings: list[dict[str, Any]] = []

    if total_cliches >= 3:
        top_list = ", ".join(f"'{c['phrase']}' ({c['count']}x)" for c in cliche_hits[:6])
        findings.append({
            "rule_id": "HUM-001",
            "severity": "CRITICAL",
            "issue": f"Heavy AI-slop vocabulary detected ({total_cliches} hits): {top_list}.",
            "fix": "Replace abstract buzzwords with concrete verbs, plain English, and specific examples.",
        })
    elif total_cliches > 0:
        top_list = ", ".join(f"'{c['phrase']}'" for c in cliche_hits)
        findings.append({
            "rule_id": "HUM-001",
            "severity": "MEDIUM",
            "issue": f"AI-sounding cliches detected: {top_list}.",
            "fix": "Swap these phrases for direct, conversational language.",
        })

    if len(sent_lengths) >= 4 and burstiness < 4.0:
        findings.append({
            "rule_id": "HUM-002",
            "severity": "HIGH",
            "issue": f"Low sentence-length burstiness (std dev={burstiness}, avg={avg_len} words) — uniform robotic rhythm.",
            "fix": "Mix short 4–7 word punchy sentences with longer 18–25 word explanatory sentences.",
        })

    if len(robotic_openers) >= 2:
        findings.append({
            "rule_id": "HUM-003",
            "severity": "HIGH",
            "issue": f"Formulaic AI paragraph openers detected ({len(robotic_openers)}x: {', '.join(o.strip() for o in robotic_openers[:4])}).",
            "fix": "Cut transition crutches (`Furthermore`, `Moreover`, `In today's...`) and lead with the actual point.",
        })

    em_per_100 = round((em_dashes / max(1, total_words)) * 100, 2)
    if em_dashes >= 3 and em_per_100 > 1.2:
        findings.append({
            "rule_id": "HUM-004",
            "severity": "MEDIUM",
            "issue": f"Excessive em-dash usage ({em_dashes} em-dashes, {em_per_100} per 100 words) — strong LLM fingerprint.",
            "fix": "Replace most em-dashes with periods, commas, or parentheses.",
        })

    if total_words >= 120 and contractions == 0:
        findings.append({
            "rule_id": "HUM-005",
            "severity": "MEDIUM",
            "issue": "Zero contractions across 120+ words — sounds stiff and overly formal.",
            "fix": "Use natural contractions (`don't`, `it's`, `you'll`, `we're`) unless writing formal legal prose.",
        })

    penalties = {"CRITICAL": 32, "HIGH": 16, "MEDIUM": 8}
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - sum(counts[k] * penalties[k] for k in counts))

    if score >= 85 and counts["CRITICAL"] == 0:
        verdict = "SOUNDS_GENUINELY_HUMAN"
    elif counts["CRITICAL"] > 0 or score < 55:
        verdict = "HEAVY_AI_SLOP_DETECTED"
    else:
        verdict = "POLISH_FOR_NATURAL_VOICE"

    return {
        "total_words": total_words,
        "sentences_count": len(sentences),
        "avg_sentence_words": avg_len,
        "burstiness_std_dev": burstiness,
        "ai_cliches_found": cliche_hits,
        "em_dashes_count": em_dashes,
        "contractions_count": contractions,
        "human_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="HumanScore — AI-Slop & Natural Writing Auditor")
    parser.add_argument("file", help="Path to Markdown or text file to audit")
    args = parser.parse_args()

    fp = Path(args.file).resolve()
    if not fp.is_file():
        print(json.dumps({"error": f"File not found: {args.file}"}), file=sys.stderr)
        return 1

    print(json.dumps(audit_prose(fp.read_text(encoding="utf-8", errors="replace")), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
