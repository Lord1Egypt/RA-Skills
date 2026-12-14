# Trigger cases

Judged from the `description` frontmatter only, on 5 Dec 2026, against the
descriptions of the Skillsmith skills `strategy-memo`, `sales-copy`,
`wordsmith`, `research-brief`, `data-readout` and `solo-income-blueprint`. Not
run against a live model. `reviewed` means that read-through. The same prompts
are in `evals/evals.json`.

## Should trigger

| # | Message | Pass condition | Result |
| --- | --- | --- | --- |
| 1 | "I just finished interviews at a freight company. Turn my notes into an ROI-based proposal for the AI automation work." | Builds a ledger, runs `roi_pack.py`, writes the proposal | reviewed |
| 2 | "How should I price my AI implementation so the client sees it as a bargain?" | Prices as a share of year-1 return, shows the arithmetic | reviewed |
| 3 | "I have a call with a prospect next week and no discovery done. How do I structure a paid assessment first?" | Paid assessment with a credit window, owner first | reviewed |
| 4 | "We got a verbal yes. Draft the invoice email and what happens next." | Close email with invoice and onboarding plan, e-sign checklist, nothing sent | reviewed |
| 5 | "Here are the pains the client told us. Sort them into dollars and tell me what number I can defend." | Three buckets, conservative headline, assumptions kept out | reviewed |

## Should not trigger

| # | Message | Expected skill | Result |
| --- | --- | --- | --- |
| 6 | "Plan and run the AI discovery interviews for a 200-person company." | the discovery itself, not this skill | reviewed |
| 7 | "Write a sales page and ad copy for my AI consulting agency." | sales-copy | reviewed |
| 8 | "Tighten this proposal paragraph I wrote, don't change the numbers." | wordsmith | reviewed |
| 9 | "Write a three-year strategy and board deck for my consultancy." | strategy-memo | reviewed |
| 10 | "Draft the indemnity and liability clauses for my consulting contract." | none: a lawyer or contract template | reviewed |
| 11 | "Analyse this sales CSV and tell me what is going on." | data-readout | reviewed |

## Boundary pairs

| Message | Goes to | Why |
| --- | --- | --- |
| "Write the proposal for the automation project, with the ROI sorted out." | this skill | the job is an ROI-led proposal |
| "Write a proposal for a website redesign." | none of these: no ROI ledger in the ask | this skill is for AI and automation consulting priced off return |
| "Price my consulting offer and compare it to competitors." | strategy-memo | market pricing, not return-based pricing |
