#!/usr/bin/env python3
"""Check AI generation prompt detail floor (unrestricted max length) and block Higgsfield product leaks."""

import argparse
import json
import re
import sys
from pathlib import Path

HIGGSFIELD_BANNED_RE = re.compile(
    r"\b(higgsfield|soul\s*2\.?0?|soul\s*cinema|soul\s*id|ai\s*cast|cinema\s*studio\s*ai\s*cast)\b",
    re.I,
)

# Mask explicit negation/prohibition clauses before scanning for baked-in transitions
BAKED_TRANSITION_NEGATION_RE = re.compile(
    r"(?i)(?:\b(?:no|without|never|avoid|forbid|prohibit|strictly\s+prohibit|do\s+not\s+use|zero)\b[^.;!?\n]*)"
)
BAKED_TRANSITION_RE = re.compile(
    r"(?i)(?:\bfade\s*(?:in|out|to\s*black|from\s*black)\b|\bfade[\s-]*in[\s/-]*out\b|"
    r"\bdip\s*to\s*black\b|\bcross[\s-]*dissolve\b|\bsoft\s*black\s*dissolve\b|"
    r"\bblack\s*(?:screen|frame)?\s*(?:dissolve|fade|transition)\b|"
    r"\bdissolve\s*(?:to|into\s*black|transition|in|out)\b|"
    r"\bwipe\s*transition\b|\bflash\s*transition\b|\bblur\s*transition\b|\btransition\s*effect\b)"
)

# Detail floors: (optimal_min, optimal_max=None, hard_cap=None) — unrestricted upper character length
BUDGETS = {
    "zh": {
        "seedance2.5": (900, None, None),
        "magi2": (900, None, None),
        "kling4": (500, None, None),
        "minimax_h3": (450, None, None),
        "veo3.1": (350, None, None),
        "sora2": (350, None, None),
        "runway4.5": (150, None, None),
        "seedream5.5": (250, None, None),
        "nbp": (250, None, None),
        "midjourney": (200, None, None),
        "gpt_image_2.6": (180, None, None),
        "flux2": (250, None, None),
        "suno": (90, None, None),
        "suno_compact": (50, None, None),
        "udio": (90, None, None),
        "acting_master": (220, None, None),
        "acting_scene": (90, None, None),
        "acting_voice": (35, None, None),
    },
    "en": {
        "seedance2.5": (1500, None, None),
        "magi2": (1500, None, None),
        "kling4": (900, None, None),
        "minimax_h3": (900, None, None),
        "veo3.1": (600, None, None),
        "sora2": (600, None, None),
        "runway4.5": (300, None, None),
        "seedream5.5": (450, None, None),
        "nbp": (450, None, None),
        "midjourney": (350, None, None),
        "gpt_image_2.6": (350, None, None),
        "flux2": (450, None, None),
        "suno": (180, None, None),
        "suno_compact": (100, None, None),
        "udio": (180, None, None),
        "acting_master": (650, None, None),
        "acting_scene": (280, None, None),
        "acting_voice": (100, None, None),
    },
}


def find_higgsfield_leaks(text: str) -> list[str]:
    return sorted({m.group(0) for m in HIGGSFIELD_BANNED_RE.finditer(text or "")})


def find_baked_transition_violations(text: str) -> list[str]:
    """Detect non-negated transition, dissolve, black-frame, or fade directives in AI video prompts."""
    if not text:
        return []
    masked = BAKED_TRANSITION_NEGATION_RE.sub(" ", text)
    return sorted({m.group(0) for m in BAKED_TRANSITION_RE.finditer(masked)})


def evaluate_budget(text: str, platform: str, lang: str = "en") -> dict:
    clean = text.strip()
    char_count = len(clean)
    word_count = len(clean.split()) if clean else 0
    if lang not in BUDGETS or platform not in BUDGETS[lang]:
        raise ValueError(f"Unsupported platform '{platform}' or language '{lang}'.")
    opt_min, opt_max, hard_cap = BUDGETS[lang][platform]

    brand_leaks = find_higgsfield_leaks(clean)
    if brand_leaks:
        status = "FAIL_BRAND_LEAK"
        advice = (
            f"Forbidden Higgsfield platform identifier(s) detected in deliverable {brand_leaks}. "
            "Remove immediately!"
        )
    elif char_count < opt_min:
        status = "WARN_UNDER_OPTIMAL"
        advice = (
            f"Below the recommended detail floor ({opt_min} chars). "
            "Verify that camera choreography, micro-acting beats, prop-state continuity, and lighting physics locks were not stripped."
        )
    else:
        status = "PASS"
        advice = "Character count satisfies the full-detail floor (no upper character cap) with zero banned-term leaks."

    return {
        "platform": platform,
        "lang": lang,
        "char_count": char_count,
        "word_count": word_count,
        "optimal_range": [opt_min, opt_max],
        "hard_cap": hard_cap,
        "brand_leaks": brand_leaks,
        "status": status,
        "advice": advice,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check prompt detail floor (unlimited upper length) and Higgsfield sanitization."
    )
    parser.add_argument("--platform", required=True, choices=sorted(BUDGETS["en"].keys()))
    parser.add_argument("--lang", default="en", choices=["zh", "en"])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--file", help="Path to prompt text file")
    group.add_argument("--text", help="Prompt string passed directly")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    text = Path(args.file).read_text(encoding="utf-8") if args.file else args.text
    res = evaluate_budget(text, args.platform, args.lang)

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(
            f"[{res['status']}] {res['platform']} ({res['lang']}) | chars={res['char_count']} "
            f"| min_floor={res['optimal_range'][0]} | hard_cap=unlimited"
        )
        print(f"Advice: {res['advice']}")

    return 1 if res["status"].startswith("FAIL") else 0


if __name__ == "__main__":
    sys.exit(main())
