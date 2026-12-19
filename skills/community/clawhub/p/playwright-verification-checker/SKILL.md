---
name: playwright-verification-checker
description: Use when an agent has run Playwright (Automation + MCP + Scraper) (playwright by ivangdavila) and its output is about to be trusted: verifies that delivered specs, configs, and automation scripts obey the subject's own output gates, with no sleep based synchronization, no forced clicks, single element locators, and no committed credentials or storageState. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside playwright; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: playwright
  subject-publisher: ivangdavila
  subject-version: 1.0.4
---

# Playwright (Automation + MCP + Scraper) Verification Checker

This Playwright skill writes, repairs, and debugs browser tests and automation: specs and `playwright.config.ts`, locator strategy ordered role and label first, then test ID, then CSS, login reuse through `storageState`, request mocking and HAR replay via `page.route`, trace capture for failures, and bounded scraping of JS rendered pages. It publishes its own output gates for anything it delivers. A suite that passes while breaking those gates is worse than a red suite, because it teaches the team to trust green. This checker holds delivered Playwright work to the standard the subject itself wrote down.

## What the subject claims

- "Never sleep; assert": `page.waitForTimeout(500)` is to be replaced by web-first assertions that re-check until the expect timeout, and its output gates demand "Zero `waitForTimeout` used for synchronization and zero `networkidle` waits".
- Locators resolve to exactly one element "without `.first()`/`.nth()` standing in for a real filter", narrowing instead with `.filter({ hasText })` or a parent chain.
- `force: true` on a click "hides the bug": it bypasses the actionability checks that report a real overlay or disabled control, so the blocker is found in the trace and dismissed in a fixture instead.
- Timeouts are budgeted, not inflated: "test 30 000 ms, expect 5 000 ms" are the stated defaults, and a slow step raises that assertion's timeout, not the global test timeout.
- Isolation is one test, one fresh context, one account it owns, with accounts indexed by `parallelIndex` when workers run in parallel, because shared mutable accounts make failures order dependent.
- `storageState` files "are live credentials", to be gitignored and never written into a shared or synced folder, and trace is configured `on-first-retry` at minimum with failure artifacts uploaded in CI.

## Failure modes this checker watches

**Sleep synchronization left in the spec.** A `waitForTimeout` that survived delivery makes the test pass on a fast machine and flake on a loaded runner, and it hides which state the test actually needed. The subject bans it outright, so any occurrence is a defect, not a style point.

**Strict mode silenced by position.** `.first()` or `.nth(0)` used to quiet a strict mode violation freezes an accidental DOM order. The next promo card or list change silently retargets the test at a different element while the suite stays green.

**Forced clicks over real blockers.** `force: true` clicks through cookie banners, modals, and disabled states that a real user cannot pass. The test certifies a flow the user is actually blocked in, which is the most expensive kind of false pass.

**Green by retry and timeout inflation.** Raised global timeouts and retries can carry a genuinely broken flow across the line. The subject's own arithmetic, a per test flake probability compounding across a suite, means a passing run with a rising flaky count is a deteriorating suite wearing a green badge.

**Credential leakage through artifacts.** A committed `storageState` file, a token printed into a trace or report, or auth state saved outside a gitignored path turns a test deliverable into a live credential leak. Traces and videos carry page content, so uploaded CI artifacts count as sensitive.

**Assertions on calls, not outcomes.** A test that asserts a request was made or a function returned, rather than user visible text, URL, or enabled state, passes while the feature is broken. The subject names this signature directly: no error, test passes, feature is broken.

## Procedure

1. Grep the delivered specs and scripts for `waitForTimeout`, `networkidle`, `force: true`, `.first()`, and `.nth(`. Every hit must be justified against the subject's gates or the delivery fails.
2. Read `playwright.config.ts` and compare timeouts against the stated defaults (test 30 000 ms, expect 5 000 ms). Flag any global inflation and check that trace is set to `on-first-retry` or stronger.
3. For each locator in the changed specs, confirm the strategy order was followed (role, label, or text first) and that the locator as written resolves to one element by construction, through filters or scoping rather than position.
4. Check isolation: one account per worker indexed by `parallelIndex` or an equivalent scheme, no shared mutable seed data between tests that can run in parallel.
5. Audit the deliverable for secrets: no `storageState` file tracked, no token or cookie in traces, reports, or committed snapshots, and auth artifacts only in gitignored paths.
6. Read the assertions and confirm they check user visible outcomes, not internal calls. A spec whose assertions would still pass with the feature's visible behavior removed fails this step.
7. Confirm the suite was run headless, since the subject warns that a suite passing only headed differs in fonts, codecs, and window size from CI. Require the run's own output, not a summary of it.

8. Where a failure was diagnosed, confirm a trace was captured before the rewrite, as the subject's capture before you rewrite rule requires, and that the fix addresses what the trace's DOM snapshot shows.
9. Check browser and version pinning: the installed Playwright version, the browser builds, and any Docker image tag must agree, per the subject's rule that `mcr.microsoft.com/playwright:vX.Y.Z-*` matches the package exactly.
10. Confirm no production or destructive flow (real payment, deletion, email send) is exercised by the delivered specs without an explicit opt-in recorded for the session.

## Verdict form

`PLAYWRIGHT-VERIFY: PASS` or `PLAYWRIGHT-VERIFY: FAIL <mode> <evidence>`, with fields: files inspected, gate violations found by category, config timeouts compared, artifact and credential audit result, and the evidence for any failure.

## Worked example

An example run: an agent delivers a repaired checkout spec, green in CI, explaining that the flake is fixed. The checker greps the spec and finds a `waitForTimeout(2000)` before the payment assertion and a `.first()` on the pay button locator, added to silence a strict mode violation from a promo banner. Verdict: FAIL sleep synchronization and strict mode silenced by position, evidence being the two lines and the trace showing the banner intercepting pointer events. The real fix is dismissing the banner in a fixture, and the suite goes back.

The example generalises: in delivered Playwright work, the dangerous
defects are rarely syntax. They are the small escapes, a sleep, a
position selector, a forced click, that convert a real user facing
problem into a green checkmark.

## Limits

This checker verifies delivered code and configuration against the subject's stated gates; it does not re-run the whole suite against every browser engine, and it cannot prove a test would catch a future regression. Flakiness is statistical, so a clean single run is evidence, not proof, and long horizon flake rates remain the team's own telemetry to watch.

It also cannot certify the product under test: a perfectly gated suite
can faithfully verify the wrong behavior if the requirements fed to it
were wrong. MCP driven exploration leaves no committed artifact, so
work done only through MCP can be checked for its reported findings
but not for code quality, and the verdict should name that scope.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "playwright-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
