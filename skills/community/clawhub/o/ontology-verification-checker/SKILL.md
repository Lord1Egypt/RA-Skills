---
name: ontology-verification-checker
description: Use when an agent has run ontology (ontology by oswalpalash) and its output is about to be trusted: it verifies that entities and relations written to memory/ontology/graph.jsonl satisfy the constraints in memory/ontology/schema.yaml, that no secret was stored directly on a Credential entity, and that query answers match a traversal of the graph as it actually stands. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside ontology; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: ontology
  subject-publisher: oswalpalash
  subject-version: 1.0.4
---

# Ontology Verification Checker

Ontology represents agent memory as a typed knowledge graph: entities with a type, properties, and relations, stored as append-only JSON lines in `memory/ontology/graph.jsonl`, with constraints declared in `memory/ontology/schema.yaml` and mutations made through `scripts/ontology.py` create, query, relate, and validate commands. Every mutation is supposed to be validated against type constraints before it commits, relations carry type and cardinality rules, and relations marked acyclic must stay acyclic. A graph that quietly accepts an invalid entity or a direct secret does not fail loudly; it answers later questions wrongly, so the graph and its validation need independent checking.

Work from the graph file itself, not from an answer the graph produced earlier. An earlier answer may predate the operations under review, and the append-only log is the one record that shows create and relate operations in the order they landed.

## What the subject claims

- Storage is append-only in `memory/ontology/graph.jsonl`, with create and relate operations as JSON lines, and changes to existing data or schema are appended or merged rather than overwritten.
- Constraints live in `memory/ontology/schema.yaml`: Task requires title and status with a status enum of open, in_progress, blocked, done; Event requires title and start and validates that end is at or after start when end exists.
- Credential requires service and secret_ref, and forbids the properties password, secret, and token, forcing indirection so secrets are never stored directly.
- Relations are constrained by type and cardinality, for example has_owner runs from Project or Task to Person as many_to_one, and blocks runs Task to Task with `acyclic: true`, so no circular dependencies are allowed.
- Validation is run with `python3 scripts/ontology.py validate`, and the skill notes that only the implemented checks (property, enum, forbidden, relation type and cardinality, acyclicity, and Event end against start) are enforced, while other higher-level constraints may be documentation only.

## Failure modes this checker watches

### 1. Direct secret stored on an entity

A Credential entity carrying a password or token property, or any entity with a secret pasted into notes, defeats the indirection the schema exists to enforce. The graph file is plain JSON lines that other skills read, so the secret spreads to every consumer of the graph.

### 2. Invalid enum or missing required property committed

A Task with status pending, which is outside the declared enum, or an Event with no start, breaks every later query that filters on those fields. The task silently disappears from open task queries instead of raising an error.

### 3. Cycle introduced into an acyclic relation

A blocks chain that loops back on itself makes dependency queries and planning transformations spin or report a task as both blocked and blocking. Because each single relate call looks harmless, the cycle is only visible when the whole relation is traversed.

### 4. Cardinality or relation type violated

A Project with two has_owner relations, or a has_owner relation pointing at a Document, corrupts ownership answers. Downstream skills that read the graph for shared state then act on an owner who is not the owner.

### 5. History overwritten instead of appended

Rewriting graph.jsonl or schema.yaml to tidy up destroys the operation history the append-only rule protects. After an overwrite there is no way to tell what the graph said yesterday, so a disputed answer cannot be settled from the record.

### 6. Documentation-only constraint treated as enforced

The subject is candid that some constraints live only in documentation. A checker or skill that assumes a higher-level rule was validated, when validate never tests it, builds plans on a guarantee nobody actually checked.

## Procedure

1. Run `python3 scripts/ontology.py validate` yourself and record its output; do not accept a reported pass without the run.
2. Read the tail of memory/ontology/graph.jsonl for the operations under review and confirm each create carries a type, an id, and the required properties for that type in schema.yaml.
3. Search the whole graph file for the forbidden property names password, secret, and token as stored values on Credential entities, and for secret-shaped strings in any property.
4. Re-derive each new relation's endpoints and check them against the from_types, to_types, and cardinality declared for that relation in schema.yaml.
5. Build the blocks relation as a directed graph from the relate lines and test it for cycles, regardless of what individual relate calls reported.
6. Re-run the query that produced any answer being trusted, using `scripts/ontology.py query`, `get`, or `related`, and compare the result set with the reported answer, including counts.
7. Check the file history: the graph and schema should grow by append or merge. A shrunken line count or a rewritten earlier line is a failure.
8. For any constraint the conclusion depends on, confirm it is among the implemented checks listed by the subject; if it is documentation only, verify it manually or mark the conclusion unverified.

## Verdict form

`ONTOLOGY-VERIFY: PASS` or `ONTOLOGY-VERIFY: FAIL <mode-number> <evidence>` where evidence names the artifact checked, the source of truth compared against, and the exact mismatch found. A pass with no evidence listed is not a pass.

## Worked example

Example run: a plan reports task_004 blocked by task_002 and ready to schedule around. The checker traverses the blocks relation in graph.jsonl and finds task_002 blocked by task_003, which is blocked by task_004, a full cycle. It fails under mode 3, and the plan is held until one link is removed and validate passes on the corrected graph.

## Limits

This checker verifies the graph files and schema it can read. It cannot judge whether an entity models the real world correctly, only whether it is well formed and consistent, and it cannot enforce constraints the subject itself leaves as documentation only beyond the manual checks named in the procedure.

It also cannot recover intent behind a relation that is well formed but wrong, such as a task linked to the wrong project in good faith. That kind of error surfaces only when a human or a consuming skill compares the graph against the world it describes, which is why query answers used for consequential work still deserve a source check.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "ontology-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
