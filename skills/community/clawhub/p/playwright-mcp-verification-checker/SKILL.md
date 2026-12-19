---
name: playwright-mcp-verification-checker
description: Use when an agent has run Playwright MCP (playwright-mcp by spiceman161) and its output is about to be trusted: verifies browser_snapshot or browser_get_text evidence behind claimed actions, checks that selectors hit the intended elements, and confirms the server's security flags (allowed hosts, blocked origins, HTTPS handling) matched what the task required. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside playwright-mcp; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: playwright-mcp
  subject-publisher: spiceman161
  subject-version: 1.0.0
---

# Playwright MCP Verification Checker

Playwright MCP exposes browser control through the `@playwright/mcp` server and tools such as `browser_navigate`, `browser_click`, `browser_type`, `browser_snapshot`, `browser_get_text`, and `browser_evaluate`, across Chromium, Firefox, and WebKit. The server is configured by flags including `--headless`, `--browser`, `--viewport-size`, `--allowed-hosts`, `--blocked-origins`, `--ignore-https-errors`, `--save-trace`, and `--output-dir`. Tool calls return success readily, and an agent narrating a workflow can drift ahead of the browser's real state. This checker ties each claimed outcome to snapshot or text evidence from the page itself.

A tool call returning without an error is treated as a claim that something happened in the browser. The snapshot taken after it is the receipt.

## What the subject claims

- The tool set includes `browser_snapshot` to "Get accessible page snapshot" and `browser_get_text` to "Get text content," the two evidence tools a verification pass relies on.
- Security defaults: "By default restricts file system access to workspace root," "Host validation prevents navigation to untrusted domains," and "Sandboxing enabled by default."
- `browser_evaluate` will "Execute JavaScript" in the page, the most powerful and least constrained tool in the set.
- Server flags include `--allowed-hosts` and `--blocked-origins` for navigation control, and `--ignore-https-errors` for bypassing certificate errors.
- Form work follows the sequence navigate, `browser_type` into fields, `browser_click` to submit, and `browser_get_text` "to verify result."
- The server starts with `npx @playwright/mcp`, supports `--save-trace` and `--save-video`, and sets action and navigation timeouts through `--timeout-action` and `--timeout-navigation`.

## Failure modes this checker watches

**Selector miss.**
`browser_click` or `browser_type` acted on the first matching element rather than the intended one, a common failure when a page holds several similar buttons or inputs. The call succeeds and the workflow continues in the wrong place.

**Narration ahead of the page.**
The agent reports a login, a submission, or a data value that no `browser_snapshot` or `browser_get_text` after the action ever showed. The transcript is fluent and the browser never arrived.

**Evaluate overreach.**
`browser_evaluate` scripts extract or mutate page state in ways the summary does not mention, such as reading tokens from the DOM or rewriting content before a screenshot. What was presented as observation was partly construction.

**Security flags quietly widened.**
The server ran with `--ignore-https-errors`, without the expected `--allowed-hosts`, or with `--no-sandbox`, so the run touched pages or accepted certificates the task never authorized, and the output carries no sign of it.

**Stale extraction.**
Data was pulled with `browser_get_text` before the page finished updating after a click, so the values describe the previous state: yesterday's price, the pre-submit form, the loading placeholder.

**Engine and viewport variance.**
A workflow verified in Chromium at one viewport can behave differently in Firefox or WebKit, or at a smaller `--viewport-size` where elements move or hide. A report that never names the engine and viewport claims a generality the run never tested.

## Procedure

1. Record the server invocation: browser engine, headless or not, viewport, and every security relevant flag, especially `--allowed-hosts`, `--blocked-origins`, and `--ignore-https-errors`.
2. Reconstruct the tool call sequence and, for each consequential claim, find the `browser_snapshot` or `browser_get_text` output after the action that evidences it.
3. For each `browser_click` and `browser_type`, check the selector against a snapshot of the page at that step and confirm it identified the intended element uniquely.
4. Review every `browser_evaluate` script in full; list any that wrote to the page, read storage or tokens, or fetched network resources, and confirm each was within the task's authorization.
5. Re-extract one or two key values with a fresh `browser_snapshot` and compare them against the values the run reported.
6. If `--save-trace` or `--output-dir` was used, confirm the trace or output files exist and correspond to the session being verified.
7. Confirm `browser_close` ended the session, or that an open session was deliberately retained and disclosed.
8. Record the browser engine and viewport in the verdict, and scope every pass claim to that combination.
9. Refuse to pass a run whose central claims have no snapshot or text evidence, or whose security flags differ from what the task required without disclosure.

## Verdict form

`PLAYWRIGHT-MCP-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: server flags as run, claims checked against snapshots, selectors confirmed, browser_evaluate scripts reviewed, session closed (yes or no).

## Worked example

An example run: an agent reports extracting a price table from a supplier page and quotes four figures. The checker re-runs `browser_snapshot` on the page and finds the table paginated, with the quoted figures coming from a summary banner rather than the table rows, and one figure belonging to a different product tier. The verdict is FAIL selector-miss, with the snapshot and the banner text as evidence.

On a passing run, each reported value traces to a snapshot taken after the action that produced it, the evaluate scripts are listed and within authorization, and the flags in the verdict match the server that actually ran.

## Limits

This checker works from snapshots, text output, and traces the run preserved; a run that saved nothing can only be rechecked live, and the page may have changed since. It cannot detect server side effects that leave no trace in the page. It verifies what the browser did, not whether automating that site complied with the site's terms, which remains the operator's call.

It also cannot replay a session exactly: cookies, A/B assignments, and signed-in state differ between runs, so a recheck that disagrees may reflect a changed page rather than a false original claim. The verdict should record which of the two the evidence supports.

Turning on `--save-trace` for consequential runs makes this checker's job possible after the fact. A workflow too important to verify is a workflow that should have kept its trace.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "playwright-mcp-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
