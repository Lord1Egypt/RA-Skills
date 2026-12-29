#!/usr/bin/env python3
"""
YouTube & Podcast Script, Hook & Retention Curve Analyzer
Zero-dependency, 100% offline creator script retention & pacing analyzer.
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
from typing import Any, Dict, List, Optional


PENALTIES = {
    "CRITICAL": 30,
    "HIGH": 18,
    "MEDIUM": 10,
}

WEAK_HOOK_RE = re.compile(
    r"\b(?:hey\s+guys|welcome\s+back\s+to\s+my\s+channel|in\s+today'?s\s+video|don'?t\s+forget\s+to\s+like|smash\s+that\s+subscribe|before\s+we\s+begin)\b",
    re.IGNORECASE,
)
HOOK_STRENGTH_RE = re.compile(
    r"(?:\?|\b\d+(?:%|x|k|m)?\b|\b(?:mistake|secret|stop|never|lost|cost|why|how|truth|proven|tested)\b)",
    re.IGNORECASE,
)
PATTERN_INTERRUPT_RE = re.compile(
    r"(?:\[(?:B-ROLL|CUT|GRAPHIC|SFX|ZOOM|TEXT|CLIP|MUSIC|CHAPTER)[^\]]*\]|^#{1,3}\s+.+)",
    re.IGNORECASE | re.MULTILINE,
)
OPEN_LOOP_RE = re.compile(
    r"\b(?:in\s+a\s+(?:second|moment|minute)|coming\s+up|here'?s\s+the\s+twist|wait\s+until|the\s+real\s+reason|stick\s+around|but\s+first|later\s+in\s+this)\b",
    re.IGNORECASE,
)
FILLER_SLOP_RE = re.compile(
    r"\b(?:basically|actually|literally|delve\s+into|game[\-\s]changer|tapestry|in\s+conclusion|let'?s\s+dive\s+right\s+in|without\s+further\s+ado)\b",
    re.IGNORECASE,
)
PREMATURE_OUTRO_RE = re.compile(
    r"\b(?:that'?s\s+it\s+for\s+today|thanks\s+for\s+watching|wrap\s+this\s+up|in\s+summary\s+today)\b",
    re.IGNORECASE,
)
CTA_BRIDGE_RE = re.compile(
    r"\b(?:watch\s+this\s+next|click\s+the\s+video|next\s+episode|check\s+out\s+the\s+link|grab\s+the\s+free|comment\s+below)\b",
    re.IGNORECASE,
)


@dataclass
class RetentionFinding:
    rule_id: str
    severity: str
    section: str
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


def _format_mmss(total_seconds: int) -> str:
    mins, secs = divmod(max(0, total_seconds), 60)
    return f"{mins:02d}:{secs:02d}"


def analyze_script(script_text: str, wpm: int = 150) -> Dict[str, Any]:
    findings: List[RetentionFinding] = []
    # Strip bracketed production cues when counting spoken words
    spoken_only = re.sub(r"\[[^\]]+\]", " ", script_text)
    spoken_only = re.sub(r"^#{1,6}\s+.*$", " ", spoken_only, flags=re.MULTILINE)
    words = re.findall(r"[A-Za-z0-9'\-]+", spoken_only)
    word_count = len(words)
    est_seconds = int(round((word_count / max(80, wpm)) * 60))

    # First 30 seconds (~75 words at 150 WPM)
    hook_word_limit = max(40, int(wpm * 0.5))
    hook_text = " ".join(words[:hook_word_limit])

    # RET-001: First-30-Second Hook Strength
    weak_m = WEAK_HOOK_RE.search(hook_text)
    has_hook_trigger = bool(HOOK_STRENGTH_RE.search(hook_text))
    if weak_m or not has_hook_trigger:
        findings.append(
            RetentionFinding(
                rule_id="RET-001",
                severity="CRITICAL",
                section="00:00-00:30 Hook",
                title="Weak opening hook risks steep first-30-second drop-off",
                evidence=f"weak_filler='{weak_m.group(0)}'" if weak_m else "No stakes, number, or curiosity question in first 30s",
                remediation="Cut greetings/subscribe begs; open immediately with a bold claim, specific number, or visual stakes.",
            )
        )

    # RET-002: Pattern Interrupts & Visual Cues
    interrupts = PATTERN_INTERRUPT_RE.findall(script_text)
    expected_interrupts = max(1, word_count // 120) if word_count >= 180 else 0
    if expected_interrupts > 0 and len(interrupts) < expected_interrupts:
        findings.append(
            RetentionFinding(
                rule_id="RET-002",
                severity="HIGH",
                section="Pacing & Visuals",
                title=f"Low pattern-interrupt cadence ({len(interrupts)} cues vs {expected_interrupts} recommended)",
                evidence=f"words={word_count}, cues_found={len(interrupts)}",
                remediation="Insert a [B-ROLL], [GRAPHIC], [CUT], or ## Chapter reset roughly every 30-45 seconds (~100-120 words).",
            )
        )

    # RET-003: Wall-of-Text / Long Monologue Sentences
    sentences = [s.strip() for s in re.split(r"[.!?]+", spoken_only) if len(s.strip().split()) >= 2]
    avg_sent_len = round(sum(len(s.split()) for s in sentences) / len(sentences), 1) if sentences else 0.0
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", script_text) if p.strip()]
    max_para_words = max((len(p.split()) for p in paragraphs), default=0)
    if avg_sent_len > 24.0 or max_para_words > 110:
        findings.append(
            RetentionFinding(
                rule_id="RET-003",
                severity="HIGH",
                section="Readability & Pacing",
                title="Long monologue sentences or dense paragraphs hurt spoken cadence",
                evidence=f"avg_sentence_words={avg_sent_len}, max_paragraph_words={max_para_words}",
                remediation="Keep spoken sentences crisp (10-18 words avg) and break paragraphs every 2-3 sentences.",
            )
        )

    # RET-004: Open Loops & Curiosity Bridges
    loops = OPEN_LOOP_RE.findall(script_text)
    if word_count >= 180 and len(loops) == 0:
        findings.append(
            RetentionFinding(
                rule_id="RET-004",
                severity="MEDIUM",
                section="Mid-Roll Retention",
                title="No open loops or curiosity bridges detected in script",
                evidence="open_loops=0",
                remediation="Plant 1-2 forward curiosity bridges (e.g., 'in a second I'll show the exact mistake that cost...') to hold mid-video viewers.",
            )
        )

    # RET-005: Filler & AI-Slop Phrase Density
    filler_hits = FILLER_SLOP_RE.findall(script_text)
    filler_pct = round((len(filler_hits) / max(1, word_count)) * 100.0, 2)
    if len(filler_hits) >= 3 or filler_pct > 1.2:
        findings.append(
            RetentionFinding(
                rule_id="RET-005",
                severity="MEDIUM",
                section="Script Tightness",
                title=f"High filler or AI-slop phrase density ({len(filler_hits)} hits, {filler_pct}%)",
                evidence=", ".join(sorted({h.lower() for h in filler_hits}))[:80],
                remediation="Strip throat-clearing filler ('basically', 'delve into', 'let's dive right in') for punchy spoken delivery.",
            )
        )

    # RET-006: Premature Outro Sign-Off or Missing Next-Video CTA Bridge
    tail_text = " ".join(words[-max(40, int(wpm * 0.4)):])
    early_body = " ".join(words[:-max(20, int(wpm * 0.15))]) if word_count > 60 else ""
    premature_outro = PREMATURE_OUTRO_RE.search(early_body) or PREMATURE_OUTRO_RE.search(tail_text)
    has_cta = bool(CTA_BRIDGE_RE.search(tail_text))
    if premature_outro or not has_cta:
        findings.append(
            RetentionFinding(
                rule_id="RET-006",
                severity="MEDIUM",
                section="Outro & End-Screen",
                title="Premature outro drop-off signal or missing next-video CTA bridge",
                evidence=f"premature_signoff={bool(premature_outro)}, cta_bridge={has_cta}",
                remediation="Never say 'thanks for watching' early; bridge straight from the final payoff into 'watch this next...' to boost session time.",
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
        verdict = "VIRAL_READY"
    elif score >= 60 and crit_count == 0:
        verdict = "NEEDS_TIGHTENING"
    else:
        verdict = "HIGH_DROP_OFF_RISK"

    # Deterministic predicted retention curve based on rule posture
    r_30s = 78 if not any(f.rule_id == "RET-001" for f in findings) else 52
    r_25 = max(20, r_30s - (8 if len(findings) <= 1 else 16))
    r_50 = max(15, r_25 - (7 if not any(f.rule_id in {"RET-002", "RET-004"} for f in findings) else 15))
    r_75 = max(10, r_50 - (6 if not any(f.rule_id == "RET-003" for f in findings) else 12))
    r_end = max(5, r_75 - (6 if not any(f.rule_id == "RET-006" for f in findings) else 14))

    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "word_count": word_count,
            "wpm": wpm,
            "estimated_runtime": _format_mmss(est_seconds),
            "avg_sentence_words": avg_sent_len,
            "pattern_interrupts": len(interrupts),
            "open_loops": len(loops),
            "retention_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "predicted_retention_curve_pct": {
            "00:00": 100,
            "00:30": r_30s,
            "25_pct": r_25,
            "50_pct": r_50,
            "75_pct": r_75,
            "100_pct": r_end,
        },
        "findings": [asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    c = report["predicted_retention_curve_pct"]
    lines = [
        "# YouTube & Podcast Script Retention Audit",
        "",
        f"- **Retention Score:** **{s['retention_score']} / 100** (`{s['verdict']}`)",
        f"- **Estimated Spoken Runtime:** `{s['estimated_runtime']}` (`{s['word_count']}` words @ `{s['wpm']}` WPM)",
        f"- **Pacing Metrics:** Avg Sentence `{s['avg_sentence_words']}` words | Pattern Interrupts `{s['pattern_interrupts']}` | Open Loops `{s['open_loops']}`",
        "",
        "## Predicted Audience Retention Curve",
        "",
        "| Checkpoint | 00:00 | 00:30 | 25% | 50% | 75% | End |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        f"| **Retention %** | {c['00:00']}% | {c['00:30']}% | {c['25_pct']}% | {c['50_pct']}% | {c['75_pct']}% | {c['100_pct']}% |",
        "",
        "## Retention Findings",
        "",
        "| Rule | Severity | Section | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | — | Script is tight, punchy, and retention-optimized | 0 drop-off traps | Ready to record or generate voiceover. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | {f['section']} | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def build_demo_script() -> str:
    return """## 00:00 Hook
92% of creators lose half their viewers in the first 30 seconds because of one silent editing mistake.
[CUT TO RETENTION GRAPH]
I tested 50 scripts last month, and in a second I will show the exact 3-line hook formula that doubled our 30-second retention.

## 00:45 The Core Breakdown
Most intros waste time saying hello and begging for subscribers.
[B-ROLL: VIEWER CLICKING AWAY]
Instead, confirm the click immediately. Show the stakes. Open a curiosity loop before explaining step one.

## 01:30 The Pattern Interrupt Rule
Every 35 seconds, your viewer's brain resets.
[GRAPHIC: 35-SECOND TIMER]
Add a visual cut, a clean chart, or a quick story shift. Coming up next is the outro trick that keeps people binge-watching your channel.

## 02:15 The Seamless Outro Bridge
Never tell viewers the video is ending. Bridge directly from the payoff into the next problem they need to solve.
[TEXT OVERLAY: NEXT VIDEO CARD]
Now that your hook is locked in, watch this next breakdown on thumbnail contrast so people actually click in the first place.
"""


def run_self_test() -> int:
    print("[-] Running YouTube & Podcast Script Retention Analyzer Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: High-Retention Tight Script -> VIRAL_READY (100/100)
        demo_p = tmp_dir / "good_script.md"
        demo_p.write_text(build_demo_script(), encoding="utf-8")
        ok_rep = analyze_script(demo_p.read_text(encoding="utf-8"), wpm=150)
        assert ok_rep["summary"]["verdict"] == "VIRAL_READY" and ok_rep["summary"]["retention_score"] == 100
        print(f"  [1] High-Retention Tight Script : PASS (Score: 100, Runtime: {ok_rep['summary']['estimated_runtime']})")

        # Test 2: Weak Filler-Heavy Monologue -> HIGH_DROP_OFF_RISK triggering RET-001..RET-006
        bad_script = (
            "Hey guys welcome back to my channel in today's video don't forget to like and subscribe "
            "before we begin because we are going to basically delve into a game-changer tapestry "
            "and let's dive right in without further ado so you can actually understand every single "
            "long winding detail inside one giant uninterrupted paragraph that keeps going and going "
            "without any cuts or breaks or visual cues or pauses or curiosity loops for your audience "
            "who are literally staring at a static talking head waiting for something interesting to "
            "happen while we ramble on through more generic filler words and repeat ourselves over "
            "and over again until finally we reach the end where we say that's it for today and "
            "thanks for watching everyone see you next time."
        )
        # Repeat body once to ensure word_count > 180 for mid-roll rules
        bad_script = bad_script + " " + " ".join(["more filler words keep rambling on"] * 22) + " that's it for today thanks for watching."
        bad_rep = analyze_script(bad_script, wpm=150)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "HIGH_DROP_OFF_RISK"
        assert {"RET-001", "RET-002", "RET-003", "RET-004", "RET-005", "RET-006"}.issubset(rules)
        print(f"  [2] Drop-Off & Slop Risk Gate   : PASS (Score: {bad_rep['summary']['retention_score']}, Rules: {sorted(rules)})")

        # Test 3: Retention Curve Prediction Comparison (Good > Bad at 00:30 and End)
        assert ok_rep["predicted_retention_curve_pct"]["00:30"] > bad_rep["predicted_retention_curve_pct"]["00:30"]
        assert ok_rep["predicted_retention_curve_pct"]["100_pct"] > bad_rep["predicted_retention_curve_pct"]["100_pct"]
        print("  [3] Retention Curve Prediction  : PASS (Good 78% vs Bad 52% at 00:30)")

        # Test 4: Markdown Audit Report Rendering
        md = render_markdown(bad_rep)
        assert "Predicted Audience Retention Curve" in md and "RET-001" in md
        print(f"  [4] Markdown Retention Report   : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(demo_p).name == "good_script.md"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="script-retention-analyzer",
        description="Zero-dependency offline YouTube & Podcast Script, Hook & Retention Curve Analyzer.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-demo", help="Scaffold a high-retention demo script")
    p_init.add_argument("--out", required=True, help="Output Markdown script path")

    p_an = sub.add_parser("analyze", help="Analyze a YouTube or podcast script for retention & pacing")
    p_an.add_argument("--script", required=True, help="Path to script .md or .txt file")
    p_an.add_argument("--wpm", type=int, default=150, help="Spoken words per minute (default 150)")
    p_an.add_argument("--out", help="Optional JSON report output path")
    p_an.add_argument("--md", help="Optional Markdown report output path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-demo":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(build_demo_script(), encoding="utf-8")
        print(f"[+] Created demo script: {out_p}")
        return 0

    if args.command == "analyze":
        text = _ensure_safe_file(pathlib.Path(args.script)).read_text(encoding="utf-8")
        rep = analyze_script(text, wpm=args.wpm)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "HIGH_DROP_OFF_RISK" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
