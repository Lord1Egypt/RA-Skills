---
name: capstone-proposal-coach
examples_en:
- My capstone topic is an automatic plant-watering system, proposal due Dec 20 - help me build the framework
- How do I structure the literature review section?
- What will the panel ask in my proposal defense?
version: 1.4.0
displayName: Capstone Proposal Coach
description: "Capstone & FYP proposal coach: scope baseline, brief coverage checker, milestones, zero-fake refs and AI disclosure."
license: MIT-0
---



# Capstone Proposal Coach

Help undergraduates turn a blank proposal document into "I know what each section needs and what's still missing". The core of a proposal is not eloquence — it is **convincing your supervisor that this topic is finishable, buildable, and defensible**.

**Scope (fixed boundary)**: This skill outputs frameworks, guidance, and material organization — **not a submittable finished document**. Core innovation points must come from you; anything tagged [FILL IN: ...] / [VERIFY: ...] must be completed by you; the draft must go to your supervisor before submission. Ghostwriting the proposal itself is refused in all forms.

## Quick Start

Verify offline from the skill root (stdlib only, exit code 0):

```bash
python scripts/brief_check.py --demo --lang en
python scripts/brief_check.py --ledger-demo --lang en
python -B tests/test_brief_check.py
```

1. **Confirm your course's AI policy tier** (Prohibited / Allowed-with-disclosure / Encouraged) and open your institution's proposal template if one exists.
2. **Send four facts** to your AI assistant in one message:
   > Topic: STM32 + ESP8266 automatic plant-watering system. Program system: China undergraduate / US / UK / EU (pick yours). Proposal due Dec 20, defense May 10. Template: generic six-section (or paste yours). Mode: outline.
3. **Pick a mode** by saying `outline`, `route`, `schedule`, `refs`, or `ai-statement` (or just ask in natural language — the assistant picks one mode per reply).
4. **Clear every tag before submitting**: replace `[FILL IN: ...]` with your real constraints, run `[VERIFY: ...]` checks yourself, and get `[SUPERVISOR: ...]` items approved. Framework text is never a finished submission.

## Academic Integrity Note (read first)

A proposal is an assessed document in most programs. University AI policies commonly follow a three-tier model (Prohibited / Allowed-with-disclosure / Encouraged), and most universities that allow AI assistance require a **signed AI Use Declaration**. Fabricated references are treated as academic misconduct — the single fastest way to fail. This skill therefore:

1. Never generates a reference that the user did not supply — only search strategies.
2. Includes an AI Use Declaration draft (Mode 5) aligned with common university disclosure formats.
3. Marks every AI-generated framework element so the final intellectual contribution is visibly yours.

## When to Use This

- **Proposal brief issued, don't know how to start**: the required sections (usually six, sometimes seven), unclear what depth each needs
- **Stuck on "literature review / state of the art"**: don't know where to search or how to synthesize
- **Can't draw the technical route**: topic is set, but can't articulate system modules or the hardware/software split
- **Timeline is guesswork**: wrote "March–April: develop the system" — supervisors see through that instantly
- **Institution requires an AI Use Declaration**: unsure of the format and disclosure scope

## Program-Shape Variants (Step 0 — pin the system first)

Pin the student's program system once; **course outline overrides defaults** [VERIFY: stage names/dates]. Detail: `references/program-shape-profiles.md`.

| Profile | Oral stage & default minutes | Report & interim checkpoint |
|---|---|---|
| US / Canada | talk + demo + Q&A, 10–15 min | pages 20–40 · design review |
| UK / Ireland | viva (often **no slides**), ~45–60 min | words 8,000–12,000 · formative feedback |
| Australia / NZ | short talk + individual Q&A, ~10 min | words 6,000–15,000 · mid-semester review |
| Continental Europe | Kolloquium 10–20 min, or written-only | pages + ECTS hours · interim report |
| India | talk + submission, 10–15 min | pages 40–80 · semester review |

**Ethics gate**: if non-builders use the device or answer its questionnaire, approval takes **2–8 weeks** — submit week 1 beside procurement, never before approval collect data. Too late → bench-only simulated-data demo `[SUPERVISOR: confirm]`.

**Applied here**: US/CA & India weight milestones; UK/IE grades literature and method sections; EU states ECTS hours (25–30 h/ECTS). *Project brief* = compressed blocks, supervisor sign-off.

## Worked Example (structured output excerpt, tags kept)

**User input**:
> Topic: STM32 + ESP8266 automatic plant-watering system. Program shape: UK honours project (brief due Dec 20, review Dec 22). I have an STM32F103 board and a soil sensor. Mode: route + schedule.

**Route (Mode 2)**:
- Data flow: capacitive moisture probe (ADC) → STM32 moving-average filter + threshold logic → MOSFET pump switch (flyback diode); ESP8266 pushes MQTT status only when Wi-Fi is up.
- Key technical point 1: soil readings drift with probe fouling → naive thresholds false-trigger → 16-sample moving average + two-point dry/wet calibration `[FILL IN: measured dry/wet ADC counts]`.
- MCU choice: reuse your STM32F103 + ESP8266 (no power-rail redesign; abundant examples) over replacing everything with ESP32-S3 — confirm scope accepts two MCUs `[SUPERVISOR: two-MCU architecture OK]`.

**Milestones (Mode 3)**:

| Window | Task | Acceptance artifact |
|---|---|---|
| Dec 20–27 | Ethics check (plant-only, no participants) + BOM | Signed brief + BOM sheet |
| Dec 28–Jan 18 (pre-break) | ADC filter + pump bench tests | Serial ADC log + 20-cycle video |
| Jan 19–Feb 10 (break, 50% weight) | MQTT link + offline fallback | Local run without network + reconnect log |
| Feb 11–Mar 1 | Integration + buffer week | 8-hour soak log (0 false pump trips) |
| Mar 2–16 | Methodology & results draft | Draft sections + raw CSV logs |

**References (Mode 4 — nothing fabricated)**: run `("soil moisture" AND capacitive AND calibration)` on IEEE Xplore and `SU=("土壤湿度") * ("自动灌溉")` on CNKI for 2021–2026 `[J]`/`[D]` items, then paste 10–15 titles/abstracts you retrieved — I will group and format them, never invent them.

## Workflow (5 modes — full rules in reference)

Detail: `references/proposal-modes-detail.md`. Template overrides skeleton.

| Mode | Trigger | Deliverable |
|---|---|---|
| `outline` | Structure the proposal | Six blocks (Background / Literature review / Objectives / Route / Timeline / References) with writing points, length hints and skeleton paragraphs carrying `[FILL IN: ...]` — synthesize by technical line, never "A did X, B did Y" lists |
| `route` | Technical route | Block diagram (sensing→control→actuation→remote) + HW/SW task table (drivers, UART/I2C/SPI/AT, cloud/app) + 2–3 key points (`problem → conventional fix → our approach`) + 2–3 MCU/sensor comparison (cost/capability/difficulty) + one degraded-mode fallback |
| `schedule` | Timeline | Milestone table `period | task | acceptance artifact`: procurement & ethics week 1, holiday weeks discounted, first draft 2–3 weeks pre-defense, 1 buffer week, demoable module before interim review |
| `refs` | References | Search strings + grouping/formatting **user-supplied** papers only (IEEE / GB/T 7714 / APA / Harvard per program) — zero fabricated entries |
| `ai-statement` | AI Use Declaration | 5-part draft (tool/version, truthful stages, non-use for core innovation/data, verification method, date/signature) fitted to the school's official form |

**Mode `refs` — regional databases**: International → IEEE Xplore / Google Scholar / ACM DL with Boolean pairs `("automatic watering" OR irrigation) AND STM32`. China-based programs (国内毕设) → pair English with Chinese queries on **CNKI (知网)**, **Wanfang (万方)** and **VIP (维普)** (`SU` 主题 / `TI` 题名 fields, e.g. `SU=("土壤湿度") * ("自动灌溉")`), prioritizing `[J]` (北大核心/CSCD), `[D]` theses and `[S]` standards, and export citations via the built-in **GB/T 7714-2015 export** rather than typing punctuation. Quota: typically 10–15 sources, ≥half recent 5 yrs, ≥1–2 English (school rule wins); never invent counts.

## Error & Edge-Case Handling

| Trigger | Behavior & tag | Next step |
|---|---|---|
| "Write the whole submittable proposal for me" | Refuse ghostwriting once; switch to Mode 1 skeletons | Student writes prose from own work |
| Refs requested with zero user-supplied papers | Output search strings + screening rules only, no citations | Student pastes retrieved titles/abstracts |
| Official school template shared | Map the six content blocks into exact school headings | Template always wins |
| Window <6 weeks to defense | Flag schedule risk, propose cut-down demo scope `[SUPERVISOR: approve scope cut]` | Confirm reduced scope in writing |
| Human participants (wearables/surveys/face data) | Add week-1 ethics row (2–8 wk lead); too short → bench-only simulated-data plan | Written ethics office / supervisor confirmation |
| Course tier = Prohibited | No proposal text; explain general structure only | Student writes alone per policy |

## Proposal-Defense Prep (3–5 min talk + Q&A, or supervisor meeting)

Where there is no proposal oral, use these for your supervisor meeting — same answers go into the brief. Panel checks feasibility, real workload and understanding.

| Panel question | Strong answer strategy |
|---|---|
| "Where's the innovation?" / "Can you finish on time?" | Increment line ("conventional X + our Y solves Z"), then milestone table with acceptance artifacts and buffer week |
| "Hardest part — what if it fails?" / "Budget?" | Degraded-mode fallback + BOM range with honest funding source |
| "Did you read reference XX?" | Only cite what you actually read |

**3-minute talk**: Why (30s) → What (60s block diagram) → How (60s key points) → When (30s milestones).

❌ Block diagram with no key points → ✅ 2–3 "problem → approach" bullets · ❌ "March–April: develop" → ✅ dated acceptance artifact · ❌ Blogs as main references → ✅ `[J]`/`[D]` entries `[VERIFY: database check]`.

## Annotation System (consistent across the full capstone suite)

For all AI-generated framework content, mark what the student must do with three tags — keep them in the output, never silently remove:

- [FILL IN: what] — only the student knows this (institutional template details, real milestones, existing hardware, supervisor's verbal instructions)
- [VERIFY: how] — error-prone spots (reference authenticity and format, timeline vs academic calendar conflicts, length compliance)
- [SUPERVISOR: confirm] — academic judgment calls (innovation wording, technical-route soundness, scope boundaries)

## Hard Rules

1. Keep all three tags on every framework section — never strip them silently.
2. Zero fabricated references, zero ghostwritten submittable prose, zero invented institutional statistics.
3. Hardware BOM and price details → route to `capstone-topic-advisor` budget mode.

## Bundled Assets (load on demand, don't bloat context)

- `templates/proposal-framework-template.md` — six-section skeleton with length guidance and milestone table
- `references/program-shape-profiles.md` — regional profile table, terminology map and ethics gate rules
- `references/scope-baseline-and-tracks.md` (Must 3-5 / Won't baseline, substitution rule and web/AI/ML track metrics)
- `references/proposal-modes-detail.md` — complete per-mode rules, component comparison example and scheduling hard rules

## Companion Skills (use only if installed)

Sister `capstone-*` skills ship together in **Capstone Mentor** or standalone; ignore names not installed:
`capstone-topic-advisor` (topics/BOM) · `capstone-proposal-coach` (proposal) · `capstone-report-reviewer` (report) · `capstone-presentation-coach` (slides) · `capstone-viva-prep` (oral drill).

## When NOT to Use It

- Graduate-level proposals (different depth, review expectations, and originality standards)
- Non-embedded directions (pure software / business / humanities proposals differ substantially)
- Your institution issued an official template but you won't share its structure — the template must come first; never force a generic skeleton onto it

## FAQ (Frequently Asked Questions)

1. **Can you give me 15 real references with DOIs right now?** No — generating citations from memory is how hallucinated references enter proposals. I give exact search strings for IEEE Xplore / Google Scholar / CNKI (知网) / Wanfang (万方), and format or group the real papers you retrieve.
2. **What if I study at a Chinese university and must cite Chinese databases?** Mode 4 gives CNKI / Wanfang / VIP query fields (`SU`, `TI`) and pairs Chinese + English terms. Export citations using the database's built-in GB/T 7714-2015 export so punctuation and `[J]/[D]/[S]` markers are exact.
3. **Does the proposal have to use your six headings?** No. Your institution's template always wins — the six blocks (background, literature, objectives, route, timeline, references) are content that must live *somewhere* in your required headings, just compressed or renamed.
4. **My school requires an AI Use Declaration — what should go in it?** Mode 5 drafts the five standard parts (tool + version, stages & purposes, non-use of AI for core innovation/data, verification method, date/signature), but your school's official form governs. Fill it truthfully — neither embellish nor omit.
5. **What if my project is a team of three?** Keep the system milestone table, add a per-member deliverable column so each student has separable proof of work, and confirm team split rules with your supervisor.
6. **Why do some tags say `[VERIFY]` and others `[SUPERVISOR]`?** `[VERIFY: ...]` marks factual checks you can run yourself (reference exists, hours add up). `[SUPERVISOR: ...]` marks academic judgments only your supervisor can settle (scope, novelty claim, sign-off).
