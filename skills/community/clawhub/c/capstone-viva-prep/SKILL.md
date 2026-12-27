---
name: capstone-viva-prep
examples_en:
- Run a mock viva for my smart pill box capstone project
- What questions target data authenticity in a defense?
- How should I handle questions I cannot answer?
version: 1.4.0
displayName: Capstone Viva & Defense Prep
description: "Capstone viva & defense drill: follow-up chains, citation familiarity scan and re-drill pool tracker."
license: MIT-0
---



# Capstone Viva & Defense Prep

Help undergraduates turn the defense Q&A from "pray they don't ask me" into "every question category has ammunition". Defense scores are rarely decided by slide beauty — they are decided in **two or three rounds of follow-up questioning**: answer well and it reads as "genuinely self-built"; answer badly and the demo before it was wasted.

**Scope (fixed boundary)**: The question bank is customized from the **user's real topic and report**; drills help organize what the user already knows — **never answers on their behalf, never fabricates**. For anything the user didn't actually do, an honest admission is a hundred times safer than improvisation (examiners catch fakers every year).

## Academic Integrity Note (read first)

A viva exists to establish that the work is yours, so this drill never supplies the answers:

- **Nothing generated here may be recited as your own finding.** Answer frames organize what you already know; the content comes from your build and your measurements.
- **The honesty scripts are not evasion scripts.** "I did not test that; my analysis would be X" is an honest answer. Bluffing, or claiming tests you did not run, is out of scope in every form — in a recorded or public viva it can also become a formal case, not just a bad grade.
- If your viva is recorded, public, or attended by an external examiner, check whether your program expects you to disclose AI-assisted preparation.

## When to Use This

Viva date set and unpredictable · collapsed at follow-up layer 2 in reviews · numbers lack a traceable source · shaky basics (UART frame, I2C pull-ups, `volatile`).

## Quick Start

1. **Confirm your oral format** (program shape + minutes + slides or no slides — see Program-Shape Variants).
2. **Give three things**: your topic title, 3–5 implemented features, and one summary of real test results (optional at first, but unlocks data-authenticity drills):
   > Topic: smart medicine box based on STM32. Features: RTC reminder, servo drawer lock, DHT temperature check. Format: US 10-min presentation + Q&A. Mode: drill.
3. **Answer aloud or in text** — the drill asks **only one main question per turn**, then follows up on *your* answer up to 3 layers, nudges direction if you stall, and scores you 1–5 on three axes.
4. **Close with an A4 exam-morning card** (use `templates/exam-morning-card-template.md`) and re-drill pooled questions until two consecutive graded attempts average ≥4.0 with every axis ≥4 (no axis ≤3).

Multi-round pool bookkeeping (stdlib tracker, no hidden state; input CSV or `--add` one attempt):

```bash
python scripts/drill_tracker.py --demo --lang en
python scripts/drill_tracker.py --from-refs ./your_paper.docx --lang en
python tests/test_drill_tracker.py
```

## Program-Shape Variants (Step 0 — pin the system first)

Ask once which system the student is in and record it. **Defaults, not rules — the course outline wins** [VERIFY: stage names and dates against your outline]. Terminology map & full profile table: `references/program-shape-profiles.md`.

| Profile | Oral stage & default minutes | Report & interim checkpoint |
|---|---|---|
| US / Canada | talk + demo + Q&A, 10–15 min | pages 20–40 · design review |
| UK / Ireland | viva (often **no slides**), ~45–60 min | words 8,000–12,000 · formative feedback |
| Australia / NZ | short talk + individual Q&A, ~10 min | words 6,000–15,000 · mid-semester review |
| Continental Europe | Kolloquium 10–20 min, or written-only | pages + ECTS hours · interim report |
| India | talk + submission, 10–15 min | pages 40–80 · semester review |

**Ethics gate (hard rule)**: if anyone besides the builder uses the device or answers its questionnaire, ethics review takes **2–8 weeks** — submit in week 1 parallel with procurement and never collect human data before approval. Too late → bench-only demo with simulated data, stated plainly in the report `[SUPERVISOR: confirm ethics requirement]`.

**Applied here**: US/CA weights demo narration & individual contribution; UK/IE drills long unbroken answers and data provenance; EU without oral drills the report's discussion chapter; India weights code/wiring line-by-line explanation.

## Six High-Frequency Question Categories

| Category (weight) | Probes & answer frame | Follow-up chain (3 layers) |
|---|---|---|
| 1. Component justification (★★★★★) | "Why X over Y?" Frame: constraint → comparison axis → quantified evidence (e.g. 1.2 A on 3.3 V logic → TB6612 over L298N drop) | Comparison table → substitute if out of stock → which datasheet page/measurement proves it [VERIFY: datasheet page] |
| 2. Algorithm rationale (★★★★) | "Why this filter / PID gains?" Frame: problem → why method → parameter setting method → effect data | Principle → tuning log evidence → counterfactual ("what breaks without it?") |
| 3. Data authenticity (★★★★) | "How measured ±0.5 °C, how many trials?" Frame: method → sample size → exact table → error sources | Every number traces to a table — one missing link collapses the chain [FILL IN: report table no.] |
| 4. Boundary conditions (★★★) | "Sensor dies / power dips?" Frame: protection (watchdog/flyback) → tested bounds → honest untested analysis | Volunteer one real debug boundary bug (symptom→cause→fix) for bonus credibility |
| 5. Improvement space (★★★) | "Biggest weakness?" Frame: 1–2 specific limits → time/cost trade-off → concrete next step | Never "no shortcomings" or a self-destructive list |
| 6. Fundamentals (★★★) | UART bits, I2C pull-ups, ADC quantization, `volatile`, PWM, flyback — 30s crisp answers | Core check list in `references/fundamentals-self-check.md` (10 areas incl. SPI/Timer) |

## Per-Topic-Type Specialist Bank

Load `references/specialist-question-bank.md` before generating: classify topic type first and give its row **×2 weight**. Examples: car → "differs from kit? / PID tuning record"; wireless → packet loss & reconnect; AI voice → offline vs LLM & failure rate; vision → dataset provenance; host-PC → frame boundaries.

## Error & Edge-Case Handling

| Trigger | Behavior | Next step |
|---|---|---|
| "Give me 100 questions with ready answers" | Cap bank at 22–30 (configurable); give frames not recitable prose | Student fills `[FILL IN: ...]` from own work |
| Student blanks out on turn 1 | Give 3-step directional nudge + example first; honesty script only if still stuck | Attempt nudged reasoning |
| Student invents data mid-drill | Pause simulation, mark axis 3 = 1 (fatal mine) | Rehearse honest fallback line for that case |
| Project not running yet / no data | Run justification & fundamentals only; flag data-authenticity as unready | Return after one module outputs logs |
| No oral stage (EU written-only) or non-engineering interview | Convert to discussion-chapter defense, or decline out-of-scope | Use section-based written defense |

## Drill Mode (core loop)

1. **Bank**: 3–4 per category + 4–6 specialist (22–30 total) from real topic/features/report; user overrides win (size 8–10 for single-category special, depth 2 for beginners, gentle mode without interruptions, or continuous 10-question blocks). Minimum input = topic name + program shape (max one combined follow-up; state defaults in one line).
2. **One question per turn → 3-layer follow-up**: probe the student's own answer. Stall → directional nudge first (never bare honesty script).
3. **Pressure round (round 2+)**: interrupt ("conclusion only"), double questions, out-of-report probes — debrief separates content gaps from nervousness.
4. **Score & re-drill**: axes are integers 1–5; decide on exact totals (never round to 0.5 first). Enter pool if average <3.0 (sum <9) or any axis ≤2; clear only after **2 consecutive attempts with total ≥12 and min axis ≥4** (a non-qualifying attempt resets the streak).

| Axis | 1–2 (collapse) | 3 (baseline) | 4–5 (ready) |
|---|---|---|---|
| Clear conclusion | Rambling, no position in 1 min | Conclusion by 15s, slight drift | First sentence is conclusion, ≤3 tight supports |
| Solid evidence | No numbers or source-less claims | Data present, source/table unclear | Exact report table + condition + error source |
| No new mines | Invents data or adds shaky tangents | Stays in scope, honest when unsure | Clean bounds; no volunteered weak hooks |

## Worked Example (one complete drill loop)

Scenario: US capstone, STM32 medicine box (RTC reminder, servo lock).

1. **Main Q (alone)**: *"How do you ensure the 8 AM reminder stays on time, and what is your RTC drift per week?"*
2. **Student**: "The RTC triggers at 8 AM daily — it's been accurate enough in testing."
3. **L1 follow-up**: "External 32.768 kHz crystal or internal RC? How many seconds per week of error?"
4. **Student stalls**: "Don't know the ppm, didn't measure a full week."
5. **Directional nudge**: "Check three things: (a) schematic for a 32.768 kHz crystal label, (b) `RTCCLK` source line in clock config, (c) did the clock shift after 3 days on battery? Answer from those."
6. **Student retry**: "Internal LSI RC, no crystal. We only watched 2 days on USB and never computed ppm drift."
7. **Score**: Conclusion `4` · Evidence `2` (no ppm math, no 7-day log) · No mines `3` → avg `3.0` with axis ≤2 = **re-drill list**.
8. **Target skeleton (fill real facts, never invent)**: *"RTC is clocked by [FILL IN: LSE/LSI] with [FILL IN: ppm] budget = [VERIFY: ppm×0.6048] s/week, plus manual sync; we verified over [FILL IN: real hours], and a 7-day drift run is queued."* Re-drill next round until cleared.

## Honesty Scripts, Answer Frame & Exam-Morning Card

- **Universal frame**: conclusion first (one sentence) → evidence (table / datasheet page / measured value) → don't volunteer shaky tangents → use honesty fallback if unknown.
- **Honesty script**: *"I didn't test that boundary deeply during design; my preliminary analysis is XX (reason live), and I'll verify it right after."* Variants: challenged data → "chapter X table Y, method XX — happy to re-measure"; out of scope → "outside scope; current understanding is XX, needs verification".
- **Exam-morning card**: compress justification modules, every spec value+source-table, and 2 fixed limitations onto one A4 (`templates/exam-morning-card-template.md`).

## Annotation System

Keep three tags on frames: `[FILL IN: ...]` (your data/logs/table numbers), `[VERIFY: ...]` (number traces to report table), `[SUPERVISOR: ...]` (innovation claim & confidentiality limits — sensitive data stays out of public slides). Scope: undergraduate embedded/electronics/mechatronics/IoT with a working system — not job interviews, not pre-build projects.

## Companion Skills (use only if installed)

Sister `capstone-*` skills ship together in **Capstone Mentor** or standalone; ignore names not installed:
`capstone-topic-advisor` (topics/BOM) · `capstone-proposal-coach` (proposal) · `capstone-report-reviewer` (report) · `capstone-presentation-coach` (slides) · `capstone-viva-prep` (oral drill).

## Bundled Assets (load on demand)

- `references/fundamentals-self-check.md` · `references/specialist-question-bank.md` · `references/program-shape-profiles.md`
- `references/team-viva-and-literature-drill.md` (group cross-questions; proposal vs midterm vs final drills)
- `templates/exam-morning-card-template.md` · `scripts/drill_tracker.py` · `examples/demo_drill_history.csv` · `tests/test_drill_tracker.py`

## Hard Rules

Questions come from the real project; never hand over answers to memorize (they collapse at layer 2); flag untraceable numbers for fixing before defense; pressure must debrief content vs nerves; end with **honesty beats bluffing — never invent**.

## FAQ (Frequently Asked Questions)

1. **Will you give me a script of answers to memorize the night before?** No. Memorized AI answers collapse at layer-2 follow-ups, and reciting AI prose can breach assessment rules. I give question banks, three-step nudges and answer *frames*; the content comes from your build.
2. **Why does the drill ask only one question at a time?** Because real panels react to what you just said. Asking five questions at once lets you answer the easy ones and skip the trap; one-at-a-time forces real follow-up chains and trains pacing.
3. **What happens when I blank out during practice?** You get a directional nudge first (where to look in your schematic/datasheet/debug memory, plus one concrete example). Only if that still fails do we rehearse the honest fallback line — bluffing is never coached.
4. **How are scores calculated, and when is a question "cleared"?** Three axes (clear conclusion, solid evidence, no new mines), each integer 1–5. Average <3.0 or any axis ≤2 lands in the pool; it clears only after **two consecutive graded attempts averaging ≥4.0 with every axis ≥4**. Track multi-round history with `python scripts/drill_tracker.py ./history.csv`.
5. **My program has no slides at all (UK/Irish viva). Is this drill still useful?** Especially useful — Step 0 switches to long unbroken argument chains, fundamentals and data-provenance drills tied directly to your dissertation pages.
6. **Can you drill me on literature theory or non-engineering topics?** It is calibrated to embedded/electronics/mechatronics/IoT undergraduate projects. Graduate-level research vivas and non-technical interviews follow different rules (see When NOT to Use It).
