---
name: browserbase-verification-checker
description: Use when an agent has run Browserbase Persist with captcha (browserbase by jamesfincher) and its output is about to be trusted: checks that Browserbase sessions, contexts, and persistence behaved as claimed, that captcha and recording defaults were as reported, and that sessions were terminated rather than left running. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside browserbase; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: browserbase
  subject-publisher: jamesfincher
  subject-version: 1.0.0
---

# Browserbase Persist with captcha Verification Checker

Browserbase Persist with captcha manages persistent Browserbase cloud browser sessions through scripts/browserbase_manager.py, using BROWSERBASE_API_KEY and BROWSERBASE_PROJECT_ID. It creates named contexts that preserve authentication across sessions, creates sessions with captcha solving and recording on by default, supports keep-alive sessions with timeouts up to 6 hours, and provides navigate, screenshot, execute-js, get-cookies, get-recording, and terminate-session commands. A report that a session is logged in, recorded, or cleaned up is a claim about remote state, so it needs checking against the manager own list and detail commands before it is trusted.

Run the session and context checks while the session records are still available from the manager. Statuses change as sessions time out or are terminated, so the check should record the status it saw and when it saw it, rather than relying on memory of the workflow report.

## What the subject claims

- A setup test, `browserbase_manager.py setup`, that validates credentials, SDK, Playwright, and the API connection and should return "status": "success" with all steps passing.
- Defaults stated as captcha solving on, session recording on, and auth persistence through contexts used with `--persist`, with opt outs `--no-solve-captchas` and `--no-record`.
- Context commands create-context with a `--name`, list-contexts, and delete-context, with guidance of one context per site and no concurrent sessions on the same context.
- Session creation options including `--context-id`, `--persist`, `--keep-alive`, `--timeout 3600`, `--region us-west-2`, `--proxy`, and `--viewport-width` and height.
- Limits stated in the notes: a 5 minute connection timeout after creation, session timeout from 60 to 21600 seconds, and recordings downloadable with get-recording only after termination.

## Failure modes this checker watches

### 1. Persistence claimed but cookies never saved

A session created without --persist, or terminated without the persist step completing, leaves the context without the login state, so the next session starts logged out despite a report of persistent login. The failure only appears on the next run, which makes it easy to misattribute.

### 2. Session left running and billing

Keep-alive sessions survive disconnections and must be explicitly terminated, so a forgotten session runs until its timeout, up to 6 hours. A workflow that reports cleanup done while list-sessions still shows RUNNING is both a cost and a security exposure, since the browser holds logged in state.

### 3. Captcha or recording default misreported

A run created with --no-solve-captchas or --no-record, or on a plan where those features behave differently, contradicts a report that captchas were solved automatically or that a recording exists. Trying to download a recording that was never enabled wastes the review step the recording was meant to support.

### 4. Wrong context or concurrent context use

Using one context for two different sites, or running concurrent sessions on the same context against the document guidance, can mix or corrupt saved authentication. The resulting login confusion looks like a site problem rather than a context handling problem.

### 5. Screenshot or extracted text from the wrong page

A navigate that redirected to a login page, an error page, or a captcha page still returns a screenshot and can return extracted text. Reporting that material as the target page content, without checking the page title or URL reached, misstates what was actually visited.

## Procedure

1. Run list-sessions and get-session for the claimed session ID and confirm its status, region, timeout, and context match the report.
2. Run list-contexts and confirm the named context exists, and that the session was created with --persist if persistence is claimed.
3. Check the create-session options actually used for captcha solving and recording flags, and do not accept default claims when opt out flags were passed.
4. For any screenshot or extracted text, confirm the navigated URL and page title from the session output match the intended page, not a login or challenge page.
5. After get-recording is claimed, confirm the session was terminated first and that the output file exists and is non-empty.
6. At the end of the check, run list-sessions with status RUNNING and flag any session the workflow left open, with its age and timeout.
7. Refuse a PASS based only on a session ID being returned at creation; creation is not proof of login, persistence, or cleanup.

## Verdict form

`BROWSERBASE-VERIFY: PASS` or `BROWSERBASE-VERIFY: FAIL <mode> <evidence>` with fields: subject output identified, source or artifact checked, mode number on failure, and the evidence snippet or count that decided the verdict.

## Worked example

Example run: a research workflow reports a persistent logged in session, a downloaded recording, and clean shutdown. The checker runs list-sessions and finds the session still RUNNING in keep-alive mode, and the create options show no --persist flag. It files FAIL mode 2 with the session status as evidence, and the session is terminated properly before the persistence claim is retested.

## Limits

This checker can verify session and context state through the manager commands and the files produced, but it cannot prove what happened inside a web page between recorded steps, and it cannot audit the Browserbase platform itself. It does not judge whether holding a persistent logged in session for a given site is appropriate; that decision stays with the user.


It also cannot inspect pages that were visited without a navigate record, a screenshot, or extracted text being kept. Sessions whose only evidence is a narrative summary can be checked for lifecycle and cleanup, but not for what their pages contained.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "browserbase-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.**
Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.**
The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.**
Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
