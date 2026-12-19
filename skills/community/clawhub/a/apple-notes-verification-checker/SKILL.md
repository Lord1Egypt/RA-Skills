---
name: apple-notes-verification-checker
description: Use when an agent has run Apple Notes (apple-notes by steipete) and its output is about to be trusted: verifies that notes claimed as created, edited, moved, or deleted through the memo CLI are in the state reported when listed and searched again, and that interactive selections hit the note the user intended. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside apple-notes; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: apple-notes
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Apple Notes Verification Checker

Apple Notes manages notes through the `memo` CLI on macOS: `memo notes` lists notes, `-f "Folder Name"` filters by folder, `-s "query"` searches, `-a` adds a note (with an optional title argument), `-e` edits, `-d` deletes, `-m` moves a note between folders, and `-ex` exports a note to HTML or Markdown. Most of these operations select their target through interactive prompts, which is where the risk concentrates: the note edited or deleted can be the wrong one, and the report still reads as success. This checker lists and searches the notes again after the fact, before anyone trusts that a note exists, changed, moved, or is gone.

## What the subject claims

- Listing runs as `memo notes`, folder filtering as `memo notes -f "Folder Name"`, and fuzzy search as `memo notes -s "query"`.
- A note is created with `memo notes -a`, which opens an interactive editor, or quickly with `memo notes -a "Note Title"`.
- Edit, delete, and move run as `memo notes -e`, `memo notes -d`, and `memo notes -m`, each using interactive selection of the note (and, for a move, the destination folder).
- Export runs as `memo notes -ex` and produces HTML or Markdown, using Mistune for markdown processing.
- The tool is macOS-only, requires Notes.app to be accessible with Automation permission granted, and cannot edit notes containing images or attachments.

## Failure modes this checker watches

**Wrong note selected.** Edit, delete, and move all pick their target from an interactive list. An off-by-one selection or a similar title means the note that changed is a different note than the user named, and the intended note is untouched while an unrelated one carries the edit, or is deleted outright.

**Creation reported, note absent.** `memo notes -a` opens an editor; if the editor session was abandoned or the save never completed, the subject can still report the note as added. The user then relies on a note that a fresh listing shows was never created.

**Move to the wrong folder.** A move lands the note in a folder with a similar name, or the destination selection defaults somewhere unexpected. Folder-filtered listings the user trusts (`memo notes -f`) then hide the note from where they look for it.

**Edit claimed on an uneditable note.** The subject reports an edit to a note containing images or attachments, which the tool states it cannot edit. Either the edit silently did nothing or a different, editable note absorbed the change.

**Export mismatch.** The exported HTML or Markdown is truncated, stale, or exported from a different note than the one reported, so the file handed onward does not carry the note's current content.

**Title collision.** Two notes share a title, and the listing, search, or export check matches the wrong one. Every verification step can pass against the twin while the intended note was never touched, which is why distinctive content, not title alone, has to carry the match.

## Procedure

1. Record each claimed operation: the note's title, the folder, and the operation (`-a`, `-e`, `-d`, `-m`, or `-ex`).
2. For a claimed creation, run `memo notes -s "<distinctive phrase from the note>"` and confirm a note with the claimed title and content appears; an exact-title listing check comes first, then the fuzzy search.
3. For a claimed edit, search for the new content and confirm it is present in the intended note, and search for the old content to confirm it is gone from that note.
4. For a claimed move, list both folders with `memo notes -f "Folder Name"`: the note must be absent from the source folder listing and present in the destination folder listing.
5. For a claimed deletion, search the title and a distinctive phrase; both must return nothing. Then list the folder the note lived in and confirm a neighbouring note with a similar title still exists, guarding against the wrong-note selection.
6. For an export, open the exported file and compare its title and opening content against a fresh view of the note; check the file's modification time is after the export was claimed.
7. Where the note is known to contain images or attachments, treat any claimed edit as unverified until the content check in step 3 passes, since the tool states such notes cannot be edited.

8. When two notes share a title, match on a distinctive phrase from the body rather than the title, and state in the evidence which note, by content, was verified.
9. After any operation, run a plain `memo notes` listing and confirm the overall note count moved by exactly the amount the claimed operations explain.

## Verdict form

`APPLE-NOTES-VERIFY: PASS <operation> <note-title> <folder>` or `APPLE-NOTES-VERIFY: FAIL <mode> <evidence>`; fields are the operation verified, the note title matched on re-listing, and the folder state confirmed.

## Worked example

An example run: the subject reports it deleted an old shopping list note and moved a travel note into the Trips folder. The checker searches the shopping list title and finds nothing, which looks right, but the folder listing shows a similarly titled packing list is also gone, while the deleted target was a third note that is still present. The travel note does appear under `memo notes -f "Trips"`. Verdict: `APPLE-NOTES-VERIFY: FAIL wrong-note-selected deletion removed the packing list, target note still present; PASS move travel note confirmed in Trips`.

## Limits

This checker runs on the same Mac and the same Notes account as the subject, and fuzzy search can miss notes whose wording differs from the query, so a not-found result is strong but not absolute evidence. It cannot recover a note deleted before the check, and it cannot verify notes in folders or accounts the current Automation permission does not expose. Notes synced through iCloud can change from another device between the operation and the check, so a late mismatch is reported with its timing rather than assumed to be the subject's error.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "apple-notes-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
