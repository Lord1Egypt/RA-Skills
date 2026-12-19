---
name: nano-pdf-verification-checker
description: Use when an agent has run Nano Pdf (nano-pdf by steipete) and its output is about to be trusted: verifies that the edit landed on the intended page given the 0-based or 1-based ambiguity the subject itself warns about, that only the instructed change was made, and that the rest of the document, its page count, and its other pages are untouched. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside nano-pdf; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: nano-pdf
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Nano Pdf Verification Checker

Nano Pdf edits a PDF through one natural-language command, `nano-pdf edit deck.pdf 1 "Change the title to 'Q3 Results' and fix the typo in the subtitle"`: a file, a page number, and an instruction in plain words. That simplicity is the appeal, and it is also the risk, because a single command rewrites a document that other people will read as authoritative, and the subject's own document warns that page numbering may be 0-based or 1-based depending on version and config. This checker inspects the output PDF against the original before the edited file goes anywhere.

## What the subject claims

- The whole interface is one command form: `nano-pdf edit <file> <page> "<instruction>"`, applying edits "to a specific page in a PDF using a natural-language instruction".
- "Page numbers are 0-based or 1-based depending on the tool's version/config; if the result looks off by one, retry with the other."
- "Always sanity-check the output PDF before sending it out."
- The tool is installed as the `nano-pdf` binary (via the `uv` package `nano-pdf`, per its install metadata), so the artifact of a run is a modified PDF file, not a report.

## Failure modes this checker watches

### Off-by-one page edited
The subject itself names this failure: the page argument may be interpreted from 0 or from 1. An edit aimed at page 3 can land on page 2 or page 4, changing a page nobody meant to touch while the intended page keeps its error. Because both pages are real pages of the same document, the output looks plausible at a glance.

### Instruction overreach
A natural-language instruction such as "fix the typo in the subtitle" leaves the tool to decide what counts as the typo and what else on the page looks wrong. It may also correct a figure, reword a heading, or adjust a name that was spelled that way on purpose. Every change beyond the instruction is an unrequested edit to a document someone else owns.

### Silent collateral change
Regenerating a page can alter more than its text: fonts, layout, image rendering, links, or metadata can shift when the file is rewritten. A deck whose title is fixed but whose chart now renders differently, or whose embedded links broke, has been damaged by a successful edit.

### Wrong file or stale copy edited
The command takes a bare filename. If the agent edited a copy in another directory, an older export, or a file with a similar name, the verified-looking output is not the document that will actually be sent, and the real document still carries the original error.

### Edit claimed, never landed
A command can exit without visibly changing anything, because the instruction matched nothing or the target text was phrased differently. Reporting "title changed" from the command's success rather than from reading the output page sends a document whose title never changed.

### Instruction ambiguity resolved silently
"Fix the typo" assumes one typo. A page can hold several candidate errors, or a deliberate spelling (a brand name, a person's name) that looks like one. The tool picks its target without asking, and the output gives no sign a choice was made, so the checker compares every word on the page that changed, not only the spot the instruction pointed at.

### Multi-part instruction half done
The example instruction does two things at once, changing a title and fixing a subtitle typo. A run can complete the first, miss the second, and still be reported as done because the headline change is the visible one. Each clause of a compound instruction is a separate obligation and is checked separately here.

## Procedure

1. Keep the original PDF untouched and identify the exact output file the run produced, by path and modification time. Confirm it is the file that will be sent, not a sibling copy.
2. Establish which page was intended, in human terms (for example, "the title slide", "the third page a reader sees"), and extract the text of that page and its two neighbours from both the original and the output.
3. Confirm the instructed change appears on the intended page of the output, word for word as instructed (the new title text, the corrected spelling).
4. Confirm the neighbouring pages in the output are identical to the original in extracted text. A change on a neighbour page is the off-by-one signature; fail the run and name the page actually edited.
5. Diff the full extracted text of the output against the original, page by page. Every difference beyond the instructed change is listed and must be explained or the run fails for overreach.
6. Compare page count, and spot-check the edited page visually (render or open it) for layout, font, image, and link damage that text extraction cannot see.
7. Check document metadata (title, author) in the output against the original; a silent metadata change is recorded even when the visible edit is correct.
8. Refuse to pass an output that was only verified by the edit command's exit status. The subject's own instruction is to sanity-check the output PDF; this procedure is that check, made explicit.

9. Break a compound instruction into its clauses and verify each clause's change independently on the output page; a run that satisfies only some clauses fails as partially complete.
10. List every word that differs on the edited page, not only the instructed spot, and confirm each differing word is either part of the instruction or an accepted consequence of it.

11. Keep the original and the verified output together until the send is confirmed, so any later dispute about what changed can be settled from the pair rather than from memory.

## Verdict form

`NANO-PDF-VERIFY: PASS <file> <page> <change-confirmed>` or `NANO-PDF-VERIFY: FAIL <mode> <page> <evidence>`

## Worked example

An example run edits a pitch deck: `nano-pdf edit deck.pdf 1 "Change the title to 'Q3 Results'"`. The checker extracts text from the output and finds page 1 still reads "Q2 Results", while page 2, the agenda page, now carries "Q3 Results" in its header line. The tool had interpreted the argument as 0-based, so the edit landed one page late. Verdict: FAIL off-by-one-page, with both pages' extracted text quoted. The run is redone against the other numbering, and the recheck confirms the title page changed and the agenda page is byte-identical in text to the original.

## Limits

This checker verifies that the intended edit, and only that edit, is present in the output file. It cannot judge whether the instruction itself was wise, whether the new title is accurate for the quarter, or whether the underlying numbers in the deck are right. It also cannot detect changes in elements that neither text extraction nor a visual spot-check reveals, such as subtle colour shifts in print output; documents headed for print or legal filing deserve a fuller proof pass.

Finally, this checker works on the file produced. It cannot confirm that the file sent onward is the same file that was checked, so the verified output should be the exact artifact transmitted, identified by path and, where the channel allows, by size or digest at send time.

The pair of files, original and output, is the evidence; without the original this check could not have been run at all.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "nano-pdf-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
