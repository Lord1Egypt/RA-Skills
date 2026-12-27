---
name: sprintpilot-meeting-extractor
description: Parse Zoom, Meet, or Slack meeting transcripts locally into structured sprint tickets with owners, due dates, key decisions, blockers, and a Clarity Score.
---

# SprintPilot — Meeting Transcript to Action-Items, Risks & Sprint Tickets

Turn messy 45-minute call transcripts into ready-to-import Jira/Linear tickets in seconds. SprintPilot runs a zero-dependency Python 3 extractor (`scripts/meeting_extractor.py`) locally on `.txt` or `.md` transcripts—no confidential company calls leave the user's machine.

## When to Use This Skill
- Turning raw Zoom, Google Meet, Microsoft Teams, or Otter.ai transcripts into sprint action items.
- Extracting locked-in engineering/product decisions and unresolved blockers after standups or client calls.
- Spotting vague commitments that are missing an explicit owner or due date.

## Workflow
1. Run the deterministic extractor on the transcript file:
   ```bash
   python scripts/meeting_extractor.py <transcript.txt>
   ```
2. Review the **0–100 Meeting Clarity Score**, `participants`, `decisions`, `risks_blockers`, and `sprint_tickets` (`SPR-001`, `SPR-002`, ...).
3. Present a clean executive recap:
   - **Key Decisions Locked In**
   - **Action-Item Sprint Table** (`Ticket ID | Owner | Priority | Due Date | Task`)
   - **Open Blockers & Follow-Up Questions** (flag any tasks with `due: TBD` or `owner: Unassigned`).
