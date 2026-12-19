---
name: n8n-workflow-automation-verification-checker
description: Use when an agent has run N8n Workflow Automation (n8n-workflow-automation by kowl64) and its output is about to be trusted: verifies the workflow.json design for a named dedup key, per-run logging with run_id, retry and error branches, a human review queue, and no secrets in the JSON. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside n8n-workflow-automation; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: n8n-workflow-automation
  subject-publisher: kowl64
  subject-version: 1.0.0
---

# N8n Workflow Automation Verification Checker

This subject designs n8n automations and, when explicitly requested, outputs an importable `workflow.json`
plus a `runbook.md` built from `assets/runbook-template.md`. Its workflow is explicit: clarify the trigger
and timezone, define the data contract, design idempotency around dedup keys, add observability with a
generated `run_id` and a status row per run, implement per-node error branches with retry and backoff, route
failures to a human-in-the-loop review queue, and enforce "no silent failure" gates. Its success definition
is a workflow that is idempotent, logs every run, retries safely, and routes failures to review. Each of
those properties can be claimed in a design summary while missing from the JSON, so the artifact itself
needs inspection.

## What the subject claims

- "Success = workflow is idempotent, logs every run, retries safely, and routes failures to a review queue."
- Idempotency is designed by choosing dedup key(s) and storage, in a database or sheet, "to prevent
  duplicates on retries".
- Observability means generating a `run_id`, logging start and end, and storing a status row and error
  details for every run.
- Output JSON conforms to a shape with name, nodes, connections, settings, and `"active": false`, and a
  runbook is also output using `assets/runbook-template.md`.
- Safety rules: read-only by default with JSON only when explicitly requested, no secrets in JSON with
  only env var and credential names referenced, and a stop and ask rule when no dedup key exists or the
  credential strategy is unspecified.

## Failure modes this checker watches

### Idempotency claimed without a working dedup mechanism
A design can use the word idempotent while the JSON has no dedup key check before its write nodes, or stores
keys somewhere the retry path never reads. The first rerun or retry then duplicates records, which is
exactly the harm the subject promises to prevent.

### Silent failure path left open
A node without an error branch, a threshold gate missing, or a failure notification described in prose but
absent from the connections lets a run drop data or stop without alerting anyone. The subject's central
promise is no silent failure, so any unbranched failure path is a direct breach of it.

### Logging that cannot reconstruct a run
Logging start without end, no `run_id` carried through the nodes, or no status row written on the failure
path means a bad run cannot be audited after the fact. A summary claiming full observability over a workflow
that cannot show its own run history fails.

### Review queue that nothing reaches, or reprocessing without approval
Failed items must land in a queue, in a sheet or database, and require approval to reprocess. A queue node
that is unconnected, or a reprocess path that reruns items automatically, turns the human-in-the-loop claim
into decoration while risky items flow through unreviewed.

### Secrets or overreach inside the JSON
Credentials pasted as literal values, scopes wider than the task needs, or the workflow shipped as active
all violate the subject's stated safety rules. So does emitting workflow.json when the user only asked for a
design, since the subject is read-only by default.

### Trigger and timezone drift
A cron trigger built for one timezone and described in another, for example a Monday 08:00 Europe/London
summary described as a UTC run, fires at the wrong local moment and can summarise the wrong period. The
design summary and the node parameters often disagree here because one was edited without the other.

## Procedure

1. Parse `workflow.json` and confirm the required top level shape: name, nodes, connections, settings, and
   active set to false. List every node and its type, starting with the trigger, and check the trigger
   type, schedule, and timezone against the stated intent.
2. Trace idempotency in the graph: identify the named dedup key or keys, the storage node that records
   them, and the check that runs before each write to an external target. If any write path lacks a
   preceding dedup check, fail that path by name.
3. Trace every node's failure route through connections: each processing node needs an error branch leading
   to logging, notification, or the review queue. Walk the graph rather than trusting the design summary,
   and list unbranched nodes.
4. Confirm observability mechanics: a `run_id` is generated at the start, carried or logged at the end, and
   a status row with error details is written on both success and failure paths.
5. Confirm the review queue: failed items are written to a named sheet or database queue, and the reprocess
   path passes through a human approval step rather than looping automatically.
6. Scan the entire JSON text for secret shaped values, passwords, tokens, and keys. Only env var references
   and credential names are acceptable. Also check that requested API scopes and node targets match the
   stated targets and required fields, with nothing extra.
7. Check the delivery posture: workflow.json should exist only if it was explicitly requested, a
   `runbook.md` should accompany it following the runbook template, and the stop and ask conditions must
   have been honoured where the dedup key, destinations, or credential strategy were unknown.

8. Read the trigger node's actual parameters in the JSON, including cron expression and timezone fields,
   and compare them character by character with the design summary's stated schedule.
9. Confirm the runbook names the owner of the review queue and the expected response to a failure
   notification; a queue nobody owns is a silent failure path by another name.

## Verdict form

`N8N-WORKFLOW-AUTOMATION-VERIFY: PASS` or `N8N-WORKFLOW-AUTOMATION-VERIFY: FAIL <mode> <evidence>` with fields: nodes_traced, dedup_paths_checked, error_branches_checked, queue_verified, secrets_found.

## Worked example

An example run: a Monday compliance summary workflow is delivered as workflow.json with a summary claiming
idempotency and a review queue. This checker traces the connections and finds the sheet append node has no
dedup lookup before it, and the email node's error output is unconnected, so a failed send would end the run
silently. Verdict: FAIL idempotency claimed without a working dedup mechanism and silent failure path left
open, evidence being the two node names and their missing connections.

## Limits

This checker inspects the designed artifact; it cannot prove how the workflow behaves inside a live n8n
instance, under real payloads, or against the target systems. Retry timing, concurrency races, and dedup
storage behaviour under load need a live test run to verify. It also cannot judge whether the automation
itself is a good idea, only whether the delivered design carries the properties the subject promises.

The checker keeps a node by node trace of dedup checks, error branches, and queue connections, so the
designer can repair the exact gap found.
A design summary that disagrees with that trace should be corrected to match the JSON, not the other way
round.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "n8n-workflow-automation-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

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
