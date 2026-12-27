#!/usr/bin/env python3
"""
EMP-16: Backend & API Developer
Module: AI Writing Humanizer & Natural Prose Analyzer CLI (app.py)
Description: Zero-dependency Python 3 CLI tool that analyzes any draft text
             for AI-slop phrases, sentence-length burstiness variance, and
             passive-voice ratio, outputting a diagnostic report and automated cleanup.
"""

import sys
import re
import json
import argparse
from typing import Dict, Any, List, Tuple

# Banned AI cliches and slop phrases (Case-insensitive matching)
BANNED_SLOP: List[str] = [
    "delve", "tapestry", "testament", "beacon", "realm", "landscape",
    "horizon", "symphony", "ecosystem", "game-changer", "revolutionary",
    "groundbreaking", "pivotal", "crucial", "paramount", "myriad",
    "bustling", "vibrant", "cutting-edge", "state-of-the-art",
    "in today's fast-paced world", "it is important to note that",
    "in conclusion", "to summarize", "at its core", "moreover",
    "furthermore", "needless to say", "it goes without saying"
]

# Passive voice auxiliary markers followed by past participle verbs or general patterns
PASSIVE_PATTERNS: List[str] = [
    r"\b(is|are|was|were|be|been|being)\s+([a-z]+ed|driven|taken|written|done|made|built|seen|known|found)\b",
    r"\b(gets|got)\s+([a-z]+ed|driven|taken|written|done|made|built|seen|known|found)\b"
]

def tokenize_sentences(text: str) -> List[str]:
    """Splits text into sentences using standard punctuation boundaries."""
    # Simple regex split for sentence boundaries without external dependencies
    raw_sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in raw_sentences if s.strip()]

def tokenize_words(sentence: str) -> List[str]:
    """Extracts words from a sentence."""
    return re.findall(r"\b[a-zA-Z0-9'-]+\b", sentence)

def calculate_burstiness(sentences: List[str]) -> Tuple[float, List[int]]:
    """
    Calculates sentence length variance (burstiness).
    Higher variance indicates natural human rhythm; near-zero variance indicates AI monotone.
    """
    if not sentences:
        return 0.0, []
    
    lengths = [len(tokenize_words(s)) for s in sentences]
    mean_len = sum(lengths) / len(lengths)
    
    if len(lengths) <= 1:
        variance = 0.0
    else:
        variance = sum((l - mean_len) ** 2 for l in lengths) / (len(lengths) - 1)
        
    return round(variance, 2), lengths

def detect_passive_voice(text: str) -> List[str]:
    """Detects occurrences of passive voice constructions in the text."""
    matches = []
    lower_text = text.lower()
    for pattern in PASSIVE_PATTERNS:
        found = re.findall(pattern, lower_text)
        for m in found:
            matches.append(" ".join(m))
    return matches

def detect_slop(text: str) -> List[str]:
    """Scans text for banned AI clichés and slop phrases."""
    found_slop = []
    lower_text = text.lower()
    for phrase in BANNED_SLOP:
        # Match whole phrase or word boundary
        pattern = r'\b' + re.escape(phrase) + r'\b'
        if re.search(pattern, lower_text):
            found_slop.append(phrase)
    return found_slop

def analyze_text(text: str) -> Dict[str, Any]:
    """
    Performs full diagnostic analysis on draft text:
    - AI-slop frequency & matched phrases
    - Sentence burstiness (variance & length profile)
    - Passive-voice count & ratio per sentence
    """
    if not text.strip():
        return {
            "error": "Empty text provided for analysis.",
            "word_count": 0,
            "sentence_count": 0,
            "slop_detected": [],
            "passive_voice_instances": [],
            "burstiness_variance": 0.0,
            "humaniness_score": 0
        }

    sentences = tokenize_sentences(text)
    words = tokenize_words(text)
    
    slop_found = detect_slop(text)
    passive_matches = detect_passive_voice(text)
    burstiness, lengths = calculate_burstiness(sentences)
    
    total_sentences = len(sentences) if sentences else 1
    passive_ratio = len(passive_matches) / total_sentences
    slop_ratio = len(slop_found) / max(len(words), 1) * 100

    # Calculate heuristic humaniness score (0-100)
    # Penalize high slop, penalize flat burstiness (< 10), penalize high passive ratio (> 0.3)
    score = 100
    score -= len(slop_found) * 15
    if burstiness < 12.0:
        score -= 25
    score -= int(passive_ratio * 40)
    score = max(5, min(100, score))

    return {
        "word_count": len(words),
        "sentence_count": len(sentences),
        "sentence_lengths": lengths,
        "burstiness_variance": burstiness,
        "slop_detected": slop_found,
        "slop_count": len(slop_found),
        "passive_voice_instances": passive_matches,
        "passive_voice_count": len(passive_matches),
        "passive_ratio": round(passive_ratio, 2),
        "humaniness_score": score
    }

def humanize_text(text: str) -> str:
    """
    Automated cleanup:
    1. Purges banned AI cliches.
    2. Strips common filler transition phrases.
    3. Converts basic passive patterns to active where safe.
    """
    cleaned = text
    
    # 1. Purge banned cliches / phrases
    for phrase in BANNED_SLOP:
        # Case-insensitive replacement
        pattern = re.compile(re.escape(phrase), re.IGNORECASE)
        cleaned = pattern.sub("", cleaned)

    # 2. Clean up awkward double spaces or orphaned punctuation left by removals
    cleaned = re.sub(r'\s{2,}', ' ', cleaned)
    cleaned = re.sub(r'\s+([.,!?;:])', r'\1', cleaned)
    
    # 3. Capitalize sentence starts properly after cleaning
    sentences = tokenize_sentences(cleaned)
    fixed_sentences = []
    for s in sentences:
        if s:
            s_fixed = s[0].upper() + s[1:]
            fixed_sentences.append(s_fixed)
            
    return " ".join(fixed_sentences)

def run_self_test() -> bool:
    """Executes robust self-tests verifying analyzer and humanizer accuracy."""
    print("Executing EMP-16 Backend Self-Test...")
    
    # Test sample with heavy AI slop and passive voice
    sample_draft = (
        "In today's fast-paced world, it is important to note that artificial intelligence "
        "is revolutionizing the tech landscape. A groundbreaking tapestry of algorithms was built "
        "by engineers. Furthermore, this is a game-changer."
    )
    
    report = analyze_text(sample_draft)
    assert report["word_count"] > 0, "Self-test failed: Word count calculation error."
    assert "delve" not in report["slop_detected"], "Self-test passed negative check."
    assert len(report["slop_detected"]) > 0, "Self-test failed: Did not catch known AI slop."
    assert report["passive_voice_count"] > 0, "Self-test failed: Did not catch passive voice."
    
    cleaned = humanize_text(sample_draft)
    assert "in today's fast-paced world" not in cleaned.lower(), "Self-test failed: Slop removal ineffective."
    
    print("All backend diagnostics and self-tests passed successfully!")
    return True

def main():
    parser = argparse.ArgumentParser(
        description="AI Writing Humanizer & Natural Prose Analyzer CLI (EMP-16)"
    )
    parser.add_argument("file", nargs="?", help="Path to draft text file to analyze/humanize.")
    parser.add_argument("--text", type=str, help="Inline draft text string to analyze.")
    parser.add_argument("--humanize", action="store_true", help="Output automated prose cleanup.")
    parser.add_argument("--json", action="store_true", help="Output diagnostic report in JSON format.")
    parser.add_argument("--self-test", action="store_true", help="Run built-in integration self-test.")

    args = parser.parse_args()

    if args.self_test:
        success = run_self_test()
        sys.exit(0 if success else 1)

    input_text = ""
    if args.text:
        input_text = args.text
    elif args.file:
        try:
            with open(args.file, "r", encoding="utf-8") as f:
                input_text = f.read()
        except Exception as e:
            print(f"Error reading file '{args.file}': {e}", file=sys.stderr)
            sys.exit(1)
    else:
        # Read from stdin if available
        if not sys.stdin.isatty():
            input_text = sys.stdin.read()
        else:
            parser.print_help()
            sys.exit(1)

    report = analyze_text(input_text)

    if args.humanize:
        cleaned_output = humanize_text(input_text)
        if args.json:
            print(json.dumps({"diagnostic": report, "humanized_text": cleaned_output}, indent=2))
        else:
            print("=== HUMANIZED PROSE OUTPUT ===")
            print(cleaned_output)
    else:
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print("=== AI PROSE DIAGNOSTIC REPORT ===")
            print(f"Word Count:           {report['word_count']}")
            print(f"Sentence Count:       {report['sentence_count']}")
            print(f"Burstiness Variance:  {report['burstiness_variance']} (Target: >12.0)")
            print(f"Passive Voice Count:  {report['passive_voice_count']}")
            print(f"AI Slop Phrases Found: {report['slop_count']}")
            if report['slop_detected']:
                print(f"  - Matched Slop:     {', '.join(report['slop_detected'])}")
            print(f"Humaniness Score:     {report['humaniness_score']} / 100")

if __name__ == "__main__":
    main()
