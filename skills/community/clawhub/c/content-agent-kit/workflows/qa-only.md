# QA only

Use when the user wants an audit, fact-check, or readiness decision without silent edits.

## Steps

1. Identify the file to audit, its format, language, channel, and whether a source ledger exists. If format or channel is missing, ask or infer from the file name and say what you assumed.
2. Read `references/qa.md` and `data-claims.md`. Load `skills/not-just-x/SKILL.md` for reference on style findings.
3. Run the no-model checks:

```text
node tools/kit.mjs check <file> --format <format> --mode content
node tools/spelling.mjs <file>
```

If a draft and final exist, also run:

```text
node tools/kit.mjs edit <draft> <final> --format <format> --mode content
```

If a workspace exists, run:

```text
node tools/kit.mjs validate <workspace>
```

4. Build a claim table. For every factual claim, find the source id and re-open the source or supplied notes. Read the sentence around each number. Mark uncheckable claims unverified.
5. Check every heading, title, and slide claim against the evidence under it. Try to falsify superlatives and absolutes.
6. Check format, register, CTA, placeholders, and disclosure notes.
7. Write or return a QA report with `Decision: PASS`, `REVISE`, or `BLOCKED` (or Indonesian `Keputusan: LULUS`, `REVISI`, `DITAHAN`). List blockers with exact quotes and the smallest fix.

## Rules

- Do not edit the audited text. Offer changes as suggestions.
- Do not give a numeric quality score or call findings proof of AI authorship.
- Findings mean "reads as generic" or "this pattern needs review", never "written by AI".
- PASS only when no blocker remains.
- If source material is missing, return BLOCKED or REVISE rather than guessing.

## Handoff

Lead with the decision. Then list blockers in priority order, each with quote, reason, and fix. Say what is already fine in one short line. Do not repeat the whole text.
