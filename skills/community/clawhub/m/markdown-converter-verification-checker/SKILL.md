---
name: markdown-converter-verification-checker
description: Use when an agent has run Markdown Converter (markdown-converter by steipete) and its output is about to be trusted: verifies that the converted Markdown preserves the source document's headings, tables, lists, and links, that the right input file and format hint were used, and that OCR, transcription, or Azure Document Intelligence output was not silently degraded. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside markdown-converter; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: markdown-converter
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Markdown Converter Verification Checker

Markdown Converter turns files into Markdown with `uvx markitdown`, covering PDF, Word (.docx), PowerPoint (.pptx), Excel (.xlsx, .xls), HTML, CSV, JSON, XML, images with EXIF and OCR, audio with transcription, ZIP archives, YouTube URLs, and EPubs. The converted text usually feeds an LLM or an analysis step directly, so a conversion that quietly drops a table column, flattens headings, or garbles a scanned page does not announce itself. It just becomes the record everyone downstream trusts. This checker re-reads the source beside the output before that happens.

It treats the converted Markdown as a claim about the source document, and it asks for the source's own evidence for that claim, element by element.

## What the subject claims

- Conversion runs through `uvx markitdown input.pdf`, with `-o output.md` to save to a file, and no installation required.
- "Output preserves document structure: headings, tables, lists, links."
- Images are handled with "EXIF + OCR" and audio with "EXIF + transcription."
- ZIP input "iterates contents," so every file inside the archive is converted.
- For stdin input, `-x EXTENSION`, `-m MIME_TYPE`, and `-c CHARSET` hint the format, and `-d` with `-e ENDPOINT` routes difficult PDFs through Azure Document Intelligence.
- The notes say the "First run caches dependencies; subsequent runs are faster," and recommend `-d` "For complex PDFs with poor extraction."

## Failure modes this checker watches

**Structure loss.**
Headings collapse into plain paragraphs, table rows merge, or list nesting flattens. The text still reads smoothly, so nobody notices that the document's actual organization, the part a reader navigates by, is gone.

**Silent table damage.**
A spreadsheet or PDF table converts with shifted columns, dropped rows, or numbers attached to the wrong headers. Downstream analysis then computes correct answers from misaligned data, which is worse than an obvious failure.

**Wrong-source conversion.**
The agent converts a stale copy, the wrong file from a folder of similar names, or a ZIP whose contents were only partly iterated. The Markdown is clean and complete looking, and it describes a different document than the one requested.

**OCR and transcription presented as exact text.**
Scanned pages and audio come back as fluent prose with no marker of uncertainty. Misread names, figures, and negations enter the record wearing the authority of a quotation.

**Hint and charset mismatch.**
Stdin conversion without the right `-x` or `-c` hint misdetects the format or mangles non-ASCII characters. The output is subtly corrupted text that passes a casual skim.

**Plugin and endpoint variance.**
A conversion run with `--use-plugins` or routed through Azure Document Intelligence with `-d` can produce materially different text from a plain run, above all on scanned or complex PDFs. If the report never states which route produced the output, a later plain re-run that disagrees looks like an error when it is really a different instrument.

## Procedure

1. Confirm the source: record the exact input path, its format, and its modification time, and confirm it is the file the user actually asked to convert.
2. Re-read the source's structure independently: count its headings, tables, and list blocks (from the document itself, not the output), then count the same elements in the Markdown and compare.
3. Spot-check three table rows or data records from the source against the output, checking that values sit under the correct headers.
4. Check that links in the source survive as links in the output, and that no section present in the source is absent from the output.
5. For image, audio, or scanned PDF input, flag the output as OCR or transcription derived, and verify any name, date, or figure that will be quoted against the original media.
6. For ZIP input, list the archive contents and confirm each member appears in the converted output.
7. If stdin was used, confirm the `-x`, `-m`, or `-c` hints matched the real format and charset; re-run with correct hints if characters look garbled.
8. Record the exact command that produced the output, including any `-d`, `-e`, `--use-plugins`, or hint flags, so the conversion can be reproduced and compared like for like.
9. Refuse to pass a conversion whose source file cannot be identified, or where a structural count differs and the difference is unexplained.

## Verdict form

`MARKDOWN-CONVERTER-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: source file, format, structure counts (source vs output), spot-checked rows, OCR/transcription flag.

## Worked example

An example run: an agent converts a quarterly report PDF to Markdown and hands it to an analysis step. The checker counts tables in the source and finds four; the output holds three, and the missing one is the regional revenue table whose rows were absorbed into a paragraph. The verdict is FAIL structure-loss, with the page and table named, and the conversion is re-run with `-d` and an Azure endpoint before the analysis proceeds.

On a passing run, the structure counts agree, the spot-checked rows sit under the right headers, and the verdict records the exact command and flags, so the next conversion of the same file can be compared against this one.

## Limits

This checker compares structure and spot samples; it does not proofread every line of a long conversion. It cannot judge whether OCR misread a word that looks plausible in context, only flag that the passage is OCR derived. It cannot verify a YouTube transcript against audio it has not listened to, and it does not assess whether the Markdown is well chosen for the downstream task, only whether it faithfully carries the source.

It also cannot always tell whether a missing element was absent from the source or dropped in conversion, unless the source can be re-read in its native form. That is why the first procedure step insists on identifying the exact input file before anything else is checked.

A checker that cannot re-read the source should say so and stop at an unverified verdict. A conversion nobody can compare against its original is a claim, not a document.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "markdown-converter-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
