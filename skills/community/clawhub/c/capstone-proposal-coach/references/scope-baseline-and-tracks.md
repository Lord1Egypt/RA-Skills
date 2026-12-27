# Scope Baseline & Four Project Tracks (Proposal Detail)

## 1. Two tests before proposal writing starts

- **One-sentence problem statement**: `This project helps [who] do [what] via [how], measured by [metric].` If the sentence needs multiple "and"s to describe parallel systems (e.g., "inventory management **and** demand prediction **and** a chatbot"), you have three projects stitched together — cut down to one.
- **Three-column scope baseline**:
  - **Must (cap at 3-5 items)**: features without which the project fails, with at least one genuine technical risk (not pure CRUD or library wrapping).
  - **Should (nice-to-have)**: attempted only after every Must is closed and tested.
  - **Won't (explicit exclusions)**: things you will *not* build (e.g., no online payment gateway, no native iOS app, no multi-tenant SaaS). **The Won't column is what you show your supervisor when scope creep appears in week 9.**
- **Substitution rule for scope changes**: a new Must approved after baseline must displace an existing Must/Should or reduce its depth — never pure addition.

## 2. Four Project Tracks (do not force software topics into hardware BOM templates)

| Track | Highest-probability failure constraint | Good acceptance metrics (not "it runs") | Slice that must exist in month 1 | Baseline requirement |
|---|---|---|---|---|
| A. Embedded / hardware | Parts lead time, BOM over budget, supply current margin, lab access | Sensor error, response time, range, battery life, recognition accuracy | One real sensor reading displayed correctly or one closed-loop actuator | Compare against reference instrument / theoretical value |
| B. Pure software / web / app | External API rate limits & fees, data rights, endless feature requests, "works only on my laptop" | API/page latency, success rate under concurrent load, task completion rate | One end-to-end flow (form -> database -> query view) running locally from README | Edge cases tested (empty input, wrong type, duplicate submission, oversized input) |
| C. AI / ML / data | Too little labelled data or unclear license, train/test leakage, no baseline comparison | Held-out test accuracy/F1/mAP, inference latency, delta over baseline in percentage points | Full pipeline on a small public subset (load -> train baseline -> score on held-out split) | **A non-deep / simple baseline is mandatory** (rule-based, classical model or paper baseline); test split never used for tuning |
| D. Modelling / simulation / control | Invented model parameters, unlicensed simulation tools, simulation-to-reality gap | Steady-state error, overshoot, settling time, deviation from analytical/known solution | Reproduce one published benchmark case in simulation | Match a published curve or analytical solution before varying parameters |

## 3. Linking Baseline to Later Verification

- Keep the baseline as a 7-column CSV: `ID, Priority, Requirement, Target, Measured, TestCase, Source`. Leave `Measured` empty at proposal stage and keep it unchanged as your scope contract.
- The report-reviewing companion skill in this suite (`capstone-report-reviewer`, if installed) ships an offline checker (`trace_check.py`) that consumes these exact columns to flag unverified Must items, missed targets and midterm-added Must items.
- **Ethics gate**: any survey, wearable trial, face/voice capture or user monitoring requires ethics submission **2-8 weeks ahead** of the first data collection; otherwise switch to bench-only or synthetic public data and state it plainly.


## 4. Assignment Brief Coverage Check (`scripts/brief_check.py`)

Missing a mandated item from the task book / assignment brief is a frequent reason proposals get returned for revision. This script extracts obligation statements (`must`/`shall`/`at least`/numbered deliverables), numeric thresholds and deliverable concepts from `.docx`/`.md`/`.txt` briefs. With `--plan`, it checks whether each requirement appears in your draft plan and evaluates **numeric thresholds** (e.g., a brief requiring >=15000 words passes a plan promising 18000 words, but flags 5000 words with `BRIEF_NUM_SHORTFALL`). Matches are heuristic text signals — confirm against the original brief.

```bash
python scripts/brief_check.py --demo --lang en
python scripts/brief_check.py ./assignment_brief.docx --plan ./proposal_draft.docx --lang en
```

Real output of `--demo --lang en`:

```text
# Assignment Brief Requirements & Proposal Coverage Check

- Brief file: demo_brief.md
- Plan file: demo_plan.md

## Hard requirements extracted from brief (5)
- [OK] B1: Students must submit a project proposal by week 3 for supervisor approval. | Numeric constraint: 3 -> Signal found in plan
- [OK] B2: The system shall implement at least 3 core features with a documented architecture design. | Numeric constraint: 3 -> Signal found in plan
- [OK] B3: The final report must be at least 8000 words and cite no fewer than 12 peer-reviewed references. | Numeric constraint: 8000, 12 -> Signal found in plan
- [OK] B4: Students must conduct system testing and evaluation against measurable metrics. -> Signal found in plan
- [OK] B5: Final submission shall include source code and a working prototype demonstration. -> Signal found in plan

- Repeat deliverable names and numeric thresholds from the brief verbatim in your proposal objectives and milestones.
Summary: 5 requirements / 5 with matching signals / 0 potential gap(s) / WARN 0
```

## Progress Ledger Offline Check (`brief_check.py --ledger`, four-tier risk)

For post-proposal milestone and commitment tracking up to the defense, pass a `.csv` or Markdown table (required: commitment/task column and status column; strongly recommended: due date, evidence, core):

```bash
python scripts/brief_check.py --ledger ./ledger.csv --today 2026-04-01 --defense 2026-05-12 --lang en --format json
```

- `--today` defaults to the system date (pass a fixed date for reproducible checks); `--ledger-demo` uses a fixed as-of date `2026-04-01`.
- Risk tiers: RED `<42` days to defense and unfinished core (`Core` cell truthy, or `Gate` 3 incomplete when no Core column exists, or `--core-unfinished` passed); ORANGE `max_overdue_days > 14` or `consecutive_missed >= 2`; YELLOW `1..14` days; GREEN otherwise.
- Consecutive misses are counted backward over decided commitments (done vs failed only); future in-progress rows neither break nor inflate the streak.
- Exit codes: `--fail-on red` (default) returns `1` on RED; `--fail-on orange` returns `1` on RED/ORANGE; `--fail-on none` reports without blocking. `--strict` still escalates WARN to `1`.
