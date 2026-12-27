---
name: "dr-agent-backup"
description: "Set up, audit, repair, or restore a six-hour Azure DevOps workspace backup."
---

# DR. Agent Backup

Use when setting up, auditing, repairing, or restoring backup continuity for a Daniel-owned agent.

## Outcome

One deterministic, non-LLM systemd user timer is the only process allowed to commit and push workspace backups. Every six hours it stages safe restore-relevant files, commits when needed, and pushes to the approved Azure DevOps remote. A failed run is recorded durably for the central independent monitor; Shepard owns fleet backup failure notifications. Employee-local backup handlers must not send duplicate direct notifications. Preserve Bunny’s independent notification path for Shepard’s own backup if Shepard is unavailable. Conversational agents and health checks never run an independent `git push`.

## Required design

1. Use Pattern B1: a manifest-backed runner, not an agent/LLM or OpenClaw cron.
2. Use one `systemd --user` timer with `OnBootSec=5min`, `OnUnitActiveSec=6h`, `AccuracySec=5min`, and `Persistent=true`.
3. Make the runner load its manifest and credential contract at run time, set `GIT_TERMINAL_PROMPT=0`, and use the approved askpass helper.
4. Stage only allowlisted restore-relevant paths under the global scope below. Preserve explicitly approved existing snapshot exceptions; do not delete existing backup data or rewrite history as part of a scope change.
5. Scan staged names and text for high-risk credential patterns before committing.
6. Commit only intentional staged changes, push the approved existing remote and branch, write a local ledger outside Git, and exit non-zero on any credential, staging, commit, remote, or push failure.
7. Record backup-run failures durably on the employee without sending a local direct message; Shepard’s independent watchdog must detect and report the event even if the service recovers between polls. Alert for failed runs, credentials, integrity, unsafe content and stale or missing backup receipts. Deduplicate only identical incidents, retry failed notification delivery, repeat unresolved incidents and escalate; never let cooldown hide a new failure. Do not retire the existing direct handler until the central path is verified end-to-end and pending incidents are preserved.
8. Add an independent read-only watchdog on Shepard for each in-scope employee backup. Monitor Shepard’s own backup independently from Bunny and preserve Bunny’s alert path if Shepard is unavailable. No watchdog may commit or push. Distinguish backup status from agent availability; Hannah’s retired backup is excluded.

## Alert and watchdog contract

- Retry only positively identified transient remote-health errors (such as HTTP 500/502/503/504 or timeouts): three attempts five minutes apart. Unknown, mixed, authentication, integrity and stale-backup failures alert without this delay.
- Poll at least every 15 minutes. Alert if the most recent verified backup is over eight hours old, its timer is disabled or stopped, its receipt is missing or invalid, or the target is unreachable for three checks. Interpret each runner's actual receipt format and separately verify remote alignment; no-change success is not necessarily a new push.
- Retry failed notification delivery without marking it sent; repeat unresolved incidents every four hours and mark them urgent after 24 hours. Keep failure signatures separate so a changed or more serious issue is never suppressed by a previous alert.
- Monitor the monitor and its notification path from a separate failure domain. If this or an independent delivery path is unavailable, explicitly report the gap; a host cannot report its own outage and no delivery can be guaranteed while its only route is down.
- Test transient recovery, persistent failures, stale or malformed receipts, stopped timers, host outage, notifier failure and retry, suppression, escalation and recovery. Prove an actual scheduled trigger and delivery independently. Verify an isolated restore and explicitly report data outside its coverage.
- Original work documents are outside the default Git backup. Their Markdown extracts do not preserve original files, images, layout, or other non-text content. Add a separate originals backup only when Daniel explicitly requests and approves one.

## Ownership rule

The backup runner exclusively owns routine Git commit/push for the workspace. Agents may edit approved durable files but must leave them for the next runner. Do not use plain `git push` from an agent runtime; it does not inherit the runner's credential contract and creates false backup failures.

## Preflight

Before enabling or manually running a new or repaired runner:

1. Confirm the existing approved Azure DevOps remote, branch, credential method, and valid provider target for failure notifications.
2. Inspect `git status --short` and classify each restore-relevant dirty path as intentional durable content, intentional deletion, generated/runtime artifact, or unresolved.
3. Keep raw session exports and state-migration artifacts untracked; do not broadly exclude curated daily memory files.
4. Refuse to arm a runner over unresolved or sensitive content. Correct the manifest, exclusions, or worktree first.
5. Verify the credential file exists with mode `600`, required key names are present without exposing values, and the askpass helper is executable.

## Setup and repair

1. Audit the existing manifest, runner, installed service/timer, failure handler, Git remote/branch, and worktree.
2. Create or repair the manifest, runner, local ledger, service, timer, durable failure event recording, central notifier, and focused tests.
3. Validate JSON, Python/shell syntax, unit rendering, and `systemd-analyze --user verify`.
4. Dry-run notification rendering without live delivery.
5. Run one real backup after preflight is clean; verify its commit/push, ledger, and remote alignment.
6. Install and enable the timer; verify it is enabled/active and has a next trigger.
7. Retire duplicate backup timers and agent-driven push paths only after confirming the new owner is live; preserve distinct health monitoring until replacement coverage is proven.
8. Deploy and validate the independent watchdog and recovery tests for each authorized agent. Prove durable capture of failures that recover between polls, notification retries, and the independent Bunny fallback for Shepard before removing an employee’s direct alerts. Do not claim fleet-wide coverage from a single-host pilot.

## Default tracked scope

Apply the same rules to every in-scope agent; retire or exempt an agent only when Daniel explicitly says so. Host-specific paths, transport credentials and identities are configuration, not policy exceptions.

Include: agent identity and operating instructions, curated memories, intentional durable workspace configuration and automation, workspace skills, active document reviews, and **complete registered work-document Markdown extracts under `memory/documents/`**, including extracts whose ancestor is named `media`, `artifacts` or `scratch`. Never truncate an extract to fit a file-size limit. Scope exceptions must be explicit and recorded.

Exclude: original uploaded documents and other media; credentials, API keys, environment files and auth profiles; operating-system and installed software files; project repository checkouts; caches, logs, raw transcripts, runtime state, databases and generated temporary files. Preserve separately approved existing snapshot exceptions and previously backed-up files; this rule does not authorize deletion or history rewriting.

Secret-scan new or changed extracts and recheck staged content before commit. Do not log findings or file contents. A file blocked for a possible secret must not enter the backup; continue backing up other safe material and mark document coverage **partial**, with independent, repeated alerts until resolved. An unavailable scanner is a failure, not a successful backup. Never treat an excluded, unsafe, unreadable or stale extract as covered.

The independent watchdog must check document coverage as well as the backup receipt: alert immediately for blocked or invalid coverage, and alert when a missing or changed extract remains unsaved beyond the backup freshness threshold. Monitor the watchdog itself from a separate host. Prove actual remote contents and an isolated restore, not merely a successful runner exit.

## Approval boundaries

Ask Daniel before creating a repo or remote, changing credentials/PATs or access controls, using a new notification target or changing its cooldown, committing sensitive/customer data, deleting history, or rewriting commits.

## Shared release

This is a shared fleet skill. Follow the shared-skill source-of-truth rule in `dr-agent-baseline`: after a behavior change, publish a new ClawHub version, verify the registry resolves it, then install/apply that exact release on each in-scope agent. Do not present a local Workshop or workspace revision as canonical.

## Completion evidence

Report the runner and timer state, next trigger, real commit/push and remote alignment, notification policy, tracked/excluded scope, validation results, and any limitation. For a skill revision, also report the ClawHub version and verified fleet-application status. This skill does not replace VM snapshots or system backups.
