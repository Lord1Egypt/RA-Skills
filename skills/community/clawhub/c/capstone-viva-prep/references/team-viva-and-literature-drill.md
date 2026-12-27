# Team Viva Cross-Questioning, Three Defense Stages & Literature Gaps

## 1. Group Ownership & the "Quiet Teammate" Question

A classic panel tactic is to bypass the teammate who gave the presentation and ask the quietest member: *"How does JWT refresh / Kalman gain / your retry loop actually work in your module?"*
- **Ownership charter (write in week 1)**: Member | Primary module (R) | Backup module (A) | 5 questions this member must answer cold | Report section(s).
- **45-second individual contribution pitch per member**: My module -> hardest technical problem -> what I changed and how I measured it -> where in the report/code it lives.
- **Answering protocol**:
  1. Module owner answers first; backup adds at most one concrete detail. Never contradict a teammate mid-answer (use "One trade-off we also weighed was...").
  2. If asked about a teammate's module, you get **one** short orientation sentence ("Teammate X built this module; the overall flow is...") — then **immediately give a correct high-level explanation**. Saying only "that was not my part" costs individual-understanding marks.
  3. When unsure of a parameter name, say "Let me trace the code path to confirm" and open the exact function — never invent an API name.

## 2. Three Defense Stages Are Different Exams

| Stage | What examiners really test | Suggested drill weight |
|---|---|---|
| Proposal defense | Is scope finishable in one semester? Are metrics measurable? Are cited papers real and read? Is the method risky? | Feasibility/scope 40%, literature/method 35%, milestones 25% |
| Midterm / interim review | What working increment exists *today*? Why is schedule slipping? How will remaining scope converge? Any unapproved features? | Verified evidence 40%, variance & feature-cut plan 35%, remaining plan 25% |
| Final defense / viva voce | Did *you* build it? Why this stack/method? Is the data real? What are honest limitations? | Choices & contribution 35%, test evidence 35%, deep dive & limits 30% |

## 3. Citation Familiarity Scan ("Cited But Not Read Closely")

Many viva collapses happen when an examiner picks reference `[7]` from your related-work list and asks what it actually did.
1. Run the bundled offline scanner on your report (`.docx` / `.md` / `.txt`; never edits the file):

```bash
python scripts/drill_tracker.py --from-refs ./your_paper.docx --lang en
```

2. For each `[n]` entry it prints the reference snippet, **the exact sentence(s) in your own text where you cited it**, and three self-check questions (method/problem; difference & limitation vs your work; which specific claim/number backs your sentence).
3. After answering aloud, log shaky items straight into the same re-drill CSV pool via `--add` with IDs like `LIT-3` — the standard 1-5 three-axis scoring and pool-in/pool-out rules apply automatically.
