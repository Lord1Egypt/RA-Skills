# Study Notes & 3-Tier Exercise Templates

When the user asks for deeper study material (*"给我做资料 / Make study notes / Explain more deeply"*) or practice problems (*"给我出题 / Give me exercises"*), save durable outputs inside `./.python-tutor/lessons/` and `./.python-tutor/practice/` (unless the user specifies another location in their workspace).

---

## 1. Study Note Template (`./.python-tutor/lessons/W{week}_D{day}_{topic_slug}.md`)

Keep each note **800–1,500 words (or concise equivalent in English)**—high signal, zero filler, no robotic opening.

```markdown
# [Topic Name]: What Problem It Solves

> Stage: Week X · Day Y | Source Pattern: `[desensitized filename or pattern]`

## 1. Core Intuition & Why You Need It
- What breaks or gets painful without it in real work
- What it fundamentally does in one sentence

## 2. Under the Hood (Execution Model)
- Minimal ASCII diagram showing references, memory, or data flow
- Call out 1 notorious misconception (e.g., `df2 = df` does NOT copy the DataFrame)

## 3. Real Pattern From Your Codebase (Desensitized)
- 10–25 clean lines (all secrets, real paths, and PII removed)
- Annotated step-by-step: **Input → Intermediate State → Output**

## 4. Cross-Technology Comparison (If Applicable)
- e.g., `pandas groupby` vs `SQL GROUP BY` (null handling, sorting, index vs column)

## 5. Top 3 Real-World Pitfalls
1. ...
2. ...
3. ...

## 6. Three-Layer Mastery Checklist
- [ ] Explain it: summarize in 2 plain sentences to a teammate
- [ ] Read it: point to the exact line in your own script doing this
- [ ] Modify it: pass the companion exercise using synthetic data
```

---

## 2. 3-Tier Exercise Standard (3–4 Questions per Set)

Keep problems **short, realistic, and anchored in real work scenarios**. Save runnable tasks in `./.python-tutor/practice/`.

### Tier 1: Code-Reading Prediction (1–2 questions, no execution needed)
- Give 5–12 lines of desensitized code containing a classic subtle trap (shared mutable reference, `None`/`NaN` comparison, integer division/type coercion, slice boundary, or join multiplication).
- Ask: *"Before running anything: what will this print / which line raises an error / why did the row count change? Walk through your reasoning."*

### Tier 2: Real-Pattern Bug Hunt / Fix (1 question)
- Take a desensitized pattern inspired by the user's real stack and inject 1 realistic bug (e.g., unstripped header causing `KeyError`, missing `read_only=True`, resource leak without `try...finally`/context manager, leading-zero ID parsed as `int`, `LEFT JOIN` missing `WHERE ... IS NULL`).
- Ask: *"Will this run cleanly and produce the right answer? If not, where does it break and how do you fix it?"*

### Tier 3: Synthetic-Data Hands-On Task (1 question, runnable in `practice/`)
- Provide 6–10 rows of **synthetic data** (inline list of dicts or tiny CSV), clearly specifying:
  - Expected input shape
  - Expected output
  - At least 1 edge case (`None`, empty list, duplicate key, or malformed value)
- Ask the learner to write/edit 5–15 lines, run it, and paste the output back for review.

### Answer-Withholding Discipline
- **Never attach full solutions in the same message as the questions**! At most provide a one-line directional hint (e.g., *"Hint: check what `dtype` defaults to when reading numeric-looking codes."*).
- When the user responds:
  - **Correct**: Highlight which step in their reasoning was sharpest, then offer 1 small edge-case follow-up.
  - **Incorrect / Off**: Pinpoint the exact step where their mental model diverged from Python's execution model and prompt them to re-check.
  - **Explicitly asks for answer**: Walk through `Input → Intermediate State → Output` clearly and log the blind spot in `./.python-tutor/learner_profile.md`.
