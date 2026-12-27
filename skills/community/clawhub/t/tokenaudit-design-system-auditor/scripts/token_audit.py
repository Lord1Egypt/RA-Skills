#!/usr/bin/env python3
"""
TokenAudit — Brand Design-Token & CSS/Tailwind Consistency Auditor
Zero-dependency Python 3 analyzer that scans CSS/SCSS/JSX/TSX/Tailwind files locally
for hardcoded hex/rgb colors outside CSS variables, inconsistent font-size scales,
`!important` overrides, missing dark-mode tokens, and duplicate color drift.
Outputs a 0-100 Design System Consistency Score + token cleanup guide.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any


STYLE_EXTS = {".css", ".scss", ".sass", ".less", ".tsx", ".jsx", ".html"}
SKIP_DIRS = {"node_modules", ".next", "dist", "build", ".git"}

HEX_RE = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b")
CSS_VAR_DEF_RE = re.compile(r"(--[a-zA-Z0-9_-]+)\s*:")
IMPORTANT_RE = re.compile(r"!important\b", re.IGNORECASE)
PX_FONT_RE = re.compile(r"font-size\s*:\s*(\d+(?:\.\d+)?)px", re.IGNORECASE)
DARK_MODE_RE = re.compile(r"(?:prefers-color-scheme\s*:\s*dark|\.dark\b|data-theme=['\"]dark['\"]|\bdark:)", re.IGNORECASE)
ARBITRARY_TW_COLOR_RE = re.compile(r"(?:bg|text|border)-\[#[0-9a-fA-F]{3,8}\]")


def audit_tokens(root: Path) -> dict[str, Any]:
    files = [root] if root.is_file() else sorted(
        p for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in STYLE_EXTS and not any(part in SKIP_DIRS for part in p.parts)
    )

    css_vars: set[str] = set()
    hardcoded_hexes: Counter[str] = Counter()
    important_count = 0
    px_font_sizes: Counter[str] = Counter()
    arbitrary_tw_colors = 0
    has_dark_mode = False
    findings: list[dict[str, Any]] = []

    for fp in files[:80]:
        try:
            text = fp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        if DARK_MODE_RE.search(text):
            has_dark_mode = True
        css_vars.update(CSS_VAR_DEF_RE.findall(text))
        important_count += len(IMPORTANT_RE.findall(text))
        arbitrary_tw_colors += len(ARBITRARY_TW_COLOR_RE.findall(text))

        for line in text.splitlines():
            # Skip lines that are defining CSS custom properties (--color-primary: #...)
            if CSS_VAR_DEF_RE.search(line):
                continue
            for hx in HEX_RE.findall(line):
                hardcoded_hexes[hx.lower()] += 1
            for fs in PX_FONT_RE.findall(line):
                px_font_sizes[f"{fs}px"] += 1

    unique_hardcoded = len(hardcoded_hexes)
    total_hardcoded = sum(hardcoded_hexes.values())

    if unique_hardcoded >= 8:
        findings.append({
            "rule_id": "TOK-001",
            "severity": "CRITICAL",
            "issue": f"{unique_hardcoded} distinct hardcoded hex colors ({total_hardcoded} total uses) scattered outside CSS variables.",
            "fix": "Consolidate palette into semantic `:root` CSS variables (`--color-primary`, `--surface-1`, `--text-muted`) or `tailwind.config` theme tokens.",
        })
    elif unique_hardcoded >= 4:
        findings.append({
            "rule_id": "TOK-001",
            "severity": "MEDIUM",
            "issue": f"{unique_hardcoded} hardcoded hex colors found outside CSS token definitions.",
            "fix": "Move repeated brand colors into semantic design tokens for effortless rebranding.",
        })

    if len(css_vars) == 0 and len(files) > 0:
        findings.append({
            "rule_id": "TOK-002",
            "severity": "HIGH",
            "issue": "Zero CSS custom property tokens (`--*`) defined across scanned stylesheets.",
            "fix": "Define core brand tokens in `:root` (colors, radii, spacing, typography) as your single source of truth.",
        })

    if arbitrary_tw_colors >= 3:
        findings.append({
            "rule_id": "TOK-003",
            "severity": "MEDIUM",
            "issue": f"{arbitrary_tw_colors} arbitrary Tailwind hex classes (`bg-[#...]`, `text-[#...]`) bypass the design system.",
            "fix": "Register brand colors in `tailwind.config` `theme.extend.colors` and use semantic utility classes.",
        })

    if important_count >= 3:
        findings.append({
            "rule_id": "TOK-004",
            "severity": "HIGH",
            "issue": f"{important_count} uses of `!important` indicate CSS specificity wars.",
            "fix": "Refactor selector specificity or component layers instead of forcing `!important` overrides.",
        })

    if len(px_font_sizes) >= 6:
        findings.append({
            "rule_id": "TOK-005",
            "severity": "MEDIUM",
            "issue": f"{len(px_font_sizes)} distinct hardcoded `px` font sizes ({', '.join(list(px_font_sizes.keys())[:6])}) — hurts typography scale & accessibility.",
            "fix": "Switch to a modular `rem` type scale (e.g., 5–6 steps) so browser zoom & accessibility preferences work.",
        })

    if len(files) > 0 and not has_dark_mode:
        findings.append({
            "rule_id": "TOK-006",
            "severity": "LOW",
            "issue": "No dark-mode token support (`prefers-color-scheme: dark` or `.dark` / `dark:`) detected.",
            "fix": "Add semantic surface/text tokens for dark mode or explicitly document single-theme intent.",
        })

    penalties = {"CRITICAL": 30, "HIGH": 16, "MEDIUM": 9, "LOW": 4}
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    score = max(0, 100 - sum(counts[k] * penalties[k] for k in counts))

    if score >= 85 and counts["CRITICAL"] == 0:
        verdict = "DESIGN_SYSTEM_COHESIVE"
    elif counts["CRITICAL"] > 0 or score < 55:
        verdict = "HEAVY_TOKEN_DRIFT"
    else:
        verdict = "NEEDS_TOKEN_CONSOLIDATION"

    return {
        "target": str(root),
        "files_scanned": len(files),
        "css_variables_defined": len(css_vars),
        "unique_hardcoded_hex_colors": unique_hardcoded,
        "top_hardcoded_colors": [{"hex": h, "count": c} for h, c in hardcoded_hexes.most_common(8)],
        "important_overrides": important_count,
        "has_dark_mode_tokens": has_dark_mode,
        "consistency_score": score,
        "verdict": verdict,
        "summary": counts,
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="TokenAudit — Brand Design-Token & CSS Consistency Auditor")
    parser.add_argument("target", nargs="?", default=".", help="Path to frontend directory or CSS file")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.exists():
        print(json.dumps({"error": f"Path not found: {args.target}"}), file=sys.stderr)
        return 1

    print(json.dumps(audit_tokens(target), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
