---
name: n8n-workflow-audit
description: Review supplied native workflow evidence for delivery reliability, credential references and operational safeguards.
---

# Native workflow audit

Install: `npx skills add Wandersport/wandersport-agent-skills --skill n8n-workflow-audit`

Synthetic input: A fictional sanitized export has 10 source items entering a filter and 10 exiting, uses a portable credential placeholder, checks for duplicates with a read followed by a write, and includes no live host execution evidence or CSV escaping proof.

Expected output: Record the matching transformation count without claiming live delivery, mark the read-then-write check `Fail` against atomic deduplication, and mark credential binding, live host behavior and CSV formula handling `Blocked` pending sanitized host evidence.

Review only supplied, sanitized evidence. This is a read-only review; do not execute or change a workflow. Never request credentials, tokens, private data or access to a host. Do not infer a live deployment from an export.

1. Inventory native nodes, connections, versions and configuration from the supplied export. Trace each trigger to each outcome, including branches and failures. Record missing or unsupported nodes as blocked.
2. Compare source item counts with downstream outputs at each transformation. Check paired items, empty branches and batching. Keep warning counts separate from delivery counts.
3. Check for an unbound Header Auth credential reference or a named environment reference supported by the host. A portable placeholder is not proof of a working binding. Flag literal secrets without quoting them. Trace each error output to its own alert or failure store. Check that the selected error workflow receives a failed production execution, not just a successful manual run.
4. Review retry limits, backoff and timeouts for each relevant operation. Trace a stable idempotency key from source event to destination and examine evidence of duplicate handling, including retries and partial failures. A deterministic key alone does not establish idempotent delivery.
5. For CSV output, inspect how untrusted cells beginning with formula characters or leading whitespace are handled. Require evidence that the chosen escaping is applied before export and is appropriate for the consuming spreadsheet.
6. Separate export evidence from sanitized live host evidence, such as deployment version, time, node health and relevant execution counts. If live evidence is absent or cannot be tied to the reviewed version, mark live behavior blocked.

## Evidence record

For each finding record: scope and version, stage or node, expected behavior, sanitized observation and source, timestamp if applicable, impact, status, and a reproducible next check. Exclude secrets and personal data.

## Worked example: four native exports

One audit reduced 26 static warnings to one. The first three workflows had zero remaining warnings. Six local replay attempts against the voice booking insert produced one stored row and preserved the first result. That proves a local storage property, not one CRM delivery on a live host.

For your own evidence, compare simultaneous copies of one trigger with a distinct event and a retry after a timeout. Expect one reservation for the repeated key and a new one for the distinct event. Check for an atomic unique constraint before the first side effect, not a read followed by a write. If the request succeeded but the response was lost, require destination deduplication or reconciliation before another attempt. Replaying a successful record must not resend an alert.

## Host handoff

Request a sanitized result for each check: bound credential and permissions, production webhook path, schedule and time zone, table constraint, retention longer than the retry window, attached error workflow, bounded retries for transient errors, terminal handling for permanent failures, and test CSV cells opened as text in the intended spreadsheet. Quoting alone is not a formula defense. Include leading whitespace, tabs and formula prefixes in the evidence.

## Decision

- Pass: supplied evidence supports each applicable requirement, including live behavior where claimed.
- Fail: evidence directly contradicts an agreed requirement. Identify the affected stage and scope.
- Blocked: evidence is missing, ambiguous or cannot establish the claimed behavior. Record what evidence would resolve it.
