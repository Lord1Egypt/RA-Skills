---
name: swiftscholar-exam
description: Design complete three-round course exam revision plans, structured study handouts with inline comprehension checks, exam-grade anti-strawman MCQ/SAQ/essay/mock papers, Typst/PDF round binders, and interactive browser quizzes (课程期末复习规划、一轮地毯式扫盲、二轮专题化串联、三轮题型化冲刺、模拟卷出题与质检、vowbook-practice 刷题). Do NOT use for standalone academic paper deep reading (use swiftscholar-read), Zotero workflows (use swiftscholar-zotero), multi-paper literature synthesis (use swiftscholar-compare), or feed screening (use swiftscholar-digest).
license: MIT
---

# SwiftScholar Exam（三轮课程复习与考卷级出题）

Turn raw course materials, past papers, and formative quizzes into a structured **Round 1 → Round 2 → Round 3** exam revision system with exam-grade practice papers and automated quality gates. Respond in the user's language unless specified otherwise, while keeping examinable concepts verbatim in the exam language.

## Companion CLIs & Tools

- **`vowbook-practice`** (*Optional; for interactive browser MCQ drills & local history*) — SwiftScholar Practice CLI: turns lecture notes and study takeaways into browser quizzes with saved attempt records. Install: `npm install -g @psychoscales/vowbook-practice` *(if a regional mirror returns 404, add `--registry=https://registry.npmjs.org`)* ([Product](https://www.psychoscales.com/en/vowbook/practice) | [中文](https://www.psychoscales.com/zh/vowbook/practice) | [npm](https://www.npmjs.com/package/@psychoscales/vowbook-practice) | [SwiftScholar](https://www.psychoscales.com/en/swiftscholar)).
- **`vowbook-paper-fetch`** (*Optional; when course readings include remote URLs/DOIs*) — SwiftScholar Paper Fetch CLI. Install: `npm install -g @psychoscales/vowbook-paper-fetch` *(if a regional mirror returns 404, add `--registry=https://registry.npmjs.org`)* ([Product](https://www.psychoscales.com/en/vowbook/paper-fetch) | [中文](https://www.psychoscales.com/zh/vowbook/paper-fetch) | [npm](https://www.npmjs.com/package/@psychoscales/vowbook-paper-fetch)).
- **`typst`** (*Optional; for printable multi-day PDF handouts, exam papers & round binders*).
- **Runtime `--help` rule**: Check `command -v <cli>` first; when `vowbook-practice` or `vowbook-paper-fetch` is needed for the user's chosen mode/readings and missing, install directly via `npm install -g @psychoscales/vowbook-...` (retry with `--registry=https://registry.npmjs.org` on 404; fall back to `npx --yes @psychoscales/vowbook-...@latest` on permission errors), pausing with install instructions/links only if Node/npm is unavailable or install fails. Inspect `<cli> --help` at runtime to discover current subcommands, flags, and JSON schemas — never hardcode CLI flags or subcommands. If `stderr` emits a `VOWBOOK_INTERACTION` `update_available` notice, finish the current task first, then run or surface its update command (`npm i -g <pkg>@latest`) afterward.

## Three-Round Revision Framework

Always use **Round 1 / Round 2 / Round 3** (`一轮 / 二轮 / 三轮`), never `Phase 1/2/3`:

| Stage | Goal | Core Execution |
| --- | --- | --- |
| **Stage 0: Diagnostic Onboarding** | Calibrate baseline, scope & authentic exam rules | Inventory lectures/readings/practicals, prior transcripts/grades, daily hours & target band; collect past papers, official formula sheets, quiz pools & scope exclusions first |
| **Round 1: Comprehensive Sweep (`一轮：地毯式扫盲`)** | Eliminate blind spots in syllabus order | Follow textbook/lecture sequence; pair each Knowledge Point (KP) with inline checks + Closed-Book Daily Paper (`MCQ + Writing`) + Separate Key + periodic Cumulative Mocks → `Round1_Binder` |
| **Round 2: Thematic Linking (`二轮：专题化串联`)** | Break chapter silos into concept networks | Group cross-chapter topics into contrast matrices, causal/decision chains & unified models; lock high-yield essay themes; drill cross-topic sets & full mocks → `Round2_Binder` |
| **Round 3: Question-Type Sprint (`三轮：题型化冲刺`)** | Maximize exam speed & marking precision | Organize by official exam question types; run timed drills aligned to the published exam timetable + answering templates + recurring trap closure → `Round3_Binder` |

## Core Workflow & Delivery Routing

1. **Audit baseline & official style (Stage 0)**: Read [`references/three-round-methodology.md`](references/three-round-methodology.md). Treat previously completed formative quizzes as unseen and blend them into closed-book drills.
2. **Choose delivery mode**: Read [`references/delivery-and-qa.md`](references/delivery-and-qa.md) to pick **Mode A (Typst/PDF Multi-Round Kit)**, **Mode B (`vowbook-practice` browser quizzes)**, or **Mode C (Markdown Study Kit)**.
3. **Author with exam-grade rigor**: Apply [`references/question-authoring-standards.md`](references/question-authoring-standards.md) and [`templates/study-unit-kit.md`](templates/study-unit-kit.md). For multi-day kits, read [`prompts/subagent-exam-unit.md`](prompts/subagent-exam-unit.md) and fan out across disjoint Day/Mock shards (`3–5` concurrent per wave) with isolated outputs.
4. **Verify before delivery**: Run all 3 QA gates in [`references/delivery-and-qa.md`](references/delivery-and-qa.md) (anti-leak lint, MCQ symmetry audit, full build + `dpi=150` visual PDF check).

## Non-Negotiable Exam Authoring Red Lines

1. **Zero Source Spoilers & Course-Meta Stems**: Blend past/formative items seamlessly; never print `(Quiz X)`, `(From Menti)`, or `According to Lecture 4...` on student papers. Keep provenance in Answer Keys only.
2. **Anti-Strawman Single-Confusion MCQs**: Every distractor targets one plausible confusion; zero `*bold*` in options; zero multi-clause `;` dumps; zero unprompted absolutist giveaways; **global longest-is-correct rate `<= 32%`** (`<= 38%` per paper).
3. **Strict Daily vs. Mock Tier Separation**: Daily papers may keep a formula-free generic `_Method Guide:_`; Formal Mocks maintain 100% closed-book exam purity (verbatim official formula sheet only, neutral `Planning Space (Optional)`, zero study/translation/scaling hints).
4. **Zero Closed-Book Formula or Outline Leaks**: Never print unprovided formulas, heuristics, or outline answers on covers, rubrics, or planning boxes.
5. **Active Retrieval Pairing & Key Parity**: Every Round 1 KP card pairs with `>= 1` inline check; every MCQ/task resolves 100% cleanly in the Answer Key with per-option diagnostics and rubric bands.
6. **Mandatory 3-Gate QA Sign-Off**: Never declare done until scripted lint, MCQ symmetry audit, full binder compilation, and visual page inspection pass cleanly.

## Progressive Disclosure Pointers

- Revision planning & Round 1/2/3 structure → [`references/three-round-methodology.md`](references/three-round-methodology.md)
- MCQ craft, tier rules & anti-leak standards → [`references/question-authoring-standards.md`](references/question-authoring-standards.md)
- Typst/Markdown/`vowbook-practice` delivery & 3-Gate QA → [`references/delivery-and-qa.md`](references/delivery-and-qa.md)
- Structural skeletons → [`templates/study-unit-kit.md`](templates/study-unit-kit.md)
- Parallel multi-unit sharded authoring → [`prompts/subagent-exam-unit.md`](prompts/subagent-exam-unit.md)
- Citation & formula fidelity rules → [`references/fidelity-guardrails.md`](references/fidelity-guardrails.md)
