#!/usr/bin/env python3
"""
UI-Craft Pro — Local-First Anti-Slop Frontend & WCAG 2.1 Contrast Auditor (Zero Dependencies)

1. Calculates exact WCAG 2.1 color contrast ratios (AA / AAA) for any hex color pair.
2. Audits HTML, CSS, JSX, and TSX files for accessibility issues (missing alt, div onClick),
   mobile 390px overflow hazards, placeholder lorem ipsum text, and generic AI-slop defaults.

Usage:
  python scripts/ui_audit.py --path .
  python scripts/ui_audit.py --contrast "#f8fafc" "#0f172a"
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

SKIP_DIRS = {
    ".git",
    "node_modules",
    ".next",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    "out",
    ".turbo",
}

UI_EXTS = {".jsx", ".tsx", ".html", ".css"}
HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6}|[0-9a-fA-F]{3})$")
IMG_NO_ALT_RE = re.compile(r"<img\b(?![^>]*\balt=)[^>]*>", re.IGNORECASE)
DIV_ONCLICK_RE = re.compile(r"<div\b[^>]*\bonClick\s*=", re.IGNORECASE)
WIDE_PX_RE = re.compile(r"\b(?:min-w|w)-\[(?:[4-9]\d\d|\d{4,})px\]")
PLACEHOLDER_RE = re.compile(r"\b(?:lorem ipsum|dolor sit amet|acme corp|todo: replace)\b", re.IGNORECASE)

PENALTIES = {"HIGH": 12, "MEDIUM": 6, "LOW": 3}
ORDER = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}


def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    m = HEX_RE.match(hex_color.strip())
    if not m:
        raise ValueError(f"Invalid hex color: {hex_color!r} (expected #RRGGBB or #RGB)")
    raw = m.group(1)
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    return int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)


def _relative_luminance(rgb: Tuple[int, int, int]) -> float:
    def _channel(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def check_wcag_contrast(fg_hex: str, bg_hex: str) -> Dict[str, Any]:
    l1 = _relative_luminance(_hex_to_rgb(fg_hex))
    l2 = _relative_luminance(_hex_to_rgb(bg_hex))
    lighter, darker = max(l1, l2), min(l1, l2)
    ratio = round((lighter + 0.05) / (darker + 0.05), 2)
    return {
        "foreground": fg_hex,
        "background": bg_hex,
        "contrast_ratio": ratio,
        "wcag_aa_normal_text": ratio >= 4.5,
        "wcag_aa_large_text": ratio >= 3.0,
        "wcag_aaa_normal_text": ratio >= 7.0,
        "verdict": (
            "AAA_EXCELLENT"
            if ratio >= 7.0
            else ("AA_PASS" if ratio >= 4.5 else ("LARGE_TEXT_ONLY" if ratio >= 3.0 else "FAIL_LOW_CONTRAST"))
        ),
    }


def audit_ui_directory(target_path: str) -> Dict[str, Any]:
    root = Path(target_path).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Target path does not exist: {root}")

    findings: List[Dict[str, Any]] = []
    files_scanned = 0
    has_css_vars = False
    has_overflow_guard = False
    globals_css_found = False

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            fp = Path(dirpath) / fname
            if fp.suffix.lower() not in UI_EXTS or fp.name == "ui_audit.py":
                continue
            try:
                text = fp.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            files_scanned += 1
            rel = fp.relative_to(root).as_posix()

            if fp.suffix.lower() == ".css":
                if "--" in text:
                    has_css_vars = True
                if "overflow-x: hidden" in text.replace(" ", "").lower().replace("overflow-x:hidden", "overflow-x: hidden"):
                    has_overflow_guard = True
                if fp.name.lower() == "globals.css":
                    globals_css_found = True

            for lineno, line in enumerate(text.splitlines(), start=1):
                if IMG_NO_ALT_RE.search(line):
                    findings.append(
                        {
                            "rule_id": "A11Y-001",
                            "severity": "HIGH",
                            "title": "<img> element missing alt attribute",
                            "file": rel,
                            "line": lineno,
                            "fix": 'Add a descriptive alt="..." (or alt="" for decorative images).',
                        }
                    )
                if DIV_ONCLICK_RE.search(line) and "role=" not in line:
                    findings.append(
                        {
                            "rule_id": "A11Y-002",
                            "severity": "MEDIUM",
                            "title": "Clickable <div> without keyboard/button semantics",
                            "file": rel,
                            "line": lineno,
                            "fix": "Replace clickable <div> with a semantic <button type='button'> for keyboard accessibility.",
                        }
                    )
                if WIDE_PX_RE.search(line):
                    findings.append(
                        {
                            "rule_id": "MOB-001",
                            "severity": "HIGH",
                            "title": "Fixed wide pixel width risks 390px mobile horizontal overflow",
                            "file": rel,
                            "line": lineno,
                            "fix": "Use responsive max-w-* and w-full classes instead of rigid 400px+ fixed widths.",
                        }
                    )
                if PLACEHOLDER_RE.search(line):
                    findings.append(
                        {
                            "rule_id": "SLOP-001",
                            "severity": "MEDIUM",
                            "title": "Placeholder / Lorem Ipsum copy left in UI",
                            "file": rel,
                            "line": lineno,
                            "fix": "Replace generic placeholder copy with honest, domain-specific text.",
                        }
                    )

    if globals_css_found and not has_overflow_guard:
        findings.append(
            {
                "rule_id": "MOB-002",
                "severity": "MEDIUM",
                "title": "globals.css is missing overflow-x: hidden mobile guard",
                "file": "globals.css",
                "line": 1,
                "fix": "Add `overflow-x: hidden; max-width: 100vw;` to html/body in globals.css.",
            }
        )

    if files_scanned > 0 and not has_css_vars:
        findings.append(
            {
                "rule_id": "SLOP-002",
                "severity": "LOW",
                "title": "No CSS design tokens (--variables) detected for Light/Dark theming",
                "file": "globals.css",
                "line": 1,
                "fix": "Define semantic :root CSS variables (--bg, --surface, --text, --accent) for cohesive theming.",
            }
        )

    findings.sort(key=lambda x: (ORDER.get(x["severity"], 9), x["file"], x["line"]))
    counts = {
        "HIGH": sum(1 for f in findings if f["severity"] == "HIGH"),
        "MEDIUM": sum(1 for f in findings if f["severity"] == "MEDIUM"),
        "LOW": sum(1 for f in findings if f["severity"] == "LOW"),
    }
    penalty = (
        counts["HIGH"] * PENALTIES["HIGH"]
        + counts["MEDIUM"] * PENALTIES["MEDIUM"]
        + counts["LOW"] * PENALTIES["LOW"]
    )
    score = max(0, 100 - penalty)
    verdict = (
        "AWARD_READY"
        if score >= 88 and counts["HIGH"] == 0
        else ("NEEDS_POLISH" if score >= 65 else "AI_SLOP_DETECTED")
    )

    return {
        "target": str(root),
        "files_scanned": files_scanned,
        "ui_craft_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings[:40],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="UI-Craft Pro — Anti-Slop Frontend & WCAG 2.1 Contrast Auditor"
    )
    parser.add_argument("--path", default="", help="Frontend directory to audit")
    parser.add_argument(
        "--contrast",
        nargs=2,
        metavar=("FG_HEX", "BG_HEX"),
        help="Check exact WCAG 2.1 contrast ratio between two hex colors",
    )
    args = parser.parse_args()

    out: Dict[str, Any] = {}
    if args.contrast:
        out["wcag_contrast"] = check_wcag_contrast(args.contrast[0], args.contrast[1])
    if args.path:
        out["ui_audit"] = audit_ui_directory(args.path)
    if not out:
        out["ui_audit"] = audit_ui_directory(".")

    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
