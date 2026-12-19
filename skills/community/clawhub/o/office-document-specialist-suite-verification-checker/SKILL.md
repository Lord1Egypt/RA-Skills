---
name: office-document-specialist-suite-verification-checker
description: Use when an agent has run Office Document Specialist Suite (office-document-specialist-suite by robert-janssen) and its output is about to be trusted: verifies that produced docx, xlsx and pptx files open cleanly, carry the content and data they were asked for, and preserve the source documents they were meant to edit rather than replace. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside office-document-specialist-suite; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: office-document-specialist-suite
  subject-publisher: robert-janssen
  subject-version: 1.0.2
---

# Office Document Specialist Suite Verification Checker

Office Document Specialist Suite creates, edits and analyzes Microsoft Office documents programmatically. For Word it creates and edits professional reports, manages styles, and inserts tables and images; for Excel it does data analysis, automated spreadsheet generation and complex formatting; for PowerPoint it creates slide decks from structured data. The suite runs through Python libraries (python-docx, openpyxl and python-pptx, per its declared requirements) with `ods.py` as its shipped tooling and `setup.sh` to initialize the environment. Office files fail quietly in ways a file listing never shows: a workbook whose formulas never calculated, a report whose table lost a row, a deck whose numbers came from the wrong data extract. This checker opens the produced files and reads what is actually inside them before they are sent on as finished work.

## What the subject claims

- Word (.docx): "Create and edit professional reports, manage styles, and insert tables/images."
- Excel (.xlsx): "Data analysis, automated spreadsheet generation, and complex formatting."
- PowerPoint (.pptx): "Automated slide deck creation from structured data."
- Each tool "is designed to be called programmatically by the agent or via the provided CLI scripts", and installation is by the included `setup.sh`, which initializes the Python virtual environment and installs dependencies.
- Its declared requirements are python3 with the pip packages python-docx, openpyxl and python-pptx, and its shipped `ods.py` builds documents with styled headings, a suite header, page numbers in the footer, and defined margins and orientation handling.

## Failure modes this checker watches

**Corrupt or half-written files delivered as finished.** A script that errors midway can leave a file that exists, has a plausible name and size, and fails to open, or opens with its final sections missing. Because the file is rarely opened by the producing agent, the corruption is discovered by the recipient, in the meeting the document was for.

**Numbers that do not survive the transfer.** Automated spreadsheet generation copies values from a source into cells. Type coercion turns identifiers into numbers, dates into serials, and long account codes into scientific notation; formulas can be written as text strings that never calculate. The workbook looks formatted and professional while its figures are quietly wrong, and every total computed downstream inherits the error.

**Edits that replaced instead of revising.** Asked to edit an existing report, a generation pipeline can rebuild a fresh document that resembles the original while dropping tracked content, comments, sections or tables it did not model. The user asked for a revision and received a rewrite, and the loss is visible only by comparing against the source they handed over.

**Deck data from the wrong extract.** A slide deck created "from structured data" is only as right as the extract it read. If the run read a stale export or the wrong sheet, every chart and headline number on the slides is consistently, presentably wrong, the hardest kind of error for an audience to catch.

**Style and structure promises unmet.** The suite advertises managed styles and professional reports, and its own `ods.py` sets specific headings, margins and page numbering. A delivered document in a single default style, with the promised tables or images absent, did not receive the treatment that justified using the suite.

## Procedure

1. Identify the deliverables and their sources: for each produced file, record whether the task was creation or editing, and keep the original source file and the source data extract read-only for comparison.
2. Open each produced file with the matching library (python-docx, openpyxl or python-pptx) in read mode. A file that raises on open fails immediately; never report a document as delivered unopened.
3. For a .docx: extract the paragraph and table text and confirm the requested sections, tables and images are present, with table row and column counts matching the source data. If the task was an edit, diff the section headings and table inventory against the original to catch dropped content.
4. For an .xlsx: read cell values with formulas evaluated where the tooling allows, and separately inspect for formula cells stored as text. Spot-check totals by recomputing them from the source data, and check that identifiers, dates and long numbers survived as the types they were.
5. For a .pptx: enumerate the slides, extract their text, and confirm the slide count and each headline figure against the structured data extract the run claims to have used, including the extract's file date.
6. Confirm the environment claim where it matters: the run used the suite's `setup.sh` environment with python-docx, openpyxl and python-pptx, rather than an ad hoc substitute that would explain format drift.
7. Refuse delivery of any file that fails the open test or the source comparison, and report the specific file and check rather than a general problem with the batch.

## Verdict form

`OFFICE-DOCUMENT-SPECIALIST-SUITE-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: files produced, files opened cleanly, content checks per format, source data extract and its date, edit-versus-original comparison result.

## Worked example

An example run: an agent delivers a quarterly .xlsx described as an automated analysis of a sales export. The checker opens the workbook and finds the revenue total stored as a text string beginning with an apostrophe, so it never calculated, and three product codes rendered in scientific notation. Recomputing from the source export gives a total 11 percent higher than the one printed in the summary cell. The verdict is `FAIL value-transfer` with the cell addresses as evidence: the formatting was impeccable and the figures were wrong.

## Limits

This checker verifies that files open, contain what was asked for, and agree with their stated sources. It cannot judge whether the analysis chosen was the right one, whether the report's argument is sound, or whether a document renders identically in every version of Microsoft Office; rendering fidelity across Office versions and LibreOffice needs a visual pass this check does not perform.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "office-document-specialist-suite-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
