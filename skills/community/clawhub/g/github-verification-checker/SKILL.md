---
name: github-verification-checker
description: Use when an agent has run Github (github by steipete) and its output is about to be trusted: it verifies that output produced with the gh CLI, including gh pr checks, gh run list and view, and gh api queries, was read from the intended repository and that CI conclusions match the actual run and check state rather than a stale or partial listing. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside github; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: github
  subject-publisher: steipete
  subject-version: 1.0.0
---

# Github Verification Checker

The Github skill drives GitHub through the `gh` CLI, using `gh issue`, `gh pr`, `gh run`, and `gh api`, with `--repo owner/repo` specified whenever the working directory is not the repository in question, and `--json` with `--jq` for structured output. Typical work is checking CI on a pull request with `gh pr checks 55`, listing recent workflow runs, and reading failed steps with `gh run view <run-id> --log-failed`. Because a single wrong repository flag or a stale run listing can flip a merge decision, the conclusions drawn from gh output need checking against the repository and run they claim to describe.

Prefer re-running the command over reading a pasted transcript. Pasted gh output can be trimmed, reordered, or taken from an earlier state of the pull request, while a fresh run against the named repository shows the state the decision will actually rest on.

## What the subject claims

- Always specify `--repo owner/repo` when not in a git directory, or use URLs directly, so commands act on the intended repository.
- CI status on a pull request is read with `gh pr checks 55 --repo owner/repo`.
- Recent workflow runs are listed with `gh run list --repo owner/repo --limit 10`, a run is inspected with `gh run view <run-id>`, and only failed steps are shown with the `--log-failed` flag.
- Advanced data comes from `gh api`, for example `gh api repos/owner/repo/pulls/55 --jq '.title, .state, .user.login'`.
- Most commands support `--json` for structured output, filterable with `--jq`, as in the issue list example producing number and title pairs.

## Failure modes this checker watches

### 1. Wrong repository read

Omitting `--repo` outside a git directory, or running inside a different checkout, makes gh answer for the wrong project. A green report for a same-numbered pull request in another repository can green-light a merge that was never checked.

### 2. Stale run presented as current

`gh run list --limit 10` returns recent runs, and the newest run for a branch may still be queued or superseded by a newer commit. Reporting an older passing run as the state of the current head hides a failure that already exists.

### 3. Failed steps read from the wrong run

`gh run view --log-failed` is run-specific. Attaching logs from an earlier run to a later failure sends the fixer after a problem that is already solved, while the real failing step goes unread.

### 4. jq filter silently dropping the deciding field

A `--jq` expression that projects only title and state can drop the mergeable, draft, or check conclusion fields the decision actually depends on. The output looks clean and complete precisely because the inconvenient field was filtered out before anyone saw it.

### 5. API result mistaken for the whole set

`gh api` list endpoints paginate. Treating the first page as the full list of issues, pull requests, or runs understates counts and can miss the one open item the query was meant to find.

## Procedure

1. Record the repository the conclusion is about, then re-run the same gh command with an explicit `--repo owner/repo` and compare the two outputs field by field.
2. For a pull request conclusion, re-run `gh pr checks <number> --repo owner/repo` and confirm every check name, its status, and its conclusion match what was reported, with none still pending at report time.
3. For a run conclusion, take the run ID from `gh run list` yourself, confirm its head SHA matches the commit under discussion, then open it with `gh run view <run-id> --repo owner/repo`.
4. Where failure was reported, re-run with `--log-failed` on that same run ID and confirm the failing step names match the report.
5. Re-run any `gh api` query without the `--jq` projection, or with the fields the decision needs added, and confirm nothing material was filtered away.
6. For list-based claims, check pagination by requesting the next page or a larger limit, and confirm the reported count is the total, not the first page.
7. Refuse conclusions stated without a repository, a pull request or run identifier, and a timestamp, since none of them can be re-checked later.

## Verdict form

`GITHUB-VERIFY: PASS` or `GITHUB-VERIFY: FAIL <mode-number> <evidence>` where evidence names the artifact checked, the source of truth compared against, and the exact mismatch found. A pass with no evidence listed is not a pass.

## Worked example

Example run: an agent reports that pull request 55 is green and ready. The checker re-runs `gh pr checks 55` with the explicit `--repo` flag and finds the report came from a fork checkout, and that in the intended repository one check is still pending and another failed on the current head SHA. It fails under mode 1 and mode 2, and the merge waits for the real checks.

## Limits

This checker can only re-query what the checker's own gh authentication can see, so private repositories outside that access stay unverified. It also cannot freeze GitHub state: checks keep moving, so a verdict describes the moment it was re-read, not a permanent property of the pull request.

It also cannot judge whether merging was wise, whether a failing check matters for the change at hand, or whether a reviewer approved for the right reasons. It settles the narrower question of whether the gh evidence quoted for the decision was real, current, and read from the right place.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "github-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
