#!/usr/bin/env python3
"""
ContentMultiplier — Local-First Editorial Readability, AI-Slop & 5-Channel Fit Analyzer (Zero Dependencies)

Analyzes any blog post, transcript, or draft text to compute:
  - Word count, sentence count, reading time (220 wpm) & speaking time (145 wpm)
  - Flesch Reading Ease score (0-100) via syllable estimation
  - Hook quality score & AI-slop cliche detection
  - Exact 5-channel formatting targets (X Thread, LinkedIn, 60s Shorts/Reels, Newsletter, SEO Meta)

Usage:
  python scripts/content_metrics.py --file ./post.md
  python scripts/content_metrics.py --text "Your draft article or hook here..."
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

AI_SLOP_PHRASES = [
    "in today's fast-paced",
    "in the ever-evolving",
    "delve into",
    "unlock the power",
    "game-changer",
    "revolutionize",
    "tapestry of",
    "testament to",
    "it's important to note",
    "leverage cutting-edge",
]

WORD_RE = re.compile(r"[A-Za-z0-9']+")
SENTENCE_RE = re.compile(r"[.!?]+")


def _count_syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    vowels = re.findall(r"[aeiouy]{1,2}", w)
    return max(1, len(vowels))


def analyze_content(text: str) -> Dict[str, Any]:
    clean = (text or "").strip()
    if not clean:
        raise ValueError("Input text is empty. Pass --text or --file with content.")

    words = WORD_RE.findall(clean)
    word_count = len(words)
    char_count = len(clean)
    sentences = [s.strip() for s in SENTENCE_RE.split(clean) if s.strip()]
    sentence_count = max(1, len(sentences))
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", clean) if p.strip()]

    syllables = sum(_count_syllables(w) for w in words) if word_count else 0
    asl = word_count / sentence_count
    asw = (syllables / word_count) if word_count else 1.0
    flesch = round(max(0.0, min(100.0, 206.835 - (1.015 * asl) - (84.6 * asw))), 1)

    if flesch >= 70:
        readability_label = "Conversational & Easy (Ideal for Social)"
    elif flesch >= 55:
        readability_label = "Clear & Professional (Ideal for LinkedIn / Newsletter)"
    elif flesch >= 35:
        readability_label = "Dense / Technical (Simplify sentences for social)"
    else:
        readability_label = "Very Academic (Break into shorter punchy lines)"

    # Detect AI-slop cliches
    low = clean.lower()
    slop_hits = [p for p in AI_SLOP_PHRASES if p in low]

    # Evaluate opening hook (first non-empty line)
    first_line = next((ln.strip() for ln in clean.splitlines() if ln.strip()), "")
    hook_score = 55
    hook_notes: List[str] = []
    if len(first_line) <= 140:
        hook_score += 15
    else:
        hook_notes.append("Opening line exceeds 140 chars; tighten it so it fits above the LinkedIn/X fold.")
    if re.search(r"\d+", first_line):
        hook_score += 15
    else:
        hook_notes.append("Add a concrete number, metric, or timeframe to strengthen the hook.")
    if "?" in first_line or ":" in first_line or "!" in first_line:
        hook_score += 10
    if any(p in first_line.lower() for p in AI_SLOP_PHRASES):
        hook_score -= 25
        hook_notes.append("Opening hook contains an overused AI cliche — rewrite with a concrete human observation.")
    hook_score = max(0, min(100, hook_score))

    read_minutes = round(max(0.2, word_count / 220.0), 1)
    speak_seconds = int(round((word_count / 145.0) * 60))

    # 5-Channel compliance & repurposing targets
    recommended_tweets = max(3, min(12, math.ceil(word_count / 45)))
    channels = {
        "x_thread": {
            "max_chars_per_post": 270,
            "recommended_posts": recommended_tweets,
            "status": "READY_TO_SPLIT",
        },
        "linkedin_post": {
            "char_limit": 3000,
            "above_the_fold_limit": 210,
            "current_chars": char_count,
            "fits_single_post": char_count <= 3000,
        },
        "shorts_reels_60s": {
            "target_words": "130-155 words",
            "current_speaking_seconds": speak_seconds,
            "needs_condensing": speak_seconds > 65,
        },
        "email_newsletter": {
            "subject_max_chars": 50,
            "preview_max_chars": 90,
            "estimated_read_minutes": read_minutes,
        },
        "seo_meta": {
            "title_target_chars": "50-60 chars",
            "meta_desc_target_chars": "140-160 chars",
        },
    }

    overall_score = int(
        round(
            min(100, max(0, (flesch * 0.45) + (hook_score * 0.45) + 15 - (len(slop_hits) * 12)))
        )
    )

    return {
        "word_count": word_count,
        "char_count": char_count,
        "sentence_count": sentence_count,
        "paragraph_count": len(paragraphs),
        "avg_words_per_sentence": round(asl, 1),
        "reading_time_minutes": read_minutes,
        "speaking_time_seconds": speak_seconds,
        "flesch_readability_score": flesch,
        "readability_label": readability_label,
        "hook_score": hook_score,
        "hook_notes": hook_notes or ["Strong, punchy opening line!"],
        "ai_slop_phrases_found": slop_hits,
        "content_craft_score": overall_score,
        "channel_targets": channels,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="ContentMultiplier — Editorial Readability, AI-Slop & 5-Channel Fit Analyzer"
    )
    parser.add_argument("--file", default="", help="Path to a .md or .txt source article/transcript")
    parser.add_argument("--text", default="", help="Inline text to analyze")
    args = parser.parse_args()

    raw = args.text
    if args.file:
        fp = Path(args.file).resolve()
        if not fp.exists():
            print(json.dumps({"error": f"File not found: {fp}"}, indent=2))
            return 2
        raw = fp.read_text(encoding="utf-8", errors="ignore")

    try:
        report = analyze_content(raw)
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
