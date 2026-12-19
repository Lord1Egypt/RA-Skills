---
name: memory-manager-verification-checker
description: Use when an agent has run Memory Manager (memory-manager by marmikcfc) and its output is about to be trusted: it verifies that init, detect, snapshot, and organize actually produced the three-tier memory structure they claim, that compression risk readings match the real file sizes, and that organization preserved the originals in memory/legacy. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside memory-manager; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: memory-manager
  subject-publisher: marmikcfc
  subject-version: 1.0.0
---

# Memory Manager Verification Checker

Memory Manager gives an agent a local, three-tier memory system: episodic logs under `memory/episodic/`, semantic knowledge under `memory/semantic/`, and procedural guides under `memory/procedural/`, with snapshots under `memory/snapshots/`. Its shell scripts `init.sh`, `detect.sh`, `organize.sh`, `snapshot.sh`, `search.sh`, `categorize.sh`, and `stats.sh` create that structure, watch compression risk against 70 and 85 percent thresholds, and migrate flat `memory/*.md` files into the tiers. The whole point of the system is that nothing is lost, so a run that silently drops, miscategorizes, or never actually snapshots a memory defeats it while reporting success. This checker reads the file tree itself before any claim about memory health counts.

This checker is an independent read, not a rerun of the work for its own sake.
It takes the subject's reported output as a claim, gathers the strongest
evidence the subject's own artifacts can offer, and compares the two.
Where they agree, the output can be trusted and quoted onward.
Where they disagree, the disagreement is named with its evidence, and the
output goes back for correction before it reaches anyone who would act on it.

## What the subject claims

- `init.sh` creates the structure `memory/episodic/`, `memory/semantic/`, `memory/procedural/`, and `memory/snapshots/`.
- `detect.sh` reports compression risk in three bands: Safe below 70 percent full, WARNING at 70 to 85 percent, and CRITICAL above 85 percent.
- `organize.sh` migrates flat `memory/*.md` files into the tiers, detecting date-based entries as episodic, fact patterns as semantic, and step-by-step content as procedural.
- Migration is safe: "Original files preserved in `memory/legacy/`".
- `snapshot.sh` saves a snapshot before compression, and the heartbeat pattern runs `detect.sh` every 2 hours and snapshots on warning or critical.
- `search.sh <type> <query>` searches by tier (`episodic`, `semantic`, `procedural`, or `all`), and `stats.sh` reports entries, sizes, compression events, and growth rate per tier.

## Failure modes this checker watches

**Structure claimed but not created.** An `init.sh` run against the wrong working directory builds the tree somewhere else, and every later script quietly operates on an empty or missing structure. The agent believes it has organized memory when it has a folder layout in the wrong place and its real memory untouched.

**Compression band misread.** `detect.sh` estimates usage across the memory files; if files live outside the paths it scans, the estimate reads Safe while the real context is nearly full. The CRITICAL snapshot trigger then never fires, and the loss the system exists to prevent arrives unannounced.

**Miscategorized migration.** Automatic organization guesses tiers from surface patterns. A dated procedure can land in episodic, and a factual log in semantic, after which tier-scoped `search.sh` queries miss it. The memory exists but is unfindable where the agent will look, which in practice is the same as losing it.

**Originals not preserved.** The migration promise is that originals survive in `memory/legacy/`. If that copy is missing or truncated, a bad categorization is irreversible, and the flat file that held the only clean copy is gone.

**Snapshot that does not contain the memory.** A snapshot taken after compression, or one that copies the directory shell without file contents, gives the recovery step nothing to recover. The snapshot's existence is reported; its contents are what matter.

**Stats that flatter the store.** `stats.sh` counts entries and sizes per tier. If it double counts files present in both a tier and `memory/legacy/`, growth and totals are overstated, and pruning decisions get made against numbers that do not describe the store.

**Search scoped too narrowly, reported as absence.** A `search.sh` query run against one tier returns nothing for content stored in another, and the heartbeat or the agent reports that the memory does not exist. Tier scoping is a retrieval choice, not a census, and treating a scoped miss as proof of absence can trigger duplicate work or a false claim that context was lost.

## Procedure

1. Locate the memory root the scripts actually used and list the tree. Confirm all four directories exist: `episodic/`, `semantic/`, `procedural/`, `snapshots/`.
2. Recompute total size per tier from the files on disk and compare with what `stats.sh` reports. Name any tier whose reported size or entry count disagrees with the disk.
3. Run `detect.sh` and record its band. Independently estimate usage from the same files it claims to scan, and list any memory files outside those paths that the estimate could not have seen.
4. After an `organize.sh` run, check `memory/legacy/` and confirm every migrated flat file has a preserved original there, matching the pre-migration file list.
5. Sample the migration: pick several moved files, read them, and confirm the tier matches the content type (dated log in episodic, facts in semantic, steps in procedural). Record each mismatch by file name.
6. Test retrieval after organization: run `search.sh` with a phrase known to be in a moved file, scoped to its claimed tier, and confirm it is found. A file that search cannot reach fails the check.
7. For any snapshot relied on, open it and confirm it contains actual file contents with plausible sizes, and that its timestamp precedes the compression event it was meant to guard.
8. Confirm no file exists in two tiers at once unless it is the `memory/legacy/` preservation copy.
9. When a scoped search misses, rerun the query with `search.sh all` before allowing any claim that the memory is absent, and record both results.
10. Refuse to pass a memory health claim whose underlying tree, snapshot contents, or legacy copies were not directly inspected.

## Verdict form

`MEMORY-MANAGER-VERIFY: PASS` or `MEMORY-MANAGER-VERIFY: FAIL <mode> <evidence>` with fields: memory root checked, directories confirmed, detect band vs independent estimate, legacy preservation result, categorization sample result, search reachability result, and snapshot content confirmation.

## Worked example

An agent runs `organize.sh` on a flat memory folder and reports a clean migration with originals preserved. The checker lists `memory/legacy/` and finds it holds only two of the nine original files, and a `search.sh semantic` query for a known fact from a migrated file returns nothing because the file was categorized as episodic on the strength of a date in its first line. The verdict is `MEMORY-MANAGER-VERIFY: FAIL originals-not-preserved legacy holds 2 of 9 originals; one semantic file misfiled in episodic and unreachable by tier search`. The migration is rolled back from the surviving copies and rerun with manual `categorize.sh` calls for the ambiguous files.


Until the legacy copies and the tier placement both check out, the migration is reported as attempted, not completed, which is the difference between a memory system and a pile of folders with confidence.

## Limits

This checker can verify structure, preservation, and retrievability; it cannot judge whether a memory is true, only that it is stored where the system claims and can be found again. Categorization quality has a judgment edge: clear content types are checkable, genuinely mixed files are a matter of convention. It cannot measure the host agent's real context window usage, only the file-based estimate `detect.sh` itself relies on.


It also cannot detect memories that were never written to the file store at all; a fact the agent held only in conversation leaves no file for any checker to find.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "memory-manager-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
