---
name: pdf-verification-checker
description: Use when an agent has run Pdf (pdf by awspace) and its output is about to be trusted: verifies that merges and splits preserve page counts and order, that extracted text and tables match the source pages, that form fills landed in the right fields, and that created or watermarked PDFs contain what the run claims. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside pdf; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: pdf
  subject-publisher: awspace
  subject-version: 0.1.0
---

# Pdf Verification Checker

The Pdf skill is a processing guide covering the everyday PDF operations with Python libraries and command line tools: merging, splitting, and rotating with pypdf, text and table extraction with pdfplumber, creation with reportlab, page work with qpdf and pdftk, OCR of scanned pages with pytesseract and pdf2image, plus watermarks, image extraction, and password protection. Its outputs are files and extracted data that other work immediately builds on. A merge that drops a page, a table extraction that shifts a column, or a form field filled with the wrong value all look fine at a glance, so the output needs a page-by-page check before it counts.

## What the subject claims

- Merging with pypdf adds every page of each input in order through `writer.add_page(page)`.
- `pdftotext -layout input.pdf output.txt` extracts text "preserving layout", and `-f 1 -l 5` limits extraction to pages 1 to 5.
- pdfplumber's `page.extract_tables()` returns tables per page, and the guide's pattern builds a DataFrame with the first row as columns and exports to `extracted_tables.xlsx`.
- qpdf merges with `qpdf --empty --pages file1.pdf file2.pdf -- merged.pdf` and rotates with `--rotate=+90:1`.
- Scanned PDFs need OCR: convert pages to images with pdf2image, then run pytesseract.
- Form filling is directed to forms.md, with "pdf-lib or pypdf" named as the tools.

## Failure modes this checker watches

### Page loss or reordering in merge and split
A merge that silently drops a page, duplicates one, or orders files differently from the stated list produces a complete-looking document with a hole in it. Splitting that writes one file per page can also skip or overwrite pages when names collide.

### Extraction gaps passed off as content
Pages with scanned images yield no text from `extract_text()`, and tables on such pages vanish from pdfplumber output. An extraction reported as the document's full text may be missing exactly the pages that were images.

### Table structure corruption
pdfplumber table rows can shift cells, merge columns, or promote the wrong row to header. Exported to a spreadsheet, the numbers sit under the wrong labels and every calculation downstream inherits the shift.

### Rotation and watermark side effects
A rotate applied to the wrong page, or in the wrong direction, and a watermark merged over content it obscures, both produce files that open fine and read wrong. Encryption applied with the wrong password locks the owner out of their own output.

### Form values in the wrong fields
Form filling maps values to field names; a mismatched name puts data in the wrong box or nowhere, and the rendered form can look filled while the underlying field values disagree with what prints.

### Metadata and page count drift
A created reportlab document that paginates differently than expected, or a processed file whose metadata title and author no longer match the source, breaks records that cite the document by those fields.

## Procedure

1. List the operation, the input files, and the output file. Refuse to verify an output whose inputs are not available for comparison.
2. For merges, sum the page counts of all inputs with pypdf and compare against the merged file's page count; then compare the first line of text of each merged page against the corresponding source page to confirm order.
3. For splits, confirm one output file per source page, each with exactly one page, and spot-check that page k of the source matches split file k.
4. For text extraction, re-extract with `pdftotext -layout` independently and diff against the run's extraction; investigate any page present in one and empty in the other.
5. Identify image-only pages (no extractable text) and confirm OCR was actually run on them before accepting the extraction as complete.
6. For table extraction, re-run `page.extract_tables()` on two sample pages and compare row counts, header row, and three sample cell values against the visual table in the source.
7. For rotations, check each page's rotation value in the output against the intended page list and angle.
8. For form fills, read the field values back from the output file with pypdf and compare every field against the intended value list; do not rely on the rendered appearance.
9. For created PDFs, open the output, count pages, and extract text to confirm every intended section appears once.
10. For encrypted or decrypted outputs, confirm the file opens with the stated password (or with none, for decrypt) and that page count survived.

11. For watermarked outputs, extract text from one page and confirm the underlying content is still fully readable beneath the watermark.
12. Keep the input file list and page counts with the output, so a later reader can reconcile the files without redoing the whole inspection.

## Verdict form

`PDF-VERIFY: PASS` or `PDF-VERIFY: FAIL <mode> <evidence>`, with fields: operation, input files, output file, pages reconciled, extraction diff result, fields or tables rechecked.

## Worked example

An example run: an agent merges three contracts into one PDF and reports 24 pages. The checker sums the inputs at 9, 8, and 9 pages for an expected 26, then finds merged pages 10 and 11 both carry the text of input two's first page, showing one input was added twice and the third never added. Verdict: FAIL page-loss-or-reordering, evidence naming the page counts and the duplicated page text.

## Limits

This checker verifies structural fidelity between inputs and outputs; it cannot judge whether extracted text is a fair summary or whether a created document's content is correct. OCR accuracy itself is only spot-checked, not fully re-proofed. Files whose inputs were deleted after processing cannot be fully verified, and the verdict should say so.

A note on evidence: a pass from this checker means the output was
reconciled against the sources and artifacts named in the procedure
at the time of the check. It does not certify the subject skill in
general, and it does not transfer to later runs of the same skill,
whose outputs must be checked on their own evidence. Where any step
above could not be carried out, the verdict records that step as
unverified rather than passing it by default, and the filing names
what would be needed to complete it.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "pdf-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
