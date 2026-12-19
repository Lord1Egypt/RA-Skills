---
name: elite-longterm-memory-verification-checker
description: Use when an agent has run Elite Longterm Memory (elite-longterm-memory by nextfrontierbuilds) and its output is about to be trusted: verifies that the WAL protocol wrote to SESSION-STATE.md before the response, that recalled memories trace to a real layer (LanceDB, Git-Notes, MEMORY.md, daily logs), that importance and category values match what was stored, and that hygiene claims match the actual state of the stores. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside elite-longterm-memory; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: elite-longterm-memory
  subject-publisher: nextfrontierbuilds
  subject-version: 1.2.3
---

# Elite Longterm Memory Verification Checker

Elite Longterm Memory layers six memory approaches for an agent: a hot layer in SESSION-STATE.md governed by a Write-Ahead Log protocol, a warm LanceDB vector store with `memory_store` and `memory_recall`, a cold Git-Notes store driven by `memory.py`, a curated archive of MEMORY.md plus daily logs under `memory/`, and optional SuperMemory cloud backup and Mem0 auto-extraction. Its output is what the agent later believes: preferences, decisions, and facts recalled across sessions. A memory system that stores wrongly, recalls loosely, or claims to have written what it never wrote corrupts every future session that trusts it, and the corruption is silent. This checker verifies writes, recalls, and hygiene claims against the actual stores.

A memory system is trusted precisely when nobody is checking it, session after session. This checker exists for the moments of checking: after setup, after a correction the agent swears it recorded, and whenever a recalled fact starts carrying weight in a decision.

## What the subject claims

- The WAL protocol is the critical rule: "Write state BEFORE responding, not after", triggered when the user states a preference, makes a decision, gives a deadline, or corrects the agent.
- The hot layer is SESSION-STATE.md with named sections (Current Task, Key Context, Pending Actions, Recent Decisions), read at session start along with `memory_search` and the day's `memory/YYYY-MM-DD.md` file.
- The warm layer stores with explicit metadata, as in `memory_store text="User prefers dark mode" category="preference" importance=0.9`, and the LanceDB config gates capture with `minImportance: 0.7` and categories preference, decision, and fact.
- The cold layer stores decisions through Git-Notes, for example `python3 memory.py -p $DIR remember '{"type":"decision","content":"Use React for frontend"}' -t tech -i h`, done silently.
- Hygiene is a weekly routine: review SESSION-STATE.md, audit vectors with `memory_recall query="*" limit=50`, clear junk with `memory_forget id=<id>`, and consolidate daily logs into MEMORY.md.

- Scale and token claims are stated for the Mem0 layer: it "automatically extracts facts from conversations" with an "80% token reduction" versus raw history, deduplicates, and updates existing memories.

- Session start is a three step ritual in the document: read SESSION-STATE.md, run `memory_search` for prior context, and check the recent daily file under `memory/`.
- The LanceDB configuration in the document sets `autoCapture: false` and `autoRecall: true`, with capture categories limited to preference, decision, and fact.
- The maintenance commands include a health check set: `du -sh ~/.openclaw/memory/`, `wc -l MEMORY.md`, and `ls -la memory/`, plus an export of Git-Notes to JSON.

## Failure modes this checker watches

**Write claimed, never written.** The WAL protocol fails in the exact way it was designed to prevent: the agent responds first, the session compacts or ends, and the preference or decision exists only in the agent's summary. Later sessions then act on a memory that no store contains.

**Recall presented as exact when it is a loose match.** LanceDB recall is semantic, with a `minScore` of 0.3 in the subject's own configuration. A low scoring neighbor retrieved for a query can be quoted back as the user's stated preference when it is only a similar sounding entry, or someone else's context entirely.

**Importance and category inflation.** Storing trivia at importance 0.9, or tagging guesses as decisions, poisons the warm store: auto-recall injects them ahead of real preferences, and the `minImportance` gate stops filtering anything because everything is marked critical.

**Layers disagreeing with each other.** A decision updated in SESSION-STATE.md but never moved to MEMORY.md, or corrected in the daily log while the Git-Notes entry still holds the old version, leaves the system holding two truths. Which one a future session recalls becomes a coin toss.

**Silent store announced, or announced store leaked.** Git-Notes storage is specified as silent. Beyond etiquette, the reverse failure matters more: content the user shared in confidence being written to a cloud layer (SuperMemory or Mem0) that was described as optional, without the user knowing it left the machine.

**Hygiene reported, stores untouched.** A weekly hygiene claim can be filed while the vector audit never ran and completed tasks still sit in SESSION-STATE.md. The subject's own failure table names the symptoms; a checker that trusts the report instead of the files repeats them.

## Procedure

1. Pick the most recent preference, decision, deadline, and correction from the session. For each, open SESSION-STATE.md and confirm the entry exists, and check file timestamps against the response order where the record allows it.
2. For any memory the agent recalled and relied on, re-run `memory_recall` or `memory_search` with the same query and confirm the entry exists, noting its score, category, and importance. A relied-on memory that no query returns is a fail.
3. Sample stored entries in the warm store with `memory_recall query="*" limit=50` and check the distribution: most entries should sit below 0.9 importance, and decision category entries should correspond to decisions actually made.
4. Cross-check one decision across all layers that should hold it: SESSION-STATE.md, the Git-Notes retrieval (`memory.py get`), the daily log, and MEMORY.md. Any layer stating a superseded version is named in the evidence.
5. Confirm which optional layers are active (SuperMemory, Mem0) from configuration and environment, and that the user was told content flows there. An active cloud layer the user never heard about is a fail.
6. Verify hygiene claims against the files: completed tasks archived out of SESSION-STATE.md, daily logs present for the days claimed, and MEMORY.md consolidations visible as edits.
7. Refuse to pass a recall-based answer whose source entry cannot be produced.

8. Where token savings or extraction quality are quoted from the Mem0 layer, require the comparison behind them to be shown from the run itself; the document's headline figures are the vendor framing, not a measurement of this installation.
9. Check the session start sequence actually happened: SESSION-STATE.md read, a `memory_search` run, and the recent daily files checked, in that order, before the agent's first substantive answer.

10. Verify the configured capture categories and `minImportance` in `openclaw.json` match the document's values, since a widened capture set explains a noisy store better than agent carelessness.
11. Spot check the cloud layers only if configured: search SuperMemory or Mem0 for one fact stored this session and confirm it is the fact, not a paraphrase that changed its meaning.
12. Confirm MEMORY.md stayed a curated summary rather than a dump, since the document's structure advice keeps it small and links out to detail files.

## Verdict form

`ELITE-LONGTERM-MEMORY-VERIFY: PASS` or `ELITE-LONGTERM-MEMORY-VERIFY: FAIL <mode> <evidence>` with fields: WAL writes confirmed (count), recalled memory traced to store (yes/no), cross-layer agreement (yes/no), cloud layers disclosed (yes/no), hygiene verified in files (yes/no).

## Worked example

An example run: a user says "use Tailwind, not vanilla CSS", the agent agrees warmly, and the next session the agent scaffolds a project in vanilla CSS, claiming no preference was on record. The checker opens SESSION-STATE.md and finds no Tailwind entry, and `memory_recall` for CSS preferences returns nothing. The checker issues FAIL write-claimed-never-written, evidence: no entry in SESSION-STATE.md or the warm store for a decision the WAL table explicitly covers. The decision is written to all layers in the subject's own example workflow before the scaffolding is redone. The preference is then stored in Git-Notes as a decision and in the warm store at importance 0.9, matching the subject's own worked example, and the next session opens with it on record.

The daily log for the session is also updated with the correction, so the next hygiene pass consolidates a true record instead of propagating the gap.

## Limits

This checker verifies that stores contain what was claimed and that recalls trace to real entries. It cannot prove a write happened before a response where no timestamps survive, cannot judge whether a memory deserved its importance score beyond clear inflation, and cannot audit the internals of the SuperMemory or Mem0 services beyond what their configuration shows. It also cannot measure whether semantic recall is well tuned for this user's material beyond the configured thresholds, and it cannot recover a memory that was never written anywhere; it can only prove the absence and name the moment it should have been captured.

Recall quality also depends on the embedding provider behind `memorySearch`, which this checker does not benchmark. It verifies presence, provenance, and agreement of memories; ranking quality across a whole store is a longer audit than a single check.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "elite-longterm-memory-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
