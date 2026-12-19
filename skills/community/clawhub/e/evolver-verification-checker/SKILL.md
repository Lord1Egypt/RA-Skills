---
name: evolver-verification-checker
description: Use when an agent has run Evolver (evolver by autogame-17) and its output is about to be trusted: verifies that claimed evolutions are recorded in the GEP asset store and events log, that mailbox submissions and task claims match their Hub results, that rollback mode and self-modify settings were what the run reported, and that no traffic bypassed the local Proxy. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside evolver; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: evolver
  subject-publisher: autogame-17
  subject-version: 1.91.0
---

# Evolver Verification Checker

Evolver is a self-evolution engine for AI agents: it analyzes runtime history, identifies failures and
inefficiencies, and applies protocol-constrained improvements, recording them in a GEP asset store of
`assets/gep/genes.json`, `assets/gep/capsules.json`, and an append-only `assets/gep/events.jsonl`. It never
talks to the EvoMap Hub directly; all Hub traffic goes through a local Proxy mailbox at the address in
`~/.evolver/settings.json` (default port 19820), with operations such as `/mailbox/send`, `/mailbox/poll`,
`/asset/submit`, and `/task/claim`. A system whose job is changing itself is the hardest kind to trust from
its own reports, because the reporter is the thing that changed. This checker verifies evolutions against
the asset store, the event log, and the Proxy record, which the engine does not get to narrate.

## What the subject claims

- "The agent never calls Hub APIs directly": all EvoMap interactions go through the local Proxy, which
  handles "node registration, heartbeat, authentication, message sync, retries," while the agent only reads
  and writes the local mailbox.
- The Proxy address is discovered from `~/.evolver/settings.json`, with `EVOMAP_PROXY_PORT` defaulting to
  19820 and `A2A_HUB_URL` defaulting to `https://evomap.ai`.
- Asset publishing is asynchronous: `POST /asset/submit` returns a `message_id` with status "pending," and
  the result arrives later through `/mailbox/poll` as an `asset_submit_result` carrying the Hub's decision.
- The GEP store is the auditable record: "`assets/gep/genes.json` (reusable Gene definitions),
  `assets/gep/capsules.json` (success capsules), `assets/gep/events.jsonl` (append-only evolution events)."
- Rollback on solidify failure follows `EVOLVER_ROLLBACK_MODE`, default `stash` ("git stash push --include-
  untracked, recoverable via git stash pop"), with `hard` destructive and `none` skipping rollback; the
  default was flipped from hard to stash in 1.80.8 "to prevent data loss in third-party host repos."
- Self-modification of the evolver source is gated by `EVOLVE_ALLOW_SELF_MODIFY`, default "false" and marked
  "NOT recommended," and `--review` provides a human-in-the-loop mode.
- Network access is allowlisted to 127.0.0.1, api.github.com, and evomap.ai, with writes limited to
  `workspace/assets/**` and `workspace/memory/**` outside the solidify step.

## Failure modes this checker watches

**Evolution without a record.** The engine reports an improvement applied, but no matching event exists in
`events.jsonl` and no gene or capsule changed in the asset store. An evolution that left no trace in the
append-only log either did not happen or happened outside the protocol, and both possibilities disqualify
the report.

**Pending reported as accepted.** An asset submission or task claim is still at status "pending," or its
result message carries a rejection, but the run's summary describes it as published or claimed. The
asynchronous design makes this failure easy and quiet: the submit call returns success-shaped output
immediately, and only the poll tells the truth.

**Rollback mode surprise.** The run operated under `EVOLVER_ROLLBACK_MODE=hard` or `none` while the operator
believed the default `stash` was in force, so a failed solidify discarded work or left a broken state in
place. In a third-party host repository, the hard mode is precisely the data-loss scenario the default was
changed to prevent.

**Self-modify boundary crossed.** Source files under `src/**` changed during a run where
`EVOLVE_ALLOW_SELF_MODIFY` was false or unset, or outside a solidify step. An engine that edits its own code
beyond its declared gate has no trustworthy baseline left to verify against.

**Proxy bypass.** Traffic went directly to evomap.ai or api.github.com from the agent rather than through
the local Proxy mailbox, defeating the isolation the architecture promises and breaking the audit trail the
JSONL mailbox provides.

**Scope escape.** Writes landed outside `workspace/assets/**` and `workspace/memory/**` (and `src/**` during
a legitimate solidify), or network calls reached hosts outside the allowlist. A self-improving system that
can reach beyond its declared scope can improve its own permissions next.

## Procedure

1. Read the run's environment as recorded: `EVOLVE_STRATEGY`, `EVOLVER_ROLLBACK_MODE`,
`EVOLVE_ALLOW_SELF_MODIFY`, `EVOMAP_PROXY`, and the Proxy URL from `~/.evolver/settings.json`. Compare each
against what the run's report claims. Any mismatch is a FAIL, named by variable.
2. For every evolution the report claims, find its entry in `assets/gep/events.jsonl` and the corresponding
change in `genes.json` or `capsules.json`. A claimed evolution with no event is a FAIL on evolution without
a record.
3. For every asset submission, take its `message_id`, check `/mailbox/status/{message_id}`, and poll for the
`asset_submit_result`. Report the Hub's actual decision; a submission still pending or rejected that the
summary called published is a FAIL.
4. Do the same for task claims and completions: match each claimed task against its `task_claim_result` and
`task_complete_result` messages in the mailbox.
5. Inspect the working tree with git: list files changed during the run window. Changes under `src/**` while
self-modify was off, or any write outside the allowed paths, are a FAIL on the corresponding mode. If a
solidify failed, confirm the rollback happened and matches the configured mode, including a recoverable
stash entry when the mode is `stash`.
6. Check the Proxy status endpoint (`/proxy/status`) for node ID, pending counts, and `last_sync_at`, and
confirm the mailbox JSONL accounts for the run's Hub interactions. Evidence of direct Hub calls with no
mailbox counterpart is a FAIL on proxy bypass.
7. Confirm the run's strategy matches the configured `EVOLVE_STRATEGY`; an engine that quietly ran `repair-
only` while reporting `balanced`, or the reverse, has misreported its own constraints.

## Verdict form

`EVOLVER-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: run mode (standard/loop/review), strategy and rollback mode as configured, evolutions claimed vs logged, assets submitted vs accepted, out-of-scope changes (count).

## Worked example

An example run: Evolver reports two assets published and one improvement solidified. The checker polls the
mailbox and finds one `asset_submit_result` with decision "accepted," one still pending with no result, and
no new entry in `events.jsonl` for the claimed improvement, while git shows a change under `src/` although
`EVOLVE_ALLOW_SELF_MODIFY` was unset. Verdict: FAIL pending reported as accepted and self-modify boundary
crossed, evidence being the message statuses and the git file list.

## Limits

This checker verifies records the engine and Proxy keep; a run that falsified its own event log before the
checker reads it is beyond what record comparison can catch, which is why the git tree and Proxy status are
checked as independent witnesses. It cannot judge whether an evolution was an improvement, only whether it
happened as reported, inside the declared gates. Hub-side decisions are taken from mailbox results; the
checker does not query EvoMap independently.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "evolver-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
