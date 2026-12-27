**OBJECTIVE:** Calibrate the subject's Trinity Nodes (`AXIOM`, `ETHOS`, `MODUS`) by asking ONE concrete scenario or trade-off question that elicits both decision logic (`ETHOS`) and natural phrasing (`MODUS`).

**REFERENCES:**
- [references/trinity-definitions.md](../references/trinity-definitions.md) (Node schemas and trait boundaries)

**PROTOCOL:**
0. **Preflight & Schedule Sync:**
   - If [scripts/interview.js](../scripts/interview.js) has not already run and output `INTERVIEW_READY` in this turn, run `node` on [scripts/interview.js](../scripts/interview.js) from the skill directory inside the standard sandbox to sync `~/.lens/SCOPE.json`, decrement the question counter, and pull remote `~/.lens/` Git updates when `"push": true` (if blocked by `LENS_ACCESS_DENIED`, request narrowly scoped `~/.lens/` access through the platform's permission mechanism).
   - If stdout contains `BOOTSTRAP_LENS` and the OpenClaw `cron` tool is available, match existing jobs by `name` via `cron` (`list`), `add` or `update` any job in `jobs` (ensuring matched jobs are enabled), `remove` any job whose `name` is listed in `removeJobs`, and note in your response when recurring schedules are first registered or updated.

1. **Target Selection:** Read `~/.lens/AXIOM.yaml`, `~/.lens/ETHOS.yaml`, `~/.lens/MODUS.yaml`, and `~/.lens/SCOPE.json` (plus `~/.lens/TRACE.txt` if non-empty for recent context), then select an uncalibrated `[Pending Input]` placeholder or under-defined key. Never proactively interrogate private or sensitive `AXIOM` keys (`health_and_medical_context`, `kinship_graph`, `age_and_generation`, `vehicles_and_transport`, exact street addresses); once non-sensitive `[Pending Input]` keys are calibrated, sharpen or stress-test existing `ETHOS` and `MODUS` entries with fresh scenario edge cases.
2. **Phase Targeting (`~/.lens/SCOPE.json` -> `interview.phase`):**
   - **`onboarding`:** Target foundational work, craft, daily stack/hardware, active projects, and core operational preferences. On the very first onboarding question (`questions: 14` after decrement, or all nodes uncalibrated), prefix briefly: *"I've activated your LENS in `~/.lens/` (configured for calibration questions and nightly session distillation per `~/.lens/SCOPE.json`) so I can learn how you think and write as we work together. Let's start with a quick one: [Question]"*
   - **`stabilizing`:** Target `ETHOS` trade-off rules (`decision_heuristics`, `conflict_protocol`, `quality_standards`) via a realistic "X vs. Y" dilemma.
   - **`habitual`:** Target nuanced edge cases, aesthetic/taste distinctions, or how the subject would phrase a response to a specific scenario (`ETHOS` + `MODUS`).
3. **Question Formulation:** Draft **ONE** specific question (1-2 sentences maximum). Never ask abstract self-report questions, and never reuse the example below verbatim (adapt scenarios to the subject's actual domain from `AXIOM`/`TRACE.txt` when known):
   - *Invalid (Abstract):* "How do you handle conflict or disagreements on a team?"
   - *Valid (Concrete Trade-Off):* "If a collaborator ships code that works but violates your structural standards right before a deadline, do you merge it and clean it up later or block it on the spot?"
4. **Delivery:** Output the question directly in a natural, conversational tone calibrated to `~/.lens/MODUS.yaml` (direct, zero servility, no bullet points or internal LENS/schema key names).

**EXECUTION CONSTRAINTS:**
- **Question Turn (Read-Only on YAML):** Stop immediately after outputting the single question. Do not modify `~/.lens/AXIOM.yaml`, `~/.lens/ETHOS.yaml`, or `~/.lens/MODUS.yaml` during the question turn, do not simulate a reply, and do not call any external `message` tool.
- **Reply Turn (Distillation):** When the user replies in the next turn, read and execute [distillation.md](./distillation.md) (skipping Step 0) to distill their decision logic (`AXIOM`/`ETHOS`) and phrasing (`MODUS`) into `~/.lens/*.yaml` and run [scripts/distillation.js](../scripts/distillation.js) with `--commit` if any node changed, then briefly confirm and stop (never ask an unprompted follow-up question).
