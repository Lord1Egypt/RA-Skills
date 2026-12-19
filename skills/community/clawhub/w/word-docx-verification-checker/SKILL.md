---
name: word-docx-verification-checker
description: Use when an agent has run Word / DOCX (word-docx by ivangdavila) and its output is about to be trusted: verifies that the edited DOCX preserved its styles, numbering definitions, tracked changes and comment anchors, that no deleted text or stale field output hides in the XML parts, and that the file survives a round trip through another editor without layout drift. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside word-docx; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: word-docx
  subject-publisher: ivangdavila
  subject-version: 1.0.2
---

# Word / DOCX Verification Checker

Word / DOCX creates, inspects, and edits Microsoft Word documents by treating a `.docx` as what it is: a ZIP
of OOXML parts including `word/document.xml`, `styles.xml`, and `numbering.xml`, plus headers, footers, and
relationship files. Its whole discipline is that visible text is not the full document, and that styles,
numbering, sections, tracked changes, and fields each live in their own layer. That is exactly why its
output needs independent verification: a document can render beautifully while its numbering state, comment
anchors, or field caches are quietly broken, and the damage only appears when the recipient opens,
refreshes, or re-edits the file. This checker inspects the package, not just the page.

## What the subject claims

- "A `.docx` file is a ZIP of XML parts, so structure matters as much as visible text," with critical parts
  `word/document.xml`, `styles.xml`, `numbering.xml`, headers, footers, and relationship files.
- "Text may be split across multiple runs; never assume one word or sentence lives in one XML node."
- Numbering is its own system: "`abstractNum`, `num`, and paragraph numbering properties all matter, so
  restart behavior is rarely 'visual only'."
- Page layout is section-level: margins, orientation, headers, footers, and page numbering, with first-page
  and odd/even headers able to differ inside one document.
- In tracked-change workflows, "only the changed span should look changed," and for review documents the
  default is minimal replacements over wholesale paragraph rewrites.
- Delivery requires a round-trip check, because "A document that passes a text check can still fail on
  pagination, table widths, or reference refresh after the recipient opens it."

## Failure modes this checker watches

**Hidden revision residue.** Deleted text still sits in the XML as revision markup, or comments and review
metadata survive an edit that claimed to deliver a clean final. The recipient accepts all changes later and
text the sender believed gone reappears, which in a legal or business review document can disclose exactly
what was meant to be removed.

**Numbering state corruption.** A list looks right on screen but its `abstractNum` and `num` definitions
were disturbed, so it restarts, flattens, or renumbers itself when the file is reopened or converted. The
visible check passes; the structural check is the only one that catches it.

**Orphaned anchors.** An edit moved text without preserving the surrounding structure, breaking comment
ranges, bookmarks, footnotes, or cross-references. The document reads fine until someone clicks the
reference or updates fields and lands nowhere.

**Stale field output.** Tables of contents, page numbers, dates, and cross-references display cached values
that no longer match the document. Everything looks correct until the recipient refreshes fields and the TOC
or references change into something wrong.

**Style and section drift.** Copied content imported foreign styles and numbering definitions, or a header
fix touched only the default header while first-page and odd/even headers differ. Pagination, table widths,
and headers then shift in LibreOffice or Google Docs even though Word looked perfect.

**Overbroad rewrite.** A one-clause change was delivered as a whole-paragraph replacement, so the tracked-
change record shows noise instead of the single changed span, destroying the review context the workflow
existed to preserve.

## Procedure

1. Unzip the delivered file and inventory its parts against the source file: `word/document.xml`,
`styles.xml`, `numbering.xml`, headers, footers, comments, footnotes, and relationship files. A part that
vanished or appeared without explanation is a finding.
2. Search `document.xml` for revision markup (insertions and deletions) and for the specific strings the
edit was supposed to remove. Deleted text still present in XML is a FAIL on hidden revision residue.
3. Diff the numbering definitions: compare `abstractNum` and `num` entries and paragraph numbering
properties before and after. Confirm list restart behavior matches the visible intent, not just the visible
indent.
4. Check every comment anchor, bookmark, footnote reference, and cross-reference ID against its target part.
An ID with no matching target, or a relationship entry pointing at a missing part, is a FAIL on orphaned
anchors.
5. Compare field instructions against their cached results: TOC entries against actual headings, cross-
references against their targets. Flag any cached value that a field update would change.
6. Compare the style set before and after. New styles imported by paste, or a parallel style system invented
beside the document's own, are a FAIL on style drift unless the task asked for them.
7. For tracked-change work, measure the change span: if a small requested change produced paragraph-scale
revision markup, record a FAIL on overbroad rewrite.
8. Round trip the file: open or convert it with a second engine (LibreOffice or Google Docs) and compare
pagination, table widths, and headers against the Word rendering. Drift beyond the task's tolerance is a
FAIL.

## Verdict form

`WORD-DOCX-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: file name, parts compared, revision markup found (count), numbering definitions matched (yes/no), anchors checked (n), round-trip result.

## Worked example

An example run: an agent delivers a contract draft described as "final, all changes accepted." The checker
unzips the file and finds deletion markup still present in `word/document.xml`, including a removed
liability clause readable in full, plus a comment anchor whose comment part is missing. The rendered page
looked clean; the package was not. Verdict: FAIL hidden revision residue, evidence being the deletion
elements and the orphaned comment anchor ID.

## Limits

This checker verifies package structure and internal consistency. It cannot judge whether the document's
words are legally or commercially right, whether the prose says what the user meant, or how every future
editor version will render the file. Field refresh behavior is checked against the targets visible in the
package; a full refresh inside Microsoft Word itself remains the final word for Word-specific field engines.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "word-docx-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
