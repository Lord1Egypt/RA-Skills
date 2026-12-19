---
name: notion-verification-checker
description: Use when an agent has run Notion (notion by steipete) and its output is about to be trusted: verifies that writes landed in the intended page or data source, that the database_id and data_source_id were not swapped, that property values read back as intended, and that reads accounted for the API rate limit and pagination rather than reporting a partial workspace as the whole. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside notion; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: notion
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Notion Verification Checker

The Notion skill drives the Notion API with `curl`: it stores an integration key at `~/.config/notion/api_key`, sends it as a Bearer token with the required `Notion-Version: 2025-09-03` header, and searches, creates, queries, and updates pages, data sources, and blocks. API calls return success codes for work that can still be wrong in substance: a page created in the wrong database, a property set to a near-miss value, a query that returned the first page of results and was read as all of them. This checker reads the workspace back before the run's claims are trusted.

## What the subject claims

- Every request needs the `Authorization: Bearer $NOTION_KEY` header and "The `Notion-Version` header is required. This skill uses `2025-09-03`".
- In this version "databases are called 'data sources' in the API", and each database has two IDs: "Use `database_id` when creating pages (`parent: {"database_id": "..."}`)" and "Use `data_source_id` when querying (`POST /v1/data_sources/{id}/query`)".
- Target pages and databases must be shared with the integration ("click '...' → 'Connect to' → your integration name") before the API can reach them.
- "Rate limit: ~3 requests/second average", so bulk work must be paced.
- Property values take exact shapes, for example a select is `{"select": {"name": "Option"}}`, a date is `{"date": {"start": "2024-01-15", "end": "2024-01-16"}}`, and a title is an array of text objects.

## Failure modes this checker watches

### The two IDs swapped
The 2025-09-03 split between `database_id` and `data_source_id` is the subject's sharpest edge. Creating a page against the wrong ID, or querying with the `database_id`, can fail outright, which is the kind outcome, or succeed against a related but wrong container in a workspace with several similar databases, which is not. Every conclusion drawn afterward inherits the wrong container.

### Write landed somewhere else
A create or PATCH returns a page object, and an agent that reads only the status code never checks the parent. Pages created under the wrong parent page, blocks appended to a similarly named page, or a property update applied to the wrong row all look identical in a success response. The workspace quietly diverges from what the user was told happened.

### Property value near-miss
Select and multi-select values are names, and a name that does not match an existing option can be rejected or can create a new option, depending on the call. Dates without times land at midnight, a status set to "Done" when the workflow's value is "Complete" leaves the item out of every filtered view, and a number sent as a string fails to total. The record exists and is subtly wrong in the field people filter and report on.

### Partial read reported as complete
Search and query responses paginate, and the subject's rate limit of about 3 requests per second tempts an agent to stop early. A query reported as "all active projects" that only read the first page of results understates the workspace, and a bulk update throttled by rate limiting may have applied to some rows and not others while the run reports blanket success.

### Integration never had access
If a page was never shared with the integration, the API returns not-found style errors that are indistinguishable from "this page does not exist". An agent can report a page as missing, or create a duplicate of it elsewhere, when the real problem is a sharing setting. Absence claims from this API are only as good as the access check behind them.

### Blocks beyond the first page of children
Reading a page's content through `GET /v1/blocks/{page_id}/children` returns a page of blocks at a time. A run that reads only the first response can miss most of a long page, then report the page as short, or append content believing it follows a passage it never saw. Content claims about a page are only as complete as the block pagination behind them.

### Archived or trashed objects treated as live
Pages and data sources can be archived, and an API read can return an object that no longer appears in anyone's workspace views. A run that updates an archived page, or counts one in a report, has acted on a ghost: the call succeeds, the user sees nothing change.

## Procedure

1. Record the run's calls: method, endpoint, the IDs used, and the JSON bodies sent, plus each response. Claims without the underlying calls cannot be verified; refuse them.
2. For every ID in the run, classify it: fetch the object and confirm whether it is a `database_id` or a `data_source_id`, and that each call used the ID type the subject prescribes for that operation.
3. Read back every created or updated page with `GET /v1/pages/{page_id}` and every appended block with `GET /v1/blocks/{page_id}/children`. Compare parent, property values, and block content against what the run intended, field by field.
4. For select, multi-select, and status properties, compare the stored name character by character against the intended option, and check the data source schema for unexpected new options the write may have created.
5. For every query or search the conclusions rest on, check the response for `has_more` and follow `next_cursor` until the result set is complete. Recompute any counts from the full set, not the first page.
6. For bulk writes, count successes and failures individually in the responses. Any 429 or partial failure must appear in the report; a blanket "all updated" over a mixed record fails.
7. Where the run claims something does not exist, verify access before accepting the claim: confirm the integration is connected to the parent page or workspace area through search results that do return siblings. An unshared target is reported as "not visible to the integration", never as "does not exist".
8. Confirm the API key was read from `~/.config/notion/api_key` and never printed into the run record, the output, or any shared command line.

9. When reading page content, follow block pagination to the end and record the total block count; compare it with any claim the run makes about the page's length or contents.
10. Check the `archived` and `in_trash` flags on every object the run created, updated, or counted, and exclude or flag any that are not live in the workspace.

11. Date the verification: record when the read-backs were taken, since a shared workspace keeps changing and the verdict describes the workspace at that moment.

## Verdict form

`NOTION-VERIFY: PASS <objects-checked> <queries-completed>` or `NOTION-VERIFY: FAIL <mode> <page-or-data-source-id> <evidence>`

## Worked example

An example run creates a task row and reports "Task added to Projects, status Todo". The checker reads the page back and finds the parent is a different data source with a similar name, because the run created the page using a `data_source_id` where a `database_id` belonged and the call resolved to the wrong container; the status also reads "To Do", a newly created option, while the team's board filters on "Todo". Verdict: FAIL wrong-container and FAIL property-near-miss, with the read-back JSON quoted. The row is moved, the stray option is flagged for cleanup, and only then is the task reported as added.

## Limits

This checker can verify what the API reads back at the moment of checking. It cannot see pages the integration was never shared on, judge whether the content written into Notion is true, or detect a teammate's concurrent edit that lands after the read-back. Views and their filters are UI-only, as the subject notes, so this checker cannot verify how a result will appear on anyone's board.

Permissions cut both ways: the checker reads through the same integration access as the subject, so a page wrongly shared with the integration, or a property visible to the integration but not to the user, sits outside what either can see. Access questions are settled in the workspace's sharing settings, not by API inspection.

Where the workspace is shared, naming the checker run's time lets a later editor tell a verification failure apart from an ordinary later change.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "notion-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
