# Four Working Modes — Detailed Rules (on-demand reference)

> Load when running a full recommend / check / compare / budget session. Cross-check BOM arithmetic with `scripts/bom_check.py`.

Pick a mode by user intent; when unsure, ask one confirming question first.

### Mode 1: recommend

**Step 1: mandatory constraints (ask first if incomplete — never invent topics blindly)**

| Must ask | Why |
|--------|----------|
| Program system (US/CA · UK/IE · AU/NZ · continental Europe · India) | Picks the stage names, the interim checkpoint date and the length unit — see Step 0 |
| Major + program's innovation expectation | Decides whether to generate the "standout" tier |
| Existing hardware (board/module models) | Reuse what they have; students are budget-sensitive |
| Total budget ceiling | A great topic you can't afford is worth zero |
| Window: topic-approval date → defense date | Backward-plan net weeks, subtracting exams and holidays |
| Supervisor-assigned or self-chosen | Only self-chosen needs recommendations; assigned → switch to "check" mode |
| Skill self-assessment (blink an LED / read datasheets / built a project) | Sets difficulty ceiling; neither oversell nor scare off |

Generate topics only after constraints are gathered. If the user says "skip the questions, just give me topics", use typical defaults (STM32F103, $25 budget) and the calendar the profile implies rather than a fixed December-to-May window, and state every assumption up front.

**Step 2: generate by formula**

Topic formula (common in ECE programs):

> **[Design and Implementation of] a [specific scenario] based on [main controller / algorithm / communication method]**

Rules:
- The scenario must be concrete enough to be "the smallest demonstrable system". "Smart home system" is not a topic; "an STM32-based student-housing electrical-safety monitoring outlet" is
- Consult the prior table first to pick 2–3 suitable categories, then vary scenarios within them
- Produce 7–10 candidates in three tiers:
  - **Safe** (2–3): mainstream modules + abundant reference code; buildable and demonstrable for sure
  - **Solid** (3–4): mainstream topic plus one connectivity/app/host-PC stage; well-referenced and defensible
  - **Standout** (2–3): fuses AI (offline voice / lightweight vision) or an IoT cloud platform; presentable innovation without gambling
  - Count check: the three tiers must total 7–10 (recommended 8: 2 + 3 + 3)
- Spread candidates across different scenario domains (home / health / agriculture / security / industrial) — avoid 10 topics all being "environment monitoring"
- **Standout tier leads with AI voice** (ESP32-S3 offline speech / LLM): the strongest defense impact in current cohorts, scarce references = differentiation, cost on par with classic topics — unless the user explicitly opts out, include at least one voice-track topic per round
- Every candidate mentally crosses the blacklist: bare blacklist topics must not appear as candidates; they enter only with an increment, and the Evaluation Card states the increment

**Step 3: Evaluation Card per topic**

```
Topic: Design and Implementation of XXX based on STM32F103
Difficulty: ★★★ (LED-blink ★ / peripheral drivers ★★ / protocol stack or algorithm ★★★ / multi-module integration + algorithm ★★★★)
Net timeline: X weeks (assuming 10–15 h/week, excluding report writing)
BOM: $X–Y USD (core parts: MCU / sensors / display / comms / power) — an order-of-magnitude range assembled from single-unit retail, **not a quote**; the student re-prices the list at a distributor they can actually order from [VERIFY: current local retail, incl. shipping and minimum order]
Core module list: itemized, marked "have / need to buy"
Biggest risk: one sentence on the most likely blocker (e.g. "MPU6050 attitude-solution tuning")
Defense talking points: 2 technical points examiners will most likely probe (prepare early)
Differentiation line: how to say this topic "isn't cliche" at the defense
```

**Step 4: give a recommended ranking** — given this user's constraints, state clearly "if it were me, I'd pick X, because…" — never dump options and let the user guess.

### Mode 2: check (topic health review)

For users who already have a topic. Seven gates, each PASS / WARN / FAIL:

0. **Blacklist gate**: topic hits the cliche blacklist → WARN (not FAIL). Give 2–3 increment directions via the fix formula and prepare the defense line "my differentiator is XX". If the user insists on building it bare → escalate: the examiner *will* ask "how does this differ from a kit/retail product?" — unprepared is dangerous
1. **Scope gate**: does it exceed "a 3–4 month minimum viable system for one person" — per team member where the program is a team capstone (Step 0)? If oversized, give a cut-down plan — which features to drop, which main line to keep (e.g. robot car + vision + cloud management → cut to line-following + ultrasonic ranging; vision moves to "future work")
2. **Ethics gate**: does anyone outside the builder wear, touch, or answer a questionnaire from the device? If yes and the program requires ethics/IRB review, approval is a 2-8 week lead item on the critical path (run it in parallel with procurement, never after the build) — FAIL if it cannot be obtained in time, and name the bench-only fallback with simulated data
3. **Timeline gate**: backward-plan from approval to defense: topic/plan 2 wk → procurement 1 wk (+ ethics submission in parallel if the gate above fired) → module development N wk → integration 2 wk → report 4 wk → defense prep 1 wk, and put the profile's interim checkpoint (Step 0 names it) on the line where it falls. If module development > available time → FAIL, must cut. For ★★ reference categories, multiply module time by 1.4
4. **Budget gate**: list the BOM with price ranges; if over the user's budget, give alternatives (cheaper equivalent modules, simulation instead of physical, used-parts risk warnings)
5. **Novelty gate**: remind the student to search the topic keywords in Google Scholar / IEEE Xplore / their university library to see how many near-identical projects exist in the last 3 years — this skill cannot search the web for you; provide search-term combinations and judgment criteria (exact-same title → must change scenario or algorithm; many near-matches → differentiate on scenario or technical point)
6. **Grilling gate**: ask the examiner's question first — "How is yours different from off-the-shelf kits or published repos?" If the user can't answer, WARN and help compress the increment into one or two memorizable sentences

After all gates (blacklist → scope → ethics → timeline → budget → novelty → grilling), conclude: feasible / feasible-after-cut / feasible-with-increment / recommend a different topic (with direction).

### Mode 3: compare (decision support)

When the user is torn between 2–3 candidates, produce a 7-dimension table:

| Dimension | Topic A | Topic B |
|------|--------|--------|
| Confidence of finishing | | |
| Net timeline | | |
| Total cost | | |
| Defensible depth at the defense | | |
| Duplicate probability | | |
| Value for job / grad-school applications | | |
| Reference availability (someone to ask when stuck) | | |

The seventh dimension comes from the prior table — ★★ reference categories need 1.4× time, the hidden cost students most often underestimate.

After comparing, give a clear recommendation with rationale, plus "one thing to confirm before committing" (e.g. confirm module XX is actually purchasable). If a candidate is a blacklist topic, mark it explicitly in the table as "needs increment" with the direction.

### Mode 4: budget (BOM estimation)

Input a topic (or topic + existing hardware), output:
- Module table: module / suggested model / price range / mandatory or optional / alternatives
- Total range: "bare-minimum" and "comfortable" tiers
- Three money-savers: reuse what's on hand, combine multi-function modules (e.g. ESP32 replacing an STM32+ESP8266 pair), buy the MCU and core sensors first (avoid wasting money if the plan changes)
- Risk notes: special sensors (MQ-series gas, non-contact liquid level) have accuracy and lifespan pitfalls — don't discover a bad part choice at integration time
- **Procurement traps** (high-frequency): dev-board bundles with a debug probe included (saves the debugger cost); buy modules from vendors "with example code" (support saves you at 2 a.m.); buy the MCU + core sensors first, peripherals later as integration progresses
- **Cost red line**: keep the whole BOM under what you would shrug off losing if the project fails — for an undergrad embedded project that is commonly USD 30-60 all-in, shipping included. A capstone is for graduating, not a money-burning hobby
- **Offline arithmetic check**: once the module table is written to CSV or a Markdown table (`examples/demo_bom.md` format), run `scripts/bom_check.py` to compute the exact core-required vs full ranges and check them against the budget — never do multi-row mental addition in prose.
