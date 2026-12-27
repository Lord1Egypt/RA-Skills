#!/usr/bin/env python3
"""
ATS-Match Pro — Deterministic Resume vs Job Description Keyword & Impact Scorer (Zero Dependencies)

Compares a candidate's resume (.txt/.md) against a target Job Description offline to compute:
  - Exact 0-100 ATS Keyword Match Score
  - Matched vs Missing high-signal technical & role keywords
  - Quantified impact metric density (numbers/%, $/x)
  - Weak passive phrasing flags ("responsible for", "worked on", "helped with")

Usage:
  python scripts/ats_matcher.py --resume ./resume.txt --jd ./job.txt
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Set

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "have", "will", "your", "our", "are",
    "you", "can", "all", "not", "but", "they", "their", "about", "into", "more", "other", "such",
    "work", "working", "team", "role", "experience", "years", "strong", "ability", "using", "across",
    "including", "must", "should", "preferred", "required", "skills", "knowledge", "good", "excellent",
    "seeking", "looking", "hiring", "candidate", "ideal", "position", "company", "apply", "join",
}

WEAK_PHRASES = [
    "responsible for",
    "worked on",
    "helped with",
    "assisted in",
    "duties included",
    "tasked with",
    "hardworking",
    "team player",
]

TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9+#.\-]{1,}")
METRIC_RE = re.compile(r"(?:\b\d+(?:\.\d+)?%|\$\d+[\d,.]*[KMBkmb]?|\b\d+x\b|\b\d{2,}\+?)")


def _extract_keywords(text: str) -> Set[str]:
    counts: Dict[str, int] = {}
    for tok in TOKEN_RE.findall(text):
        low = tok.lower().strip(".-")
        if len(low) < 2 or low in STOPWORDS:
            continue
        counts[low] = counts.get(low, 0) + 1
    # Prioritize keywords appearing multiple times or technical tokens
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))
    return {k for k, _ in ranked[:40]}


def match_resume(resume_text: str, jd_text: str) -> Dict[str, Any]:
    res = (resume_text or "").strip()
    jd = (jd_text or "").strip()
    if not res or not jd:
        raise ValueError("Both resume text and job description text are required.")

    jd_keywords = _extract_keywords(jd)
    res_low = res.lower()
    res_tokens = {t.lower().strip(".-") for t in TOKEN_RE.findall(res)}

    matched = sorted(k for k in jd_keywords if k in res_tokens or k in res_low)
    missing = sorted(k for k in jd_keywords if k not in matched)

    kw_ratio = (len(matched) / len(jd_keywords)) if jd_keywords else 0.0
    metrics_found = METRIC_RE.findall(res)
    weak_hits = [p for p in WEAK_PHRASES if p in res_low]

    kw_pts = kw_ratio * 65.0
    metric_pts = min(20.0, len(metrics_found) * 4.0)
    action_pts = max(0.0, 15.0 - len(weak_hits) * 4.0)
    score = int(round(max(0.0, min(100.0, kw_pts + metric_pts + action_pts))))

    verdict = "STRONG_ATS_MATCH" if score >= 78 else ("NEEDS_TAILORING" if score >= 55 else "HIGH_REJECTION_RISK")

    return {
        "ats_match_score": score,
        "verdict": verdict,
        "matched_keywords_count": len(matched),
        "total_jd_keywords_checked": len(jd_keywords),
        "quantified_metrics_count": len(metrics_found),
        "weak_passive_phrases_found": weak_hits,
        "matched_keywords": matched[:25],
        "missing_high_priority_keywords": missing[:20],
        "xyz_rewrite_tip": "Rewrite weak bullets using Google's XYZ formula: 'Accomplished [X] as measured by [Y], by doing [Z]'.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="ATS-Match Pro — Resume vs Job Description Scorer")
    parser.add_argument("--resume", default="", help="Path to resume .txt/.md file")
    parser.add_argument("--jd", default="", help="Path to job description .txt/.md file")
    parser.add_argument("--resume-text", default="", help="Inline resume text")
    parser.add_argument("--jd-text", default="", help="Inline job description text")
    args = parser.parse_args()

    r_txt = Path(args.resume).resolve().read_text(encoding="utf-8", errors="ignore") if args.resume else args.resume_text
    j_txt = Path(args.jd).resolve().read_text(encoding="utf-8", errors="ignore") if args.jd else args.jd_text

    try:
        report = match_resume(r_txt, j_txt)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
