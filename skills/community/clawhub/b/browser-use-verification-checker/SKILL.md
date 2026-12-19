---
name: browser-use-verification-checker
description: Use when an agent has run Browser Use (browser-use by shawnpana) and its output is about to be trusted: verifies that clicks and inputs used indices from a fresh state call, that the browser mode (headless, user Chrome, or cloud) matched the task's login needs, that extracted data came from the page the state showed, and that sessions and tunnels were closed afterward. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside browser-use; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: browser-use
  subject-publisher: shawnpana
  subject-version: 2.0.1
---

# Browser Use Verification Checker

Browser Use drives a persistent browser through the `browser-use` CLI: `open` a URL, read `state` to get clickable elements with indices, act with `click`, `input`, `type`, and `select` by index, extract with `get text`, `get html`, and `eval`, and confirm with `state` or `screenshot`. A background daemon keeps the browser open across commands, and the session can be a headless Chromium, the user's own Chrome via `connect`, or a cloud browser via `cloud connect`. Because the browser persists and indices shift as pages change, a report can describe actions taken on the wrong element, the wrong tab, or a page that had already moved on. This checker verifies the action trail against fresh state before the result counts.

The evidence here is the sequence of `state` snapshots, screenshots, and command outputs the daemon produced. This checker treats that sequence as the record of the run: an action with no snapshot around it is an action that cannot be verified after the fact.

## What the subject claims

- The core workflow is ordered: navigate with `browser-use open <url>`, inspect with `browser-use state`, interact using indices from state, then verify with `browser-use state` or `browser-use screenshot`.
- "Always run `state` first" to get element indices; interactions such as `browser-use click 5` and `browser-use input 3 "text"` are index-based.
- Sessions persist through a daemon with roughly 50ms latency per call, and after `connect` or `cloud connect` "all subsequent commands go to that browser" with no extra flags.
- Recovery from failure is prescribed: "If a command fails, run `browser-use close` first to clear any broken session, then retry."
- Cleanup is explicit: `browser-use close` closes the session and stops the daemon, and `browser-use tunnel stop --all` stops any Cloudflare tunnels started with `browser-use tunnel <port>`.

- The command set includes explicit read-back tools for verification: `browser-use get text <index>`, `browser-use get value <index>`, and `browser-use get attributes <index>`, so an entered value can be read back rather than assumed.

- Configuration is inspectable: `browser-use config list` shows all values, `browser-use doctor` shows config plus diagnostics, and config is stored in `~/.browser-use/config.json`.
- Named sessions isolate parallel work: `--session NAME` gives each subagent workflow its own browser, and `browser-use sessions` lists the active ones.
- The tunnels feature is explicit about its side effect: `browser-use tunnel <port>` exposes a local port at a trycloudflare URL, and `browser-use tunnel list` shows what is currently exposed.

## Failure modes this checker watches

**Stale index action.** Indices come from one `state` snapshot. If the page re-rendered, scrolled, or navigated between `state` and `click`, the same index can point at a different element, so the agent clicks delete instead of save and reports success.

**Wrong browser for the login state.** A task needing the user's authenticated session run in default headless Chromium lands on a login wall, and output scraped from that wall, or from a public version of the page, gets reported as the authenticated result. The reverse, using the user's Chrome for a task that should be isolated, exposes real cookies unnecessarily.

**Extraction from the wrong tab or page.** With `tab new` and `tab switch` in play and the daemon persisting, a `get text` or `eval` can run against a tab other than the one the report describes, mixing data across pages.

**Verify step skipped.** The workflow ends each action cycle with a `state` or `screenshot` confirmation. A run that chains `input` and `click` with `&&` and never re-reads state has no evidence the form submitted, the item was added, or the navigation landed where intended.

**Session and tunnel left open.** An unclosed cloud browser keeps a persistent profile session alive, and a forgotten tunnel keeps a local dev server publicly reachable at its trycloudflare URL. The subject's cleanup commands exist because this residue is a real exposure.

**Coordinate click where an index was required.** The CLI also allows `browser-use click <x> <y>` at pixel coordinates. A coordinate click after a viewport resize or scroll can land on a different element than the same numbers hit earlier, and unlike an index click it carries no element identity to check against `state`.

## Procedure

1. Reconstruct the command trail. Confirm a `state` call precedes the first index-based action and that each later action follows a `state` call taken after the last navigation or page change.
2. Match every `click`, `input`, and `select` index to the element at that index in the corresponding `state` output. An index that does not resolve to the described element is a fail.
3. Identify the browser mode from the trail (`open`, `connect`, `cloud connect`, or `--profile`) and check it against the task: authenticated tasks need the profile or connect route, and the report must name which browser was used.
4. Confirm a verification artifact exists after the final consequential action: a `state` output or a `screenshot` file whose content shows the claimed end state.
5. For extracted data, re-run `browser-use get title` and `browser-use state` on the active tab and confirm the URL and title match the page the data was attributed to.
6. List sessions with `browser-use sessions` and tunnels with `browser-use tunnel list` after the run. Anything still open that the task did not ask to keep is a cleanup fail.
7. If any command in the trail failed, confirm the recovery followed the subject's prescription (`close`, then retry) rather than repeated retries against a broken session.

8. For any coordinate click in the trail, require a screenshot or a fresh `state` immediately before it showing the intended element at those coordinates, and read entered values back with `get value` where the field matters.

9. Check the session name used against the task: parallel or subagent work should run under its own `--session`, not the shared default.
10. Confirm any `--headed` or profile use in the trail was appropriate to the environment, since a visible browser on a shared machine shows the task to anyone watching.
11. Where the run used the cloud API passthrough (`cloud v2`), match the task ID in the report to the polled task record.

## Verdict form

`BROWSER-USE-VERIFY: PASS` or `BROWSER-USE-VERIFY: FAIL <mode> <evidence>` with fields: browser mode, indices matched to state (yes/no), post-action verification artifact, active tab URL confirmed, sessions and tunnels closed (yes/no).

## Worked example

An example run: an agent fills a checkout form, chaining `input 5`, `input 6`, and `click 7`, and reports the order placed. The checker matches indices against the only `state` snapshot and finds index 7 was the newsletter checkbox in that snapshot; the submit button was index 9, and no post-action `state` or screenshot exists. The checker issues FAIL stale-index-action, evidence: click target mismatch and no verification artifact. The run is repeated with a fresh `state` before the click and a screenshot of the confirmation page before the order is reported as placed. The second run's screenshot shows the confirmation state the first run only assumed, and the checker passes it.

A fresh screenshot after the repeated run shows the order confirmation the report describes, with the order reference visible, and the session is closed with `browser-use close` before the verdict is filed.

## Limits

This checker verifies the command trail, index agreement, and end state evidence. It cannot prove what a page showed at a moment no `state` or screenshot captured, cannot judge whether the task itself should have been done in a browser, and cannot see actions taken outside the `browser-use` CLI in the same session. It also cannot verify what happened in a browser driven by other tools in parallel, and it cannot recover the content of a page that changed before any snapshot was taken.

Screenshots capture the rendered page, not the server's state behind it. Where a task changes server data, the strongest verification pairs the screenshot with a read-back of the changed record, which this checker asks for but cannot itself perform inside the target application.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "browser-use-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
