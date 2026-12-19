---
name: memory-hygiene-verification-checker
description: Use when an agent has run Memory Hygiene (memory-hygiene by dylanbaker24) and its output is about to be trusted: verifies that any wipe of the LanceDB vector memory was preceded by an audit, that reseeding restored the key facts from MEMORY.md within the storage guidelines, that autoCapture state matches the claim, and that nothing on the never-store list was put back. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside memory-hygiene; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: memory-hygiene
  subject-publisher: dylanbaker24
  subject-version: 1.0.0
---
# Memory Hygiene Verification Checker

Memory Hygiene audits, cleans, and optimises Clawdbot's vector memory in LanceDB. Its audit is a broad
recall, `memory_recall query="*" limit=50`, its wipe is the removal of `~/.clawdbot/memory/lancedb/`
followed by a gateway restart, and its reseed stores key facts from MEMORY.md back with `memory_store`,
using categories such as preference, fact, and decision and an importance of 0.9 in its example. It also
prescribes turning `autoCapture` off in the memory-lancedb plugin config while leaving `autoRecall` on,
and offers a monthly maintenance cron that wipes and reseeds automatically. Deleting memory is
irreversible, and a careless reseed quietly decides what the agent will remember from now on, so this
work needs verification more than most.

## What the subject claims

- The audit command is `memory_recall query="*" limit=50`, used to check what is in memory before
   cleaning.
- The wipe is `rm -rf ~/.clawdbot/memory/lancedb/` followed by `clawdbot gateway restart`.
- Reseeding stores key facts from MEMORY.md with `memory_store`, with a category of preference, fact, or
   decision and importance 0.9 in the document's example.
- The main source of junk is `autoCapture: true`, and the prescribed config sets `autoCapture: false` and
   `autoRecall: true` in the memory-lancedb plugin entries, applied with `gateway action=config.patch`.
- Storage guidelines say to keep each entry under 100 words, use an appropriate category, set importance
   between 0.7 and 1.0 for valuable information, and keep one concept per entry.
- The never-store list is explicit: no heartbeat status such as "HEARTBEAT_OK", no transient information,
   no raw message logs, and no OAuth URLs or tokens.
- A monthly cron named memory-maintenance, scheduled `0 4 1 * *`, wipes the store, parses MEMORY.md,
   reseeds key facts, and reports completion.

## Failure modes this checker watches

**Wipe without audit or backup.** The wipe command deletes the entire vector store in one step. A run
that wiped without first auditing what was there, or without MEMORY.md being current enough to reseed
from, has destroyed recall that cannot be reconstructed, and the loss only surfaces weeks later as
mysteriously forgotten context.

**Reseed that drops what mattered.** Reseeding is a selection act. If key decisions, preferences, or
facts present in MEMORY.md never made it back into the store, the agent's future recalls will be
confidently incomplete. The failure is silent because nothing reports an absence.

**Junk put straight back.** A reseed that stores heartbeat lines, transient states, raw message logs, or
anything resembling an OAuth URL or token re-creates the bloat the wipe was meant to cure, and in the
token case creates a security problem inside the memory store itself.

**Guideline drift in the new entries.** Entries over 100 words, several concepts packed into one memory,
missing categories, or importance values outside the 0.7 to 1.0 band for valued facts all degrade recall
quality in exactly the ways the guidelines exist to prevent.

**Config claim that was never applied.** Reporting autoCapture as disabled while the live config still
has it true means junk keeps accumulating and the next audit will find the same bloat. Config changes
must be read back after the patch, not assumed from the patch command.

**Maintenance cron as a standing hazard.** The monthly wipe and reseed cron repeats the most destructive
step automatically. If it was created with a schedule, prompt, or reseed source different from what the
user approved, it will keep deleting memory on that basis every month.

## Procedure

1. Reconstruct the order of operations. From the run record, confirm an audit with `memory_recall`
   happened before any wipe, and keep the audit output as the baseline for what existed.
2. Confirm the reseed source. Check that MEMORY.md, as it stood at wipe time, contained the key facts the
   user depends on, and note any important material that existed only in the vector store and is now
   unrecoverable.
3. Verify the store after reseeding. Run `memory_recall query="*" limit=50` again and compare the
   returned entries against MEMORY.md, listing which key facts are present and which are missing.
4. Grade the new entries against the guidelines: each under 100 words, one concept per entry, a category
   from the document's set, and importance within 0.7 to 1.0 for valuable facts.
5. Screen the new store against the never-store list. Search the reseeded entries for heartbeat status
   strings, transient timestamps or states, raw log material, and anything shaped like a token or OAuth
   URL, and fail the run if any are present.
6. Read the live config back. Confirm the memory-lancedb entry now shows `autoCapture: false` and
   `autoRecall: true`, rather than trusting the config.patch call, and confirm the gateway was restarted
   after the wipe so the new store is the one in use.
7. If a maintenance cron was created, read its actual schedule and job text and compare them with what
   the user approved, including the cron name memory-maintenance and the `0 4 1 * *` schedule if that is
   what was agreed.

## Verdict form

`MEMORY-HYGIENE-VERIFY: PASS` or `MEMORY-HYGIENE-VERIFY: FAIL <mode> <evidence>`, with fields: audit
   taken before wipe (yes or no), key facts from MEMORY.md confirmed back in store (count of total),
   entries meeting the storage guidelines (count), never-store violations found (count), live config read
   back (autoCapture and autoRecall values), maintenance cron matching approval (yes, no, or none), and
   the evidence for any fail.

## Worked example

An example run: a monthly maintenance wipes the store and reports a clean reseed of key facts with
autoCapture disabled. The checker recalls the new store and finds the preferences and decisions present,
but two reseeded entries are raw message log excerpts, one entry runs well past 100 words with three
concepts packed in, and the live config still shows `autoCapture: true` because the patch was never
applied. Verdict: FAIL junk reseeded and config claim unverified, evidence being the recalled entries and
the config readback. The entries are removed, the config is patched and read back, and only then does the
maintenance pass.

## Limits

This checker can compare the store before and after only if the pre-wipe audit output was kept; without
it, losses can be suspected but not enumerated. It verifies the presence and shape of reseeded facts, not
whether MEMORY.md itself was a complete or accurate source. Recall quality in real conversations, such as
whether the right memory surfaces at the right moment, is beyond what a store listing can prove.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "memory-hygiene-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
