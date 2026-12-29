# Exam-Grade Question Authoring & QA Standards

Apply these authoring standards to every student practice paper, formal mock exam, and interactive question set. Exam-grade assessment items test genuine conceptual discrimination under closed-book conditions — never guessable test-taking shortcuts.

---

## 1. Official Alignment & Scope Boundaries

- **Mirror the Real Exam**: Match official section weights, question counts, time limits, command verbs, rounding conventions, and permitted reference materials (e.g., calculators or officially supplied formula sheets) verbatim.
- **Respect Syllabus & Exam Exclusions**: Never generate computational or out-of-scope questions on modules/practicals explicitly excluded by course announcements or restricted to conceptual selection only.
- **Match Assessment Item Diversity**: Where a course exam mixes multiple item formats (e.g., single-best MCQ, multi-statement True/False, exact numerical entry, data-output interpretation, SAQ, essay), represent all examinable formats faithfully rather than collapsing everything into 4-option MCQs.

---

## 2. Zero Source Spoilers & Meta-Course Leaks on Student Papers

Student exam papers must read like authentic examinations:

1. **Blend Formative & Past Items Seamlessly**:
   - Never print provenance labels on student papers such as `(From Week 4 Menti)`, `(Quiz 2)`, `(Canvas Practice)`, `(Seminar 1)`, or `(Official Example)`.
   - Record item provenance strictly inside the companion Answer Key / provenance ledger.
2. **Never Anchor Stems to Course Structure**:
   - **Ban** stems like `According to Lecture 4...`, `In Week 7 slides...`, `Topic 3 introduced...`, or `Under KP-12...`.
   - Always anchor stems in the **underlying theory, empirical phenomenon, experimental design, scenario, or mathematical relationship** (`According to attachment research comparing...`, `In a mixed-design experiment where Mauchly's test is significant...`).

---

## 3. Anti-Strawman MCQ Engineering (`拒绝稻草人选项`)

Every synthetic or adapted MCQ distractor must pass strict plausibility checks:

### Single-Confusion Distractor Principle
- Build each distractor around **one realistic student misconception** — never absurd, comic, or obviously fabricated statements.
- High-value distractor archetypes:
  - **Direction / Sign Reversal**: Correct mechanism paired with reversed effect direction (e.g., higher amplitude vs. lower cortical arousal; negative skew pulling mean below vs. above median).
  - **Adjacent Concept / Theorist Swap**: Accurate description attached to a sibling construct, brain system, or researcher from the same topic.
  - **Formula / Index Swap**: Swapped numerator and denominator, wrong `df` formula, unadjusted vs. adjusted metric, or conflated $\alpha$ vs. $\alpha_{\text{fw}}$.
  - **Assumption / Condition Violation**: Valid procedure applied under violated normality, independence, sphericity, or measurement-scale conditions.
  - **Scope Overgeneralization / Underspecification**: Confusing correlational evidence with causal proof, or misstating sample-size/power thresholds.

### Option Length Symmetry & Quantitative Caps
Long, heavily qualified correct options vs. short vague distractors allow learners to score well without knowing the material. Enforce strict symmetry:
- **Global longest-is-correct cap**: Across a full exam suite, the rate at which the single longest option is the correct answer **MUST be `<= 32%`** (ideal target: **`15%–28%`**, near uniform chance or slightly below).
- **Per-paper longest-is-correct cap**: Any individual paper with `>= 4` non-official MCQs **MUST keep its longest-is-correct rate `<= 38%`**.
- **Length ratio**: Keep `len(correct) / median(len(distractors))` balanced (target `<= 1.30`).
- **Conciseness**: Keep each MCQ option focused on a single claim (`<= 240` characters / `~35` words).

### Zero Structural & Visual Giveaways
- **No option emphasis**: Zero bold (`**...**` or `*...*`) emphasis inside MCQ options.
- **No multi-clause `;` dumps**: Never stack 2–3 clauses joined by semicolons inside the correct option to make it sound "more textbook complete".
- **No unprompted absolutist giveaways**: Avoid strawman absolutes in distractors (`always`, `never`, `100%`, `exclusively`, `solely`, `automatically`, `eliminates any`, `removes all`, `guarantees that`, `completely impossible`) unless mirrored symmetrically across options when testing strict logical quantifiers.
- **Key balance**: Distribute correct keys evenly across `A`, `B`, `C`, and `D` within every paper.
- **Preserve Official Wordings**: Retain authentic past/course quiz wording faithfully, scrubbing only accidental formatting bias (such as bolded words inside an option).

---

## 4. Daily Practice Papers vs. Formal Mock Papers

Enforce a clean two-tier boundary between daily learning papers and formal exam simulations:

| Surface Element | Daily Practice Papers (`一轮/二轮日常测试卷`) | Formal Mock Papers (`阶段模考 / 考前全真模拟`) |
| --- | --- | --- |
| **Cover & Rubric Formulas** | **Zero** unprovided closed-book formula/threshold leaks | **Zero** unprovided formulas; print ONLY the official exam formula sheet verbatim |
| **Planning / Outline Box** | May include a **formula-free generic `_Method Guide_`** showing reasoning order (no content answers, no formula hints) | Strictly neutral (`Planning Space (Optional)`) — **zero** outline hints or structural acronyms (`PEEL`, etc.) |
| **Instructions & Coaching** | Concise exam-style rules; instructional language allowed outside test stems | **100% Formal Exam Language** — zero study-coaching text, zero native-language hints, zero score-scaling commentary |
| **Written Tasks** | Guided structure steps (formula-free) allowed | Official exam prompt format, word limits, and reporting rules only |

### Unprovided Closed-Book Knowledge Must Stay Hidden
Never spoil closed-book formulas, critical constants, assumptions, or decision rules on cover boxes, instructions, or planning pads — including items such as $z$-bounds ($\mu \pm 1.96\sigma$), $F$/$\text{MS}$ identities, Bonferroni $\alpha/c$, sample-size heuristics ($50 + 8m$, $104 + m$), or collinearity cutoffs — unless the real exam itself prints them on the candidate sheet.

---

## 5. Answer Key & Rubric Completeness

Every student paper requires a paired Answer Key covering:
1. **100% Q-Number Parity**: Every question (`Q1..QN` and every constructed task) resolves cleanly with zero numbering drift.
2. **Per-Option Diagnostics**: State not only why the correct option holds, but specifically **what misconception makes each distractor wrong**.
3. **Transparent Marking Rubrics**: Provide full worked intermediate steps for numerical items, APA/house-style reporting models for data outputs, and explicit mark allocation bands (`踩分点`) for SAQs and essays.
4. **Provenance Ledger**: Track official/adapted source identity in the key (never on the student paper).
