---
name: automation-workflows-verification-checker
description: Use when an agent has run Automation Workflows (automation-workflows by jk-0001) and its output is about to be trusted: verifies that the automation audit math, the trigger-condition-action design, the field mapping tests, and the ROI payback calculation hold up against the subject's own playbook before a workflow is switched on. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside automation-workflows; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: automation-workflows
  subject-publisher: jk-0001
  subject-version: 0.1.0
---

# Automation Workflows Verification Checker

Automation Workflows is a playbook for solopreneurs: a one hour automation audit that ranks tasks by time cost, a tool choice among Zapier, Make, and n8n, a workflow design template built on trigger, conditions, actions, and error handling, a build and test sequence, and a weekly and monthly maintenance rhythm. Its output is a workflow design or a live automation in someone's business tools. That output touches real leads, invoices, and customer messages, so a design that was never rechecked against the playbook's own tests can fail quietly for weeks. This checker rechecks the work before it is trusted.

The checker works from the artifacts the playbook itself creates: the audit sheet, the design document, the test log, and the maintenance doc. If one of those artifacts does not exist, that absence is the first finding, because the playbook treats each of them as part of the work rather than paperwork after it.

## What the subject claims

- The audit ranks tasks by a stated formula: "Time Cost = (Minutes per task x Frequency per month) / 60", worked over a week of tracked tasks.
- Good candidates are "repetitive", "rule-based", "high-frequency", and "time-consuming (takes 10+ minutes)"; judgment work such as customer discovery interviews is explicitly a poor candidate.
- Every design follows the template of TRIGGER, optional CONDITIONS, numbered ACTIONS, and ERROR HANDLING, and the testing checklist requires testing "with edge cases (empty fields, special characters, long text)" and intentionally causing a failure to see whether alerts work.
- The ROI section gives a payback rule: "If payback period < 3 months" the automation is worth it, and over 6 months it is probably not, using a $50/hour value for setup time.
- Maintenance is scheduled: a "Weekly check (5 min)" scanning workflow logs for errors and a "Monthly audit (15 min)" that disables or deletes unused workflows.

- The tool comparison is concrete: Zapier at "$20-50/month" for simple 2-3 step workflows, Make at "$9-30/month" for visual multi-step work, and n8n free self-hosted or $20/month for complex branching logic, with a recommendation to start on Zapier and graduate when its limits bite.

- The build sequence for Zapier is ordered and testable: choose the trigger app, connect the account by OAuth, test the trigger, add the action, map fields, test the action, repeat, then "turn on Zap".
- The design principles cap early ambition: "start with 2-3 steps, add complexity later", test each step individually before chaining, and "Always include error notifications so you know when things break".
- The mistakes list names the failure this checker is built around: automating a bad process, over-automating rare judgment tasks, and building too complex too fast.

## Failure modes this checker watches

**Audit math drift.** The ranking that decides what gets automated rests on the time cost formula. If minutes or frequency are estimated instead of tracked, or the division is skipped, the highest cost task may not be the one automated, and the whole priority order is fiction.

**Judgment work automated anyway.** The playbook excludes tasks requiring nuance or creativity. A design that automates custom proposals or discovery interviews contradicts the subject's own candidate test and produces generic output in the moments customers judge most.

**Missing error handling branch.** The design template requires an ERROR HANDLING line, and the mistakes list warns that an automation that breaks silently causes "silent failures". A workflow with no failure alert can drop leads or invoices for a month while the owner assumes it works.

**Field mapping never tested with edge cases.** The common issues table names wrong field mapping as the cause of missing or incorrect data. A workflow tested only with one clean sample can write names into email columns or truncate long text on the first real submission.

**Duplicate firing left in.** The same table names "Duplicate triggers" as the cause when a workflow runs multiple times, fixed by de-duplicating on a unique ID. Without that check, one form submission can create two CRM rows, two welcome emails, and two follow-up tasks.

**ROI payback asserted, not computed.** A recommendation that skips the payback formula, or uses a different hourly value without saying so, can sell an automation whose setup cost never returns, the exact waste the ROI section exists to prevent.

## Procedure

1. Re-read the audit table behind the recommendation. Recompute time cost for the top three tasks with the subject's formula and confirm the sort order matches the recommendation.
2. Check each automated task against the candidate test: repetitive, rule-based, high-frequency, 10 or more minutes. Refuse a design that automates a task the playbook lists as a poor candidate without a written reason.
3. Read the workflow design and confirm all four template parts are present: trigger, conditions (or an explicit statement that it runs every time), numbered actions, and an error handling branch naming where the alert goes.
4. Inspect the test evidence. Require a test run for each action, a field mapping check, at least one edge case run (empty field, special characters, or long text), and one intentional failure that produced the promised alert.
5. Check for a de-duplication rule keyed to a unique ID on any workflow whose trigger can fire twice for one event.
6. Recompute the ROI payback with the stated setup hours, the $50/hour value, and the monthly tool cost. Confirm the verdict (under 3 months worth it, over 6 months probably not) follows from the arithmetic.
7. Confirm the maintenance plan exists: weekly log scan, monthly audit, and a documentation entry naming what the workflow does, when it runs, which apps it connects, and how to troubleshoot it.

8. Check the tool choice against the comparison table and the selection guide: a complex branching workflow placed on a simple tool, or a two-step workflow placed on a self-hosted stack, needs a written reason.
9. Confirm each live workflow appears in the workflow documentation doc with its apps and troubleshooting notes, since the monthly audit depends on that record existing.

10. Re-run the common issues table against the live workflow: trigger conditions, rate limits and permissions, field mapping, and duplicate handling each get one explicit check.
11. Confirm delays were considered where actions call slow APIs, since the design principles call for delays between actions when needed.
12. Record the verdict with the workflow name and date, so the monthly audit can see which workflows were verified and which were only built.

## Verdict form

`AUTOMATION-WORKFLOWS-VERIFY: PASS` or `AUTOMATION-WORKFLOWS-VERIFY: FAIL <mode> <evidence>` with fields: workflow name, audit recompute result, error branch present (yes/no), edge case test seen (yes/no), payback months recomputed.

## Worked example

An example run: an agent designs a lead capture workflow (form submission to Airtable, welcome email, Notion follow-up task, Slack notice) and reports it ready. The checker recomputes the audit and finds the design sound, but the design document has no ERROR HANDLING line and the test log shows only one clean submission. The checker issues FAIL missing-error-branch, evidence: design template section absent and no intentional failure test recorded. The workflow stays off until an alert route is added and a forced failure produces the alert. The owner then also discovers the duplicate trigger risk on the same design: with no unique ID de-duplication, the checker notes the second failure mode waiting behind the first, and both are fixed in the same pass before the Zap is turned on.

The verdict, the missing branch, and the duplicate risk are written into the workflow documentation doc, so the next monthly audit starts from evidence rather than from memory of the build session.

## Limits

This checker verifies the design, the arithmetic, and the test evidence against the playbook. It cannot watch the live Zap, Make scenario, or n8n workflow over time, cannot prove the connected apps kept their APIs stable, and cannot judge whether the underlying business process was worth fixing before it was automated. It also cannot confirm that time figures in the audit were honestly tracked rather than reconstructed afterward; it can only check that the arithmetic and the ranking follow from the figures given. Where the audit sheet itself survives, prefer recomputing from it over any summary of it.

A workflow that passes today can still break tomorrow when a connected app changes its interface. The weekly log scan the subject prescribes is the ongoing control; this checker verifies that the scan is scheduled and that its error channel is a place the owner actually reads.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "automation-workflows-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
