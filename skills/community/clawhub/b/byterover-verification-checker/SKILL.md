---
name: byterover-verification-checker
description: Use when an agent has run ByteRover (byterover by byteroverinc) and its output is about to be trusted: verifies that brv query answers trace to real files in .brv/context-tree, that curate writes landed where claimed with review state honored, and that swarm and version control claims match brv's own status output. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside byterover; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: byterover
  subject-publisher: byteroverinc
  subject-version: 3.3.0
---

# ByteRover Verification Checker

ByteRover is knowledge management for agents, driven through the `brv` CLI. Knowledge lives as human readable Markdown in `.brv/context-tree/` inside the project. `brv query` synthesizes answers from that tree through a configured LLM provider, `brv search` retrieves ranked files by pure BM25 with no LLM involved, `brv curate` writes new knowledge (optionally from up to 5 source files with `-f`), some curate results wait in `brv review` for approval, `brv vc` versions the tree with git semantics, and `brv swarm query` fuses results across providers such as Obsidian, GBrain, and Memory Wiki by Reciprocal Rank Fusion. A synthesized answer sounds like memory. Whether it came from the tree, and whether a curate actually landed, are separate facts, and this checker reads the tree itself.

## What the subject claims

- "Knowledge is stored in `.brv/context-tree/` as human-readable Markdown files", and the prescribed workflow is query before thinking and curate after implementing.
- `brv search` is a "pure BM25 lookup" that "does NOT call an LLM", returning "paths, scores, and excerpts", with flags `--limit N` (1-50, default 10), `--scope`, and `--format json`.
- `brv query` and `brv curate` use a configured LLM provider; the default ByteRover provider needs no API key after `brv providers connect byterover`.
- Curate changes can require human review: `brv review pending` lists operations with type, path, reason, and before and after summaries, and the document warns "Always ask the user before approving or rejecting critical changes."
- File access is bounded: the `-f` flag reads "from the current project directory only", paths outside the project root are rejected, and the maximum is "5 files per command".
- `brv vc` offers local git based version control with no authentication, while `brv vc push` and `pull` require `brv login`; the legacy `brv push`, `brv pull`, and `brv space` commands are deprecated.

## Failure modes this checker watches

**Synthesized answer with no source in the tree.** Because `brv query` generates prose through an LLM, it can state a pattern the tree never recorded, blending stored knowledge with model invention. An agent that then acts on the answer is following a hallucination wearing memory's clothes.

**Curate reported, never landed.** A curate can end in pending review rather than applied changes. If the agent reports "saved" while the operation waits in `brv review pending`, later queries will not find the knowledge, and the team believes a decision is recorded when it is only proposed.

**Review approved without the user.** The document requires asking the user before approving or rejecting critical changes, and flags high impact operations. An agent that bulk approves a task ID to clear the queue can write or delete knowledge the user never saw, including UPDATE and DELETE operations on existing files.

**Wrong project, wrong tree.** `brv locations` exists because multiple projects register separate context trees. Querying or curating against the wrong project's tree returns plausible, irrelevant knowledge, or pollutes another project's memory with this project's facts.

**Swarm results credited to the wrong provider.** Swarm query fuses several providers and labels each result. An answer that strips the provider labels can present an Obsidian note or a wiki page as ByteRover curated knowledge, overstating how vetted the source is.

**Sync state overstated.** Local `brv vc` commits are not cloud sync. Reporting knowledge as shared with the team when no `brv vc push` succeeded, or when the work used a deprecated `brv push` path, leaves teammates reading a tree that does not contain the claimed knowledge.

## Procedure

1. Confirm the ground: run `brv locations -f json` and confirm the active project's `contextTreePath` is the tree the work claims to use, with `isInitialized` true.
2. For every factual claim in a `brv query` answer, run `brv search` on its key terms and open the returned files in `.brv/context-tree/`. A claim with no supporting file content is marked unsourced, however fluent the synthesis.
3. Distinguish the retrieval paths in the report: anything credited to `brv search` must come with paths and scores; anything from `brv query` is synthesis and gets the source tracing of step 2, never a pass on its own authority.
4. For every claimed curate, check both destinations: the target file in the tree with the claimed content, and `brv review pending` for the operation still waiting. Use `brv curate view --detail` to reconcile what the operation actually did.
5. Audit review handling: list any approvals or rejections since the work began and confirm each critical or high impact one carries evidence the user was asked, as the subject requires.
6. For swarm claims, re-run `brv swarm status` and confirm the providers named in the report were healthy and selected, and that result attributions match the provider labels in a fresh `brv swarm query --format json` on the same question.
7. For versioning or sharing claims, read `brv vc status` and `brv vc log` for the local commits, and treat any claim of team visibility as unproven unless a push to the configured remote is evidenced.

8. Check the history the subject offers as evidence: `brv query-log view --detail` and `brv curate view --detail` should show the operations the report describes, with matching times and statuses.
9. Confirm no curate used source files from outside the project root and none exceeded the 5 file limit, since the subject states both bounds and a violation means the write did not happen as described.
10. Where a deprecated command (`brv push`, `brv pull`, `brv space`) appears in the work's own account of itself, flag it: the subject marks those paths deprecated in favour of `brv vc`.

## Verdict form

`BYTEROVER-VERIFY: PASS` or `BYTEROVER-VERIFY: FAIL <mode> <evidence>`, with fields: project and context tree confirmed, query claims traced to files, curates landed versus pending, review approvals audited, swarm attributions, sync state, and the evidence for any failure.

## Worked example

An example run: an agent answers a design question from `brv query`, stating the project caches sessions in Redis, and reports it curated a new decision afterward. The checker runs `brv search "Redis sessions"` and gets no matching file; the tree's caching note describes in process memory instead. The curate check finds the new decision sitting in `brv review pending` as a high impact UPSERT, never approved. Verdict: FAIL synthesized answer with no source in the tree and curate reported, never landed, evidence being the empty search result, the caching file's text, and the pending task listing.

Two failure modes in one answer is the pattern to expect with memory
systems: the synthesis invents, and the write that would have grounded
the next answer quietly waits for a review nobody opened.

## Limits

This checker verifies that answers and writes match the tree as it stands at check time. It cannot judge whether the knowledge in the tree is itself correct about the world, only that it is what was stored. Provider internals behind `brv query` synthesis are not inspectable from outside, so source tracing against files is the strongest check available, and it is the one this instrument performs.

Swarm providers outside the context tree (an Obsidian vault, a GBrain
store) are checked for attribution and health only; their internal
contents belong to their own tools. And where the tree has uncommitted
or unreviewed changes at check time, the verdict describes the tree
as found, with the pending state named, rather than treating a moving
target as settled.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "byterover-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
