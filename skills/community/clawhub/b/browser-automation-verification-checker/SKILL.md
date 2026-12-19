---
name: browser-automation-verification-checker
description: Use when an agent has run Browser Automation (browser-automation by peytoncasper) and its output is about to be trusted: verifies from screenshots and page state that each navigate, act, and extract step did what was claimed, that extracted data matches what the page showed, and that the browser was closed with no unintended submission or purchase left behind. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside browser-automation; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: browser-automation
  subject-publisher: peytoncasper
  subject-version: 1.0.1
---

# Browser Automation Verification Checker

Browser Automation drives a browser through the Stagehand CLI with five commands: `browser navigate <url>`, `browser act "<action>"` for natural language actions, `browser extract "<instruction>"` with an optional schema, `browser observe "<query>"` to discover elements, and `browser screenshot` and `browser close`. It runs either on local Chrome or on remote Browserbase when `BROWSERBASE_API_KEY` and `BROWSERBASE_PROJECT_ID` are present in the .env file, with stealth and proxy support in Browserbase mode. Natural language actions fail quietly: a click lands on the wrong element, a form fills halfway, and the agent reports success. This checker verifies each claimed step against what the page actually showed.

The agent's narration is treated as a claim, and the screenshots and page state are treated as the evidence. Where the two disagree, the page wins.

## What the subject claims

- Environment selection is automatic: "If Browserbase API keys exist" the remote environment is used, otherwise it "Falls back to local Chrome browser," with "No user prompting."
- All commands "work identically in both modes," including `navigate`, `act`, `extract`, `observe`, `screenshot`, and `close`.
- Best practice is to "View screenshots after each command to verify" and to "Close browser when done."
- Browserbase mode adds "Stealth mode" and "Proxy/CAPTCHA" handling that local mode does not have.
- When an action fails, `browser observe` is the documented route to "discover available elements."
- Setup is a one-time gate: `setup.json` carries a `setupComplete` flag, and first use runs `npm install` and `npm link` to create the global `browser` command.

## Failure modes this checker watches

**Phantom click.**
`browser act` reports success while the screenshot shows the page unchanged, or a neighboring element took the click. The workflow proceeds on a state that never happened.

**Extraction from the wrong page.**
A navigation redirected to a login wall, an error page, or a regional variant, and `browser extract` faithfully returns that page's content as if it were the target data.

**Partial form state submitted.**
Fields filled by separate `act` steps leave one field at a default or a dropdown unselected, and the submit goes through carrying values the user never chose. On purchases and bookings this is a real world commitment made from a half read form.

**Mode surprise.**
The run used Browserbase when the user expected local Chrome, or the reverse, because the .env keys were present or absent contrary to assumption. Stealth and proxy behavior differ between modes, so the mode is part of what the output means.

**Session left open.**
`browser close` never ran, leaving a logged in session alive in a remote browser after the task ended.

**Schema-shaped extraction.**
`browser extract` with a supplied JSON schema returns data shaped to fit the schema whether or not the page held it, so fields the page never showed can arrive filled by inference. The output looks more reliable than free-form extraction precisely where it is least reliable.

## Procedure

1. Record which environment the run used, by checking whether the Browserbase keys were present, and state the mode in the verdict.
2. Reconstruct the command sequence: every `navigate`, `act`, `extract`, and `observe`, in order, with the URL each `navigate` actually landed on after redirects.
3. For each consequential `act`, require screenshot evidence from after the step showing the claimed state: the dialog open, the item in the cart, the confirmation visible.
4. Compare every extracted value against the screenshot or a fresh `observe` of the same page; refuse extracted data whose page cannot be identified.
5. Before any submit, purchase, or send step is trusted, re-read the full form state and list every field value that will be committed, flagging defaults the user never set.
6. Confirm `browser close` ran at the end, or that the session was deliberately handed over with the user informed.
7. Where an `act` failed and was retried, confirm the retry used `observe` evidence rather than a repeated guess.
8. Where extraction used a schema, mark every returned field that the screenshot does not visibly support, and treat inferred values as unverified.
9. Refuse to pass a run whose key steps rest on the agent's narration alone, with no screenshot or page state behind them.

## Verdict form

`BROWSER-AUTOMATION-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: environment mode, steps verified with screenshots, extracted values checked, form state before any submit, session closed (yes or no).

## Worked example

An example run: an agent books a meeting room through a web form, reporting each field filled and the booking confirmed. The checker reviews the screenshot after the final `act` and finds the confirmation banner belongs to a different date, because the calendar widget kept its default day when the date action clicked the month arrow instead. The verdict is FAIL partial-form-state, with the screenshot and the defaulted field as evidence, before the user relies on the booking.

On a passing run, every consequential step has a screenshot behind it, the extracted values match the final page state, and the session is closed with the mode of the run stated in the verdict.

## Limits

This checker verifies visible page state and recorded steps. It cannot see server side effects that produce no page change, such as a duplicate submission sent twice by one click. Screenshots show the moment they were taken; a page that changed afterward needs a fresh check. It cannot judge whether the workflow the user asked for was wise, only whether the browser actually did it.

It also cannot verify what a site did with submitted data after the confirmation page, such as a second email, a changed reservation, or a stored payment method. Those need the site's own records, checked separately.

When a run touches money, bookings, or messages to other people, this checker is not optional garnish. It is the step that stands between a plausible narration and a commitment the user has to live with.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "browser-automation-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
