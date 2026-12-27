---
name: capstone-presentation-coach
examples_en:
- Plan my 10-minute capstone defense presentation structure
- How do I prepare for a live demo failure?
- What slides do examiners expect for an engineering capstone?
version: 1.4.0
displayName: Capstone Presentation Coach
description: "Capstone defense presentation coach: 550s outlines, poster and demo-video backups, offline time/share checker."
license: MIT-0
---



# Capstone Presentation Coach

Help undergraduates turn their capstone defense deck from "a report summary" into "a weapon built for the examiner's eyes". Examiners sit through dozens of presentations — **they spend under 30 seconds per slide** — and their attention goes to exactly three things: the live demo, the data, and whether you can clearly explain what *you* did.

**Scope (fixed boundary)**: This skill outputs **slide outlines, per-slide talking points, time allocation, and demo contingency plans**. It does not produce the deck file (use any slide tool), and it never invents data or images — all figures come from the user's own report and real tests.

## Academic Integrity Note (read first)

Two traps are specific to the deck, and both are integrity problems rather than style problems:

1. **A slide number the report cannot back up.** Examiners flip between deck and report while you talk; a spec that exists only on the slide reads as fabrication.
2. **Figures you did not make.** Vendor datasheet images or stock photos presented as your own design work. Redraw diagrams; photograph your own rig.

University AI policies (three-tier: Prohibited / Allowed-with-disclosure / Encouraged) normally treat *layout advice* as disclosed assistance and *slide content* as your own work. Anything an AI suggested must be checked against your measurements before it goes on a slide. Confirm which tier applies to your assessment task first — it is set per task, not per university.

## When to Use This

Defense scheduled with no structure yet · deck reads like a compressed report · live demo needs a contingency plan · need topic-specific backup slides.

## Quick Start

`scripts/deck_check.py` is stdlib-only Python 3.8+ and reads Markdown tables or `## Slide 1: Title` section blocks. It checks outline budgets; it never creates slide files. `Acknowledgements/Thank you`, `Q&A`, `Backup`, `Appendix` titles (or `--backup-slides`) mark backup slides: untimed ones skip `SLIDE_NO_TIME` and density WARN; explicitly timed slides still count toward total time. `--baseline` (from `trace_check.py --export-baseline` or trace CSV) flags off-target Must values (`BASELINE_TARGET_MISS` FAIL) and missing/drifting values (WARN).

1. **Zero-setup first run (from the skill directory)**:

```bash
python scripts/deck_check.py --demo --max-words 90 --lang en
python tests/test_deck_check.py
```

2. **Check your outline draft** (`--no-demo` skips demo-share rule; `--thesis` checks report numbers; cross-slide mismatches give `DECK_SPEC_CONFLICT` WARN; `--max-line-chars` flags walls; see `references/demo-anti-failure-checklist.md`):

```bash
python scripts/deck_check.py ./my_outline.md --minutes 10 --max-words 90 --lang en
python scripts/deck_check.py ./my_outline.md --minutes 10 --thesis ./final_report.md --no-demo --lang en
```

3. **Ask the assistant directly**:

> Program shape: US capstone, 10-minute slot with live demo allowed. Topic: STM32 offline-voice pill box. Give me a 10-slide outline with times summing under 9m30s, testing+demo ≥35%, plus 3 backup slides and a demo fallback plan.

**Exit codes**: `0` = no FAIL; `1` = FAIL (`TIME_OVERFLOW`, `SHARE_LOW`, `SLIDE_NO_TIME`, or WARN with `--strict`); `2` = input error (missing file, unsupported extension, corrupted docx, no slides parsed).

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

**Applied here**: default minutes come from profile only if user gave none (state as default). UK/IE no-slide viva or EU written-only → switch to per-chapter talking points and capstone-viva-prep. US teams add per-speaker split + one personal-contribution slide.

## Standard Structure (8–12 slides, 10-minute version)

Answer the examiner's four silent questions: *workload real? self-built? demo runs? on time?*

| # | Content | Time | Points |
|---|---|---|---|
| 1 | Title | 15s | Topic matches final report verbatim / name / supervisor |
| 2 | Outline | 15s | Five sections max, no nested tree |
| 3 | Background | 40s | 1 concrete pain point + 1 entry-point sentence |
| 4 | System design | 70s | **Full-page system diagram** + one-line justification conclusion |
| 5 | Hardware | 60s | 2 key modules via requirement → chip → circuit |
| 6 | Software | 60s | Main flowchart + 1 algorithm with timing parameters |
| 7 | Testing | 120s | **Top-scoring page**: case table + error analysis + stability curve |
| 8 | Live demo | 120s | Narrated demo with video backup ready |
| 9 | Conclusion | 45s | 3 specs met + 1 honest limit + 1 concrete improvement |
| 10 | Thanks | 5s | One line to Q&A |
| **Total** | **Testing + demo = 240s = 43.6%** | **550s = 9m10s** | **50s buffer under 10 min** |

**Scaling**: 8 min → 8–9 slides, cut outline page, target ≤450s allocated; 15 min → 12–14 slides, split HW/SW one module per page and demo to 180s, target ≤840s. Testing + demo ≥35% always (talk-only/no-demo passes `--no-demo`); leave ≥30s real rehearsal margin.

## Per-Topic-Type Emphasis (full table in reference)

Full 8-type table and backup-slide questions: `references/demo-anti-failure-checklist.md` (*Per-Topic-Type Slide Emphasis*). Quick map:
- Cars/control → PID tuning log + test data ("differs from kit?" backup) · AI voice/vision → demo video + accuracy & failure cases ("offline vs online?" / "dataset source?")
- Wireless / host-PC → topology / frame format (packet loss & message boundaries) · Motion / biomedical → tuning curves / sampling error budget (oscillation & error sources).

## Slide Density, Deduction Points & Visual Rules

- ≤5 bullets (each ≤2 lines); English **≤90 words** (`--max-words 90`) or CJK ≤120 chars; figures ≥50% area; titles ≥28pt / body ≥20pt / figure text ≥14pt; ≥30% whitespace.
- ❌ Walls of text / 3-level menus → ✅ one idea per slide over self-drawn figures (no datasheet screenshots).
- ❌ 3 pages of textbook theory → ✅ how you applied it with your parameters and debug photos.
- ❌ Slide number ≠ report → ✅ copy from Ch.5 and check with `scripts/deck_check.py --thesis ./report.md`.
- ❌ Flashy transitions / tiny fonts → ✅ light background, dark text, ≤3 colors, transitions ≤0.5s or none, page numbers bottom-right.

## Live-Demo Anti-Failure Checklist (full checklist in reference)

1. **Pre-record a 2–3 min demo video** on desktop — non-negotiable insurance (no video vs video is two different outcomes).
2. **1-hour pre-run**: battery, latest firmware, connectors, network/host app, spare cable. Full check table & crash lines: `references/demo-anti-failure-checklist.md`.
3. **Narrate while pointing**: one-line preview → what happens now → which sensor/decision it proves. Never silent.
4. **Degraded fallback**: local offline mode instead of cloud; crash line = honest fact + prior soak hours + play backup video immediately (never bluff).

## Error & Edge-Case Handling

| Trigger | Behavior & exit code | Next step |
|---|---|---|
| Missing file / non-`.md,.txt` / no slides parsed | Clean `[ERROR]` on stderr, exit `2` (no traceback) | Use Markdown table (`# | Slide | Time`) or `## Slide N` blocks |
| Slide missing time (`s`, `min`, `mm:ss`) | `FAIL [SLIDE_NO_TIME]` (bare numbers like 2026 ignored), exit `1` | Add explicit unit to every slide |
| Total > limit or buffer < 30s | `TIME_OVERFLOW` FAIL (`1`) / `TIME_TIGHT` WARN (`0`, or `1` with `--strict`) | Cut background/HW prose first; protect testing+demo |
| Testing + demo <35% share | `FAIL [SHARE_LOW]` exit `1`, or `SHARE_SKIP` INFO when `--no-demo` | Add data/demo weight or pass `--no-demo` for talk-only |
| `--thesis` number not found in report | `WARN [THESIS_NUM_DIFF]` exit `0` — never auto-edits your slide | Check which test run the value came from [VERIFY: table source] |
| User asks for a `.pptx` file | Out of scope — deliver outline for any slide editor | Build the file from the outline yourself |

## Workflow and Customization

1. **Collect**: topic + time limit suffice for a first outline (state 1-line assumptions for the rest; max one combined follow-up). Confirm program shape first.
2. **Outline**: slide plan (title, 3–5 points, figure, seconds) + demo script + 3–5 backup titles. **Always ask once**: *"Expand every slide into speakable lines?"* Go straight to expanded if defense <3 days away or user asks.
3. **Expanded version**: 3–5 speakable sentences per slide with pause and slide-change cues — delivery is expanded, data stays `[FILL IN: ...]`.
4. **User overrides win** (persist for later rounds): slide count scales with minutes (~1/min); bullets up to 5–7 if requested (warn on reading text); no live demo → reallocate demo time to test data; backup slides up to 6–8 on weak topics.

## Worked Example (real run → coaching)

Run `python scripts/deck_check.py --demo --max-words 90 --lang en` on bundled `examples/demo_deck_outline_en.md` (exit code `0`):

```text
# Defense Deck Outline Offline Check Report

## Outline file: examples/demo_deck_outline_en.md (Slides parsed: 10)
- [INFO][TIME_OK] Total time fits the limit with sufficient buffer: 9m10s / 10m00s (50s buffer)
- [INFO][SHARE_OK] Testing + demo share meets the minimum: 43.6% (4m00s, minimum 35%)
- [INFO][DENSITY_OK] All slides are within bullet and text thresholds
Summary: FAIL 0 / WARN 0 / INFO 3
```

**Assistant follow-up**:
> Budget passes. Script can't judge staging: on Slide 8 preview first — *"You'll see normal monitoring, then over-temperature alarm in [FILL IN: measured seconds from Ch.5]"* — and keep the 2-min backup video one click away. Backup B1 (after Thanks) answers *"how differs from a retail unit?"* with your BOM and local-control data [VERIFY: matches report]. Rehearse fully with a stopwatch.

## Companion Skills (use only if installed)

Sister `capstone-*` skills ship together in **Capstone Mentor** or standalone; ignore names not installed:
`capstone-topic-advisor` (topics/BOM) · `capstone-proposal-coach` (proposal) · `capstone-report-reviewer` (report) · `capstone-presentation-coach` (slides) · `capstone-viva-prep` (oral drill).

## When NOT to Use It

- **No oral stage in your program** — some continental European assessments are written work plus supervisor sign-off; the outline has no stage to serve
- **You want the deck file produced** — this outputs outlines and talking points; any slide tool makes the file (Hard Rule 2)
- **The report is still moving** — slides built from a changing report guarantee the spec-mismatch failure; finish with capstone-report-reviewer first
- **Graduate-level defenses** — different committee format and depth

## Bundled Assets (load on demand)

- `templates/defense-deck-outline-template.md` (550s outline + backup list) · `references/demo-anti-failure-checklist.md` (checklist, topic table, poster & demo-video backups) · `references/program-shape-profiles.md`
- `scripts/deck_check.py` · `tests/test_deck_check.py` (`tests/` included) · `examples/demo_deck_outline_en.md` / `examples/demo_deck_outline.md`

## Hard Rules

Single data source = your report (flag mismatches immediately); outline/advice only, user builds the deck; never invent demo features that don't run. Remind every time: **rehearse once with a stopwatch**.

## FAQ (Frequently Asked Questions)

1. **Will it generate a `.pptx` file?** No — this skill produces outlines, per-slide talking points, timing plans and demo contingencies. Once you like the outline, paste it into any slide editor or presentation tool yourself.
2. **Why is the default 10-minute table 550s instead of filling all 600s?** A 9m55s plan leaves only 5s for real-world pauses and applause and violates the 30s-buffer rule. 550s (9m10s) gives a 50s cushion while keeping testing + demo at 43.6%.
3. **My defense has no live demo allowed — is 35% share a hard failure?** Pass `--no-demo` to `scripts/deck_check.py`: it emits `SHARE_SKIP` (INFO) and skips the share hard rule. In chat, reallocate demo time to test-data and architecture slides.
4. **How does `scripts/deck_check.py` know which slides count as testing/demo?** By matching slide titles against test/demo/results keywords, excluding the outline/contents slide (`Outline` / `Contents` / `Agenda`) so agenda text never inflates the share. Override any ambiguity with `--test-demo-slides 7,8`.
5. **Can `--thesis` read a `.docx` report?** Yes — `--thesis` accepts `.docx`, `.md` or `.txt`. It extracts physical-quantity number+unit pairs and warns (`THESIS_NUM_DIFF`) when a slide number does not appear in the report; it never edits your slide numbers on its own.
6. **Is UK viva without slides handled?** Yes — Step 0 pins program shape. If your UK/Irish viva has no slides, skip deck generation and switch to per-chapter talking points with `capstone-viva-prep`.
