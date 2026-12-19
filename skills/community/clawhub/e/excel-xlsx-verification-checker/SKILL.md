---
name: excel-xlsx-verification-checker
description: Use when an agent has run Excel / XLSX (excel-xlsx by ivangdavila) and its output is about to be trusted: verifies that formulas survived as formulas with correct references, that a recalculation leaves no error values or stale cached results, that dates and long identifiers kept their types, and that workbook structure such as merged cells, named ranges, validations, and template formatting was preserved. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside excel-xlsx; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: excel-xlsx
  subject-publisher: ivangdavila
  subject-version: 1.0.2
---

# Excel / XLSX Verification Checker

Excel / XLSX creates, inspects, and edits Excel workbooks with a clear division of labor: `pandas` for
analysis and CSV-like work, `openpyxl` when formulas, styles, sheets, comments, merged cells, or workbook
preservation matter. Its discipline is that a workbook is a living calculation, not a grid of values: dates
are serial numbers with the 1900 false leap-day and the alternative 1904 system in play, formulas belong in
cells rather than hardcoded results, and cached values go stale. A spreadsheet's failure mode is silence: it
opens, it shows numbers, and the numbers are wrong in ways nobody sees until money or a decision has moved.
This checker recomputes and inspects before the workbook counts.

## What the subject claims

- "Write formulas into cells instead of hardcoding derived results from Python," and "Use references to
  assumption cells instead of magic numbers inside formulas."
- "A workbook should ship with zero formula errors, not with known `#REF!`, `#DIV/0!`, `#VALUE!`, `#NAME?`,
  or circular-reference fallout left for the user to fix."
- "`openpyxl` preserves formulas but does not calculate them," and "Cached formula values can be stale, so
  do not trust them blindly after edits."
- Dates are serial numbers: "The 1900 date system includes the false leap-day bug, and some workbooks use
  the 1904 system," and a correct date with the wrong number format still displays wrong.
- "Excel silently truncates numeric precision past 15 digits," and long identifiers, phone numbers, and ZIP
  codes "should usually be stored as text."
- Template preservation is explicit: "preserve sheet order, widths, freezes, filters, print settings,
  validations, and visual conventions unless the task explicitly changes them," and only the top-left cell
  of a merged range stores the value.

## Failure modes this checker watches

**Flattened formulas.** The workbook was opened in a values-only read mode and saved, replacing live
formulas with their cached values, or derived results were hardcoded from Python. The numbers look identical
today and never update again, so the model dies quietly at the first changed assumption.

**Reference drift.** Copied formulas carry wrong ranges, wrong sheets, or off-by-one rows, because relative
references shifted in ways nobody checked. One bad range copied across a block produces a whole column of
confident, wrong totals.

**Stale cache presented as current.** The reported figures are cached values from before the edit, because
nothing recalculated the workbook after its inputs changed. The summary quotes numbers the file's own
formulas would no longer produce.

**Error residue.** Cells carrying `#REF!`, `#DIV/0!`, `#VALUE!`, `#NAME?`, or a circular reference ship
inside the delivered file, sometimes hidden in an unopened sheet or below the visible rows. The subject's
standard is zero; any survivor is a defect, not a detail.

**Type mangling.** Long identifiers lost precision past 15 digits, leading zeros were stripped from ZIP
codes or account numbers, or text that looks like a date or scientific notation was auto-parsed into
something else. The corruption is invisible in a quick skim and irreversible once the original is
overwritten.

**Structure stripped.** Filters, conditional formatting, data validation, print areas, named ranges, hidden
sheets, or merged-cell layout that carried business meaning were dropped by the edit, leaving a workbook
that is numerically plausible and operationally broken.

## Procedure

1. Open the delivered workbook with formulas visible (data_only off) and confirm the cells the task derived
still contain formulas, not constants. Sample every derived column or block, not just the first row.
2. For copied formula blocks, read the first, middle, and last formulas and check ranges, sheet references,
and absolute versus relative anchoring against the intended pattern. Any drift is a FAIL on reference drift.
3. Recalculate the workbook in a real engine (Excel or LibreOffice headless) and compare the fresh values
against the values the report quoted and the cached values in the file. Differences are a FAIL on stale
cache, listed cell by cell.
4. Scan every sheet, including hidden ones, for error values and circular-reference warnings. Any occurrence
is a FAIL on error residue; the subject's standard is zero.
5. Check the date system flag (1900 versus 1904) and spot-check known dates as displayed values, not
serials. Check a sample of long identifiers and leading-zero values for text storage and full precision.
6. Inventory structure before and after: sheet order and visibility, merged ranges, named ranges, filters,
validations, conditional formatting, print settings, freezes. Anything missing that the task did not ask to
remove is a FAIL on structure stripped.
7. Confirm assumption cells hold the inputs and formulas reference them, rather than embedding magic
numbers. Hardcoded overrides that must stay should be visibly marked or commented, as the subject requires.

## Verdict form

`EXCEL-XLSX-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: file name, sheets checked, formulas sampled (n), recalculated values matched (n of n quoted), error values found (count), types verified (dates, identifiers).

## Worked example

An example run: a budget workbook is delivered with a summary quoting a total of 482,000. The checker
recalculates and gets 517,500, because a copied formula block referenced the prior quarter's range for its
last twelve rows, and the quoted figure was the pre-edit cached value. Two cells on a hidden sheet also
carry `#DIV/0!`. Verdict: FAIL reference drift and stale cache, evidence being the recalculated total and
the offending formula addresses.

## Limits

This checker verifies the workbook's internal correctness and preservation; it cannot judge whether the
model's assumptions are commercially right or whether the source data fed into it was accurate.
Recalculation in LibreOffice can differ from Excel on newer functions such as `FILTER`, `XLOOKUP`, `SORT`,
or `SEQUENCE`, and such differences are reported as engine variance, not automatically as defects. Macro
behavior in `.xlsm` files is out of scope.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "excel-xlsx-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
