---
name: agent-memory-verification-checker
description: Use when an agent has run Agent Memory (agent-memory by dennis-da-menace) and its output is about to be trusted: verifies facts, lessons, and entities read back from ~/.agent-memory/memory.db against their sources, and checks that recalled context matches what remember, learn, and track_entity actually stored. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside agent-memory; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: agent-memory
  subject-publisher: dennis-da-menace
  subject-version: 1.0.0
---

# Agent Memory Verification Checker

Agent Memory is a persistent memory system for agents, used through `from src.memory import AgentMemory`. It
stores facts with `remember` and tags, records experience with `learn` using an action, context, outcome of
positive or negative, and an insight, recalls with `recall` and `get_lessons`, and tracks people and
projects with `track_entity`, all in a database at `~/.agent-memory/memory.db` by default. Its stated
protocol loads recent lessons at session start and extracts durable facts at session end. Recalled memory
carries special trust, so a false, stale, or misattributed entry does more damage than a missing one, and
what was stored needs checking against what was claimed.

## What the subject claims

- Facts are stored with `mem.remember("Important information", tags=["category"])` and recalled by search
  query through `mem.recall("search query")`.
- Lessons are recorded with `mem.learn` carrying action, context, an outcome of "positive" or "negative",
  and an insight, and retrieved through `mem.get_lessons(context="topic")`.
- Entities are tracked with `mem.track_entity("Name", "person", {"role": "engineer"})` so context about
  people and projects persists across sessions.
- The database lives at `~/.agent-memory/memory.db` by default, or at a custom path passed as
  `AgentMemory(db_path="/path/to/memory.db")`.
- The session protocol is to load recent lessons with `mem.get_lessons(limit=5)` at start, and at end
  extract durable facts, record lessons, and update entity information.

## Failure modes this checker watches

### Stored fact that was never true
A fact written during a session can be a mishearing, a guess, or a summary that hardened a tentative
statement into a certainty. Once stored, later sessions recall it as established history, and the error
compounds each time it informs a decision.

### Lesson with the wrong outcome or lesson attached
A learn entry can flip its outcome, attach an insight the experience does not support, or record a success
where the action actually failed. Future sessions then repeat a harmful action or avoid a good one, guided
by a lesson that points backwards.

### Entity confusion and stale attributes
Entities tracked by name can merge two people, split one person into two, or keep an old role or project
long after it changed. Acting on a stale entity record misaddresses people and misattributes work in ways
that are hard to spot from inside a session.

### Recall presented as complete or current
Recall and get_lessons return matching entries, not a guarantee of completeness. Presenting a partial recall
as everything known, or an old entry as current fact without its age, turns a search result into a false
census of what the agent knows.

### Wrong database or silent write failure
A custom db_path, a fresh default database, or a failed write can mean the agent remembers into one file and
recalls from another, or believes it stored something that never landed. The session end summary then claims
a memory that the next session will never find.

### Sensitive or wrong scope material stored as durable fact
A session end extraction can sweep in a secret, a third party's private detail, or a temporary instruction
and store it as a permanent fact or entity attribute. Later recall then resurfaces it in unrelated sessions,
widening exposure each time.

## Procedure

1. Open the actual database in use, confirming whether it is the default `~/.agent-memory/memory.db` or a
   custom db_path, and record which file the run wrote to and read from. A mismatch between the two fails
   the run.
2. For each fact the agent relied on, find its stored entry and compare wording, tags, and stored time
   against the source conversation or document it claims to come from. A fact stronger or more certain than
   its source fails as stored untruth.
3. For each lesson relied on, read the full learn entry: action, context, outcome, and insight must all
   match the episode they describe, and the insight must follow from that episode rather than from a
   different one.
4. For entities named in the output, check the track_entity record for name, type, and attributes against a
   current source. Flag merged identities, duplicate entities for one person, and attributes contradicted
   by newer information.
5. Repeat the recall query independently and compare the returned set with what the agent presented.
   Anything presented as complete must match a full listing for that query, and any entry relied on must
   carry its age when age matters.
6. Test the write claim: after a session end that reported storing facts or lessons, query for those exact
   items. A reported store that cannot be retrieved fails.
7. Check the session start claim: if the run says it loaded recent lessons with `get_lessons(limit=5)`,
   confirm those lessons are the ones its later reasoning actually reflects, not a different or older set.

8. Scan newly stored facts and entity attributes from the checked session for secrets and private details
   about third parties. Anything of that kind stored as durable memory is a fail, reported by category
   only.
9. Check tags on sampled facts against the content they label; a mistagged fact is effectively lost to
   recall and should not be counted as reliably stored.

## Verdict form

`AGENT-MEMORY-VERIFY: PASS` or `AGENT-MEMORY-VERIFY: FAIL <mode> <evidence>` with fields: db_path_confirmed, facts_checked, lessons_checked, entities_checked, recall_completeness.

## Worked example

An example run: an agent recalls that a collaborator is the engineer responsible for a project and assigns
work accordingly. This checker reads the entity entry and finds it was tracked once, months earlier, with
that role, while a later fact entry in the same database records the role passing to someone else. Verdict:
FAIL entity confusion and stale attributes, evidence being the two dated entries. The assignment is paused
until the entity record is reconciled.

## Limits

This checker cannot always recover the original source of an old entry, so some facts can only be flagged as
unsourced rather than proven false. It cannot judge which memories are worth keeping, only whether stored
and recalled content matches its evidence. Direct database inspection is read only here; correcting entries
belongs to the subject skill's own workflow.

The checker keeps the entry identifiers and dates it compared, not copies of private memory content, so the
verdict trail does not become a second memory store.
Where an entry's source no longer exists, the honest verdict for that entry is unsourced, and the report
should use that word.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "agent-memory-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's
agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's
permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing;
standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where
the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent
Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog:
https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at
https://arcopengovernance.org/desk.
