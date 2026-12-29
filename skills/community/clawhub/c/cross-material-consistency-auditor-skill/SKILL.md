---
name: cross-material-consistency-auditor
slug: cross-material-consistency-auditor-skill
displayName: Cross-Material Consistency Auditor
version: "1.1.0"
description: "This skill should be used when two or more materials on the same topic or event need to be compared for cross-material consistency before publication. It identifies mismatched numbers, product names, fact wording, terminology, source attributions, structural promises, and cross-platform expression drift across articles, press releases, slide decks, web pages, white papers, and social posts. It produces a diff matrix with severity ratings and recommended unified wording, without modifying originals. Trigger keywords: 口径审计, 跨材料核对, 多平台一致性, 口径不一致, consistency audit, cross-material check, PR vs 稿, 初稿 vs 通稿, multi-platform review, fact drift."
description_zh: 跨材料口径一致性审计
description_en: Cross-material consistency auditor
not_for:
  - Fact-checking a single document against primary sources (use claim-to-source-auditor)
  - Internal quality review of one standalone material (use a content-review skill)
  - Translation quality assessment or copy editing
  - Modifying or unifying the compared materials automatically
agent_created: true
---

# Cross-Material Consistency Auditor

Compare two or more explicitly supplied materials on the same topic. Report discrepant claims and propose unified wording without editing the originals. Agreement between drafts is not proof; use a designated authoritative source for factual arbitration where one is available. Single-document fact-checking, translation quality, and copy editing are separate tasks.

## Input

Record each material's label, path, publication date, edition and status. Capture the product version, covered reporting period, the as-of date, population and units separately. Record the designated authority and reason; if none exists, make comparisons without declaring a draft correct solely because it is first or oldest. Honor an explicit comparison scope. Unreadable or unparseable assets are gaps, not agreement.

## Workflow

1. **Extract.** Record source locator and context for numbers, official product names, factual wording, terminology, source attribution and structural promises. Use the optional local `scripts/extract_and_diff.py` helper for UTF-8 plain-text extraction and candidate differences against the first item. A helper run requires distinct readable inputs and a new output path; it is not a claim verifier, a document renderer, or a complete pairwise audit. The optional `CONSISTENCY_PRODUCT_TERMS` variable configures product terms; do not invent a reference glossary.
2. **Align before comparing.** Pair the same entity, version, reporting window, population and unit. Document rounding and speech-versus-copy adaptations that preserve meaning. Use a separate row for each version or non-equivalent definition. Flag common-source errors even when every draft repeats them.
3. **Classify.** P0: materially wrong number, fact, legal status, or product identity; blocks publication until corrected and rechecked. P1: unresolved attribution, date/version discrepancy or framing difference that may change interpretation; requires human disposition. P2: non-material differences in phrasing, layout or depth. Version/date differences with material factual impact are P0. Equal numbers across different time windows are unresolved until the windows are aligned.
4. **Recommend.** For P0/P1, provide proposed wording, source and affected locations. If the authoritative source is wrong, disputed or unavailable, mark the issue unresolved and state the evidence needed; do not copy the source error or invent new wording as fact. If a source changes, invalidate only the affected decisions and recompare them against the new source revision.
5. **Report and stop.** Use the bundled templates. The report records what was compared, what could not be read, allowed adaptations, unresolved issues, and the reviewers who need to decide. Suggestions are read-only. Do not apply corrections, update published versions or mark an unresolved P0 ready.

On request, add a claim-coverage matrix to the audit report without changing the standard output files. Record one coverage state per in-scope claim and material: `present`, `approved omission`, `required but absent`, or `unreadable`. An omission is approved only when the channel contract or reviewer allows it and the surrounding copy does not imply a broader claim. A missing qualifier in an otherwise retained claim is changed meaning, not condensation. For example, omitting a metric entirely may be allowed in a short post; retaining it but losing its sample restriction is not equivalent.

## Output

The audit includes scope, diff matrix (dimension, locators, wording, issue, severity, evidence, proposed wording, affected materials), unified wording and a cross-channel view if applicable. Retain the wrapper filenames `01-extracted-claims.json`, `02-diff-matrix.md`, `03-audit-report.md`, and `04-unified-wording.json` when a run directory is requested. If files cannot be compared as intended, report partial coverage and do not mark the review passed.
