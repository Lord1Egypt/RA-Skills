# Defense Deck Outline Template (10-minute standard: 550s total = 9m10s, 50s buffer)

> Rule: testing (120s) + live demo (120s) = 240s = **43.6%** of allocated time (minimum 35%).
> After editing, run `python scripts/deck_check.py my_outline.md --minutes 10 --max-words 90 --lang en` to verify time, share and density.

| # | Slide | Time | Key points | Figure | [FILL IN] your value |
|---|------|------|------|------|------|
| 1 | Title | 15s | Topic (matches report verbatim) / name / supervisor | Clean cover | |
| 2 | Outline | 15s | Five sections max | — | |
| 3 | Background & motivation | 40s | 1 concrete pain point + 1 entry-point sentence | Scenario photo | |
| 4 | System design | 70s | One-line justification conclusion | Full-page system diagram | |
| 5 | Hardware design | 60s | 2 key modules, three-layer justification | Schematic region + part table | |
| 6 | Software design | 60s | Core algorithm with timing parameters | Flowchart | |
| 7 | Testing | 120s | Case table + error analysis + stability curve | Data curves | |
| 8 | Live demo | 120s | Narrated demo; video backup one click away | Live rig / video | |
| 9 | Conclusion | 45s | 3 specs met + 1 limitation + 1 improvement | Spec table snippet | |
| 10 | Thanks | 5s | One line to Q&A | — | |
| **Total** | **10 slides (test+demo 43.6%)** | **550s (9m10s)** | **50s buffer under 10:00 limit** | Figures ≥50% area | — |
| B1 | Backup: predictable question #1 | — | From the topic-type table in `references/demo-anti-failure-checklist.md` | | |
| B2 | Backup: predictable question #2 | — | | | |

## Scaling

- 8 min (480s): cut slide 2; target ≤450s total allocated; testing+demo ≥35%
- 15 min (900s): split slides 5–6 into two pages each (one module per page); demo to 180s; target ≤840s total allocated

## Rules

- Testing + demo ≥ 35% of allocated time (talk-only / no-demo: run checker with `--no-demo`)
- Every number on every slide must match the report (three-place consistency)
- Final 30 seconds of rehearsal must land on your closing line, never cut by the timer
