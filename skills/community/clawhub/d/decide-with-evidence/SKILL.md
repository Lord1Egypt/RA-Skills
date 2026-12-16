---
name: decide-with-evidence
description: Settles an open design or architecture choice with evidence - reads what is already decided, splits the research into questions, measures instead of opining, compares findings critically, and records one dated report and the outcome. Use when a decision is open, when asked to research, compare options or "what do you think", or when a point in a long discussion must be settled.
---

# Decide with evidence

For a choice, not a factual lookup. It fails when someone builds on a shape nobody picked, or when a discussion ends at
the first agreement without anyone attacking it. "The owner" below means whoever decides for the project.

## The work

1. **Read what is decided.** The project's recorded decisions (decision files, docs, issues, history). Say what stays
   fixed: earlier picks and earlier refusals.
2. **Split into numbered questions.** If several people or helpers research ([delegate-to-subagents](../delegate-to-subagents/SKILL.md)),
   split by area but have each answer every question, so answers compare.
3. **Measure under real conditions** (real hardware, real data volume, real load) and say where each number came from.
   Examples: the same action measured on a virtual display and a real one differed several-fold; a query that is
   instant on 100 rows crawls on 10 million.
4. **Look at the closest existing implementation**, in your project or another, and say what you take from it. Copy
   code only when it is small, a good fit and its licence allows it; keep its copyright and licence notice.
5. **Check each other's findings** and write down what you could not read (a site that refused, a missing file).
6. **Compare, do not merge.** Where researchers agree, where they differ and why, and one recommendation per question.
7. **Record one dated report** where the project keeps reports, linked from the plan or architecture doc. A report
   left in a scratch folder is lost.
8. **Ask the owner their part** as numbered questions with lettered options and one recommendation
   ([coordinate-with-teammates](../coordinate-with-teammates/SKILL.md)), pictures for anything visual
   ([offer-design-options](../offer-design-options/SKILL.md)). Write their answer into the docs at once, in their
   words, and say where.

## Traps

- Reversible work may continue meanwhile; do not build on a shape the owner has not picked.
- Talk first when the decision shapes the code.

## Done when

The report exists, the owner's answer is written where the project keeps decisions, and each question has a
recommendation or a recorded answer. For a long discussion with several points, each point also meets the six
conditions in [references/settling-a-point.md](references/settling-a-point.md).

## Read more

- [references/settling-a-point.md](references/settling-a-point.md): when a long discussion has several points to
  settle.
- After the decision, plan the build with [plan-architecture](../plan-architecture/SKILL.md).
