#!/usr/bin/env python3
"""
SprintPilot — Meeting Transcript to Action-Items, Decisions, Risks & Sprint Tickets Extractor
Zero-dependency Python 3 NLP-heuristic engine that parses raw Zoom/Meet/Teams/Slack
transcripts (.txt/.md) locally, extracts explicit action items with inferred owners
and deadlines, key decisions, open blockers/risks, and generates structured sprint ticket
payloads with a 0-100 Meeting Clarity Score.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


SPEAKER_LINE_RE = re.compile(r"^(?:\[\d{1,2}:\d{2}(?::\d{2})?\]\s*)?([A-Z][a-zA-Z0-9 ._-]{1,28}):\s+(.+)$")
ACTION_RE = re.compile(
    r"\b(will|i'll|we need to|action item|todo|to-do|please|can you|let's|make sure to|follow up|assign|ship|fix|send|prepare|update|create|deploy|review)\b",
    re.IGNORECASE,
)
DECISION_RE = re.compile(
    r"\b(decided|agreed|approved|confirmed|we're going with|finalized|locked in|greenlit|let's go with)\b",
    re.IGNORECASE,
)
RISK_RE = re.compile(
    r"\b(blocked|blocker|risk|concern|delay|slip|waiting on|dependency|bottleneck|issue|cannot proceed|overdue)\b",
    re.IGNORECASE,
)
DEADLINE_RE = re.compile(
    r"\b(today|tomorrow|eod|eow|by\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|next week|\w+\s+\d{1,2}|\d{4}-\d{2}-\d{2})|this friday|next sprint)\b",
    re.IGNORECASE,
)
OWNER_MENTION_RE = re.compile(r"@([A-Za-z][A-Za-z0-9_-]{1,24})|\b([A-Z][a-z]+)\s+(?:will|to|can you|please)\b")


def extract_meeting(text: str) -> dict[str, Any]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    speakers: set[str] = set()
    action_items: list[dict[str, Any]] = []
    decisions: list[dict[str, str]] = []
    risks: list[dict[str, str]] = []

    for idx, line in enumerate(lines, 1):
        speaker = "Unassigned"
        utterance = line
        m = SPEAKER_LINE_RE.match(line)
        if m:
            speaker = m.group(1).strip()
            utterance = m.group(2).strip()
            speakers.add(speaker)

        if DECISION_RE.search(utterance):
            decisions.append({"line": idx, "speaker": speaker, "decision": utterance[:220]})

        if RISK_RE.search(utterance):
            risks.append({"line": idx, "speaker": speaker, "risk": utterance[:220]})

        if ACTION_RE.search(utterance):
            owner = speaker
            om = OWNER_MENTION_RE.search(utterance)
            if om:
                owner = om.group(1) or om.group(2) or speaker
            dm = DEADLINE_RE.search(utterance)
            due = dm.group(0) if dm else "TBD"
            priority = "P1" if RISK_RE.search(utterance) or due.lower() in ("today", "eod", "tomorrow") else "P2"
            action_items.append({
                "ticket_id": f"SPR-{len(action_items) + 1:03d}",
                "owner": owner,
                "due": due,
                "priority": priority,
                "task": utterance[:220],
                "source_line": idx,
            })

    # Compute 0-100 Meeting Clarity Score
    total_actions = len(action_items)
    actions_with_owner = sum(1 for a in action_items if a["owner"] != "Unassigned")
    actions_with_due = sum(1 for a in action_items if a["due"] != "TBD")

    score = 50
    if total_actions > 0:
        score += 20
        score += int(15 * (actions_with_owner / total_actions))
        score += int(15 * (actions_with_due / total_actions))
    elif decisions:
        score += 25
    if risks and total_actions == 0:
        score -= 15
    score = max(0, min(100, score))

    verdict = "EXECUTION_READY" if score >= 80 else ("MISSING_OWNERS_OR_DATES" if score >= 55 else "VAGUE_MEETING_NOTES")

    return {
        "lines_processed": len(lines),
        "participants": sorted(speakers),
        "clarity_score": score,
        "verdict": verdict,
        "counts": {
            "action_items": total_actions,
            "decisions": len(decisions),
            "risks_blockers": len(risks),
            "missing_due_dates": total_actions - actions_with_due,
        },
        "decisions": decisions,
        "risks_blockers": risks,
        "sprint_tickets": action_items,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="SprintPilot — Meeting Transcript to Action-Items & Tickets Extractor")
    parser.add_argument("file", help="Path to meeting transcript (.txt or .md)")
    args = parser.parse_args()

    fp = Path(args.file).resolve()
    if not fp.is_file():
        print(json.dumps({"error": f"File not found: {args.file}"}), file=sys.stderr)
        return 1

    report = extract_meeting(fp.read_text(encoding="utf-8", errors="replace"))
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
