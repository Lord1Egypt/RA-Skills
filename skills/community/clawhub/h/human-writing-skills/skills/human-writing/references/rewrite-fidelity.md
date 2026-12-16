# Rewrite Fidelity & Source Boundaries

Use this card whenever rewriting an existing draft, localizing/translating, or working with factual sources and style samples.

## 1. Preserve Meaning & Claim Scope

- Keep the original argument's certainty level intact: never turn hedged claims (*may*, *suggests*, "可能") into absolutes (*proves*, "必然").
- Never flatten purposeful ambiguity, irony, self-correction, or a speaker's hedged retreat into tidy neutral prose.
- Preserve every protected literal unless explicitly asked to update it:
  - Numbers, dates, currencies, percentages, units
  - Citations, DOIs, URLs, file paths, code blocks, identifiers
  - Proper nouns, technical terms, and direct quotations

## 2. Separate Truth From Style

- **Authoritative facts** (`--context`, `--source`, user-supplied notes): Govern what happened, what was measured, and what can be claimed. If evidence is missing, narrow the claim or name the gap—never invent personal product tests, interviews, quotes, or statistics.
- **Voice / style samples** (`--reference`): Govern rhythm, sentence length, diction, and register ONLY. Never copy names, anecdotes, facts, or imagery from a style sample into the target piece.

## 3. Translationese Check (Localized / Translated Prose)

- Re-order clauses for target-language information flow instead of mirroring source-language subject-heavy openers or passive voice.
- Replace calques ("做出一个决定" -> "决定", "在……的背景下" -> direct cause/time, "进行了深入的探讨" -> "讨论了") and keep natural pronouns rather than repeating explicit third-person pronouns in every clause.

## 4. Minimal Verification

If deterministic tools are available, check `verify_protected_content` and `verify_fidelity` after editing. Unchanged numbers do not prove unchanged meaning—review any changed causal verb or qualifier.
