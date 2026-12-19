---
name: obsidian-verification-checker
description: Use when an agent has run Obsidian (obsidian by steipete) and its output is about to be trusted: verifies that actions hit the vault actually in use rather than a guessed path, that moves and renames really updated wikilinks across the vault, and that creates, edits, and deletes landed in the intended notes and nowhere else. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside obsidian; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: obsidian
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Obsidian Verification Checker

The Obsidian skill works on a vault, which is a plain folder of Markdown notes, through the `obsidian-cli` tool: `obsidian-cli search` and `search-content` to find notes, `create` to add them, `move` to rename them while updating links, and `delete` to remove them, with direct edits to the `.md` files as an equally valid route. A vault is often someone's long-term memory, and it is also just files, so a wrong vault, a missed link update, or a delete in the wrong folder does quiet damage that surfaces weeks later. This checker confirms the run touched the right vault and that the notes and links read back the way the run claims.

## What the subject claims

- The source of truth for vaults is `~/Library/Application Support/obsidian/obsidian.json`; the active entry is the one with `"open": true`, and "Multiple vaults common... Don't guess; read config."
- `obsidian-cli print-default --path-only` reports the default vault once one is set with `obsidian-cli set-default "<vault-folder-name>"`.
- `obsidian-cli move "old/path/note" "new/path/note"` "Updates `[[wikilinks]]` and common Markdown links across the vault (this is the main win vs `mv`)".
- `obsidian-cli create` "Requires Obsidian URI handler (`obsidian://…`) working", and creating under hidden dot-folders may be refused.
- The `.obsidian/` config folder holds workspace and plugin settings and should usually not be touched from scripts.

## Failure modes this checker watches

### Wrong vault acted on
With several vaults in play (the subject names iCloud versus `~/Documents`, work versus personal), a hardcoded or assumed path sends creates, edits, and deletes into the wrong collection. The right vault never changes, the wrong one gains stray notes, and search results from the wrong vault get quoted as if they were the user's actual records.

### Move that left broken links behind
The reason to use `obsidian-cli move` instead of `mv` is the link update. If the move was done with a plain file rename, or the CLI's update missed notes that link by alias, heading, or block reference, the vault now holds `[[old/path/note]]` references pointing at nothing. The note appears renamed; the web of notes that gave it meaning is quietly torn.

### Create that silently failed or landed oddly
A `create` depends on the Obsidian URI handler and can be refused under dot-folders. An agent that reports a note created without reading it back may have produced nothing, or a note at an unexpected path (a folder interpreted differently, a duplicate with a suffixed name), and later steps build on a note that is not where anyone thinks it is.

### Search read as proof of absence
`search` matches note names while `search-content` matches inside notes and shows snippets with lines. Treating a name search with no hits as proof a topic is absent from the vault, or quoting a snippet out of its note's context, turns a finding aid into a false negative or a misquote.

### Delete or edit beyond the named note
A delete aimed at one note, or a direct edit made with a loose path or pattern, can catch a same-named note in another folder. In a plain folder of files there is no undo history inside the skill itself, so an over-broad change is discovered only when the user goes looking for the missing note.

### Canvas and attachment side effects ignored
A vault is more than its Markdown notes: `*.canvas` files are JSON that can reference notes, and attachments live in a folder chosen in Obsidian settings. A rename verified only against note links can still break a canvas that pointed at the old path, and a cleanup that treats the attachments folder as stray files can strip images out of the notes that embed them.

### Sync turning a good edit into a conflict
Vaults commonly sit inside iCloud or another sync folder, as the subject's own vault examples suggest. An edit verified immediately can be followed by a sync conflict copy or an overwrite from another device, so the state checked and the state that persists can differ through no fault of the run.

## Procedure

1. Read `~/Library/Application Support/obsidian/obsidian.json` and record which vault is marked `"open": true`; cross-check with `obsidian-cli print-default --path-only`. Every path the run touched must sit inside that vault. A run that used a hardcoded path without this check is flagged even if it happened to land correctly.
2. For each created note, read the file back at its claimed path and confirm its content matches what the run said it wrote. Check for unexpected duplicates or suffixed siblings.
3. For each move or rename, run `obsidian-cli search-content` for the old note name and the old path across the vault. Any surviving `[[wikilink]]` or Markdown link to the old location is a broken link and fails the run; also confirm the note exists at the new path with its content intact.
4. For each direct edit, diff the note against its prior state where a copy exists (sync history, backup, or version control), and confirm the change is confined to the intended passages.
5. For each delete, confirm the exact path deleted and search the vault for other notes with the same name that should still exist. Confirm they do.
6. For any conclusion drawn from search, record which command produced it (`search` for names, `search-content` for body text) and re-run the other one before treating a negative as absence.
7. Confirm nothing under `.obsidian/` was modified by the run unless the task explicitly required it.
8. Refuse conclusions quoted from snippets alone where the full note was never opened; open the note and verify the passage in context.

9. After a move or rename, search any `*.canvas` files in the vault for the old path as well, and confirm embedded attachment references in affected notes still resolve to files that exist.
10. Where the vault lives in a synced folder, re-read the changed notes after a short settling interval and confirm no conflict copies appeared and the verified content is still what is on disk.

11. Finish by re-running the run's original searches and confirming the results now match the post-run claims, so the vault as searched agrees with the vault as reported.

## Verdict form

`OBSIDIAN-VERIFY: PASS <vault> <actions-checked>` or `OBSIDIAN-VERIFY: FAIL <mode> <note-path> <evidence>`

## Worked example

An example run reorganizes a research vault: `obsidian-cli move "projects/alpha" "archive/alpha"` and the agent reports the rename complete with links updated. The checker searches the vault content for the old path and finds three notes still linking to `[[projects/alpha]]`, plus one daily note linking by an alias the move did not rewrite. The note itself moved correctly; the claim that links were updated did not hold. Verdict: FAIL move-left-broken-links, with the three note paths quoted as evidence, and the links are repaired before the reorganization is reported as done.

## Limits

This checker can verify paths, file contents, and link integrity inside the vault as it stands after the run. It cannot recover a note deleted before the run began, judge whether the vault's contents are true, or see changes made concurrently by the user in the Obsidian app while the run was in flight. Where sync services are in play, a file read back immediately may still be overwritten by a sync conflict copy later; high-stakes changes deserve a second read after sync settles.

Link checking here covers the link forms the subject names, `[[wikilinks]]` and common Markdown links. Obsidian also resolves links by alias, heading, and block reference, and embeds can point at notes in ways a text search only partly reveals; a vault that leans heavily on those forms deserves an in-app graph check as well.

A vault is a living folder, so this verdict describes the vault at the moment of checking and should be dated as such.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "obsidian-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
