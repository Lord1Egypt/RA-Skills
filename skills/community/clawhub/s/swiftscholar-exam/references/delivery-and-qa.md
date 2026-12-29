# Exam Kit Delivery Modes & Automated QA Pipeline

Choose the delivery format that fits the learner's workflow, then run mandatory verification before marking any study kit or exam paper complete.

---

## Delivery Modes

### Mode A — Structured Typst/PDF Multi-Round Study Kit *(Recommended for Printable / Binder Courses)*
Best for multi-day structured revision across Rounds 1–3 with crisp math typography and cumulative binders:

```text
<study-root>/
├── _template/                 # Shared Typst study/exam macros & defensive helpers
├── 00_Cumulative_Mocks/
│   └── Mock01_DayXX/
│       ├── 01_Mock_Exam_Paper.typ (+ .pdf)
│       └── 02_Mock_Answer_Key_and_Rubric.typ (+ .pdf)
├── Day01_Topic/
│   ├── 01_Handout_and_Checks.typ (+ .pdf)
│   ├── 02_Daily_Exam_Paper.typ (+ .pdf)
│   └── 03_Answer_Key_and_Rubric.typ (+ .pdf)
├── Round1_Binder.typ (+ .pdf)
├── Round2_Binder.typ (+ .pdf)
├── Round3_Binder.typ (+ .pdf)
└── compile.sh
```

**Typst Hardening Rules**:
- **Zero Markdown bold leaks**: Never write `**text**` inside `.typ` sources (Typst uses single `*text*`).
- **Zero raw LaTeX leaks**: Convert LaTeX commands (`\frac`, `\times`, `\approx`, `\alpha`) cleanly to native Typst math syntax (`frac(...)`, `times`, `approx`, `alpha`).
- **Defensive tuple/array rendering**: In shared Typst template functions (e.g., `#study-doc`, `#kp-card`), coerce `meta` or badge pairs defensively using `str(...)` and structured field access so a 2-tuple or array never renders raw `repr` syntax in the compiled PDF.
- **No escaped tilde noise**: Handle `~` cleanly in prose vs. spacing.

### Mode B — Interactive Browser Practice (`vowbook-practice`)
Best when the user wants rapid interactive MCQ drilling in the browser with saved local attempt history:
1. Check CLI availability first (`command -v vowbook-practice`). If missing, install directly with `npm install -g @psychoscales/vowbook-practice` *(retrying with `--registry=https://registry.npmjs.org` on 404, or falling back to `npx --yes @psychoscales/vowbook-practice@latest` on permission errors)*; only pause to show the install command alongside [Practice CLI](https://www.psychoscales.com/en/vowbook/practice) / [中文介绍](https://www.psychoscales.com/zh/vowbook/practice), [npm](https://www.npmjs.com/package/@psychoscales/vowbook-practice), and [SwiftScholar](https://www.psychoscales.com/en/swiftscholar) if Node/npm is unavailable or installation fails.
2. Inspect `vowbook-practice --help` at runtime to discover current subcommands, arguments, and JSON schema — **never hardcode CLI flags, subcommands, or schemas**.
3. Apply all [Anti-Strawman MCQ Standards](question-authoring-standards.md#3-anti-strawman-mcq-engineering) (`<= 32%` global longest-is-correct rate, single-confusion distractors, per-option diagnostics) to the generated question sets before importing them for interactive practice.

### Mode C — Lightweight Markdown Kit
Use clean Markdown files (`01_Handout_and_Checks.md`, `02_Practice_Paper.md`, `03_Answer_Key.md`, Round 2 comparison tables, Round 3 type drills) when Typst compilation or browser quizzes are not needed, keeping formulas in standard `$...$` / `$$...$$` LaTeX and merged-header comparison tables in HTML `<table>` when needed.

---

## Parallel Sharded Authoring (Multi-Day Kits)

Never rewrite 10–35 exam files sequentially in a single bloated context:
1. Lock global rules and shared templates/QA scripts **before** fanning out.
2. Read [`prompts/subagent-exam-unit.md`](../prompts/subagent-exam-unit.md) and partition work into **disjoint file shards** (`2–4` daily units or `1–2` mock exams per subagent, `3–5` concurrent per wave).
3. Subagents **only** edit their assigned shard files and run per-shard QA checks.
4. The parent agent runs the **global QA suite + full binder recompilation** only after all waves finish.

---

## Mandatory 3-Gate QA Pipeline (Before Declaring Done)

Never declare a study kit or exam overhaul finished until all three gates pass after the final edit:

### Gate 1 — Exam Realism & Anti-Leak Lint (`qa_lint`)
Run an automated line/block scanner across every source file confirming **zero violations**:
- **Zero source spoilers** (`From Menti`, `Quiz X`, `Canvas`, `Seminar`) on student papers.
- **Zero course-meta stems** (`According to Lecture X`, `Week N`, `Module N`, `KP-N`) outside approved metadata tags.
- **Zero cover/rubric formula leaks** (unprovided closed-book equations, critical values, or sample-size rules on covers or rubrics).
- **Zero planning-box spoilers** on Outline/Planning boxes, plus **Mock Formal Purity** (zero Chinese coaching text, zero `PEEL` / score-scaling hints on formal mocks).
- **Structural completeness**: On Round 1 handouts, `inline check count >= KP card count`; zero `Phase N` naming drift; exam-language terminology compliance; zero Typst syntax/raw LaTeX/template `repr` leaks.

### Gate 2 — MCQ Quality Audit (`audit_mcq_quality`)
Run an automated parser across ALL student papers paired with their Answer Keys confirming:
- `100%` Q-number resolution parity against Answer Keys and balanced `A/B/C/D` key counts.
- `0` bold emphasis leaks (`*...*`) inside MCQ options and `0` multi-clause `;` option dumps.
- `0` unprompted absolutist strawman giveaways in distractors.
- Global longest-is-correct rate `<= 32%` and every individual paper `<= 38%`.

### Gate 3 — Full Build & Visual PDF Inspection
1. Recompile **every individual unit PDF and every round binder** (`Round1_Binder`, `Round2_Binder`, `Round3_Binder`) cleanly with exit code `0`.
2. Render representative pages (`dpi=150`) to PNG — including Mock covers, official formula sheets, dense MCQ pages, statistical output tables, SAQ/essay pages, and Daily `_Method Guide:_` boxes — and inspect them visually to confirm clean equations, readable multi-column tables, zero overflow/blank pages, and zero accidental text collisions or leaks.
