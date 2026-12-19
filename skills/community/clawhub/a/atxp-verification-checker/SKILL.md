---
name: atxp-verification-checker
description: Use when an agent has run ATXP (atxp by emilioacc) and its output is about to be trusted: verifies charges against the documented price list, confirms email sends and replies went to the intended recipients, reconciles the account balance before and after paid calls, and confirms which account or agent identity acted. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside atxp; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: atxp
  subject-publisher: emilioacc
  subject-version: 1.0.1
---

# ATXP Verification Checker

ATXP gives an agent paid API tools through the `npx atxp` CLI: web search, image, music, and video generation, X search, a full email account at `{user_id}@atxp.email`, and agent account management, all authenticated through `npx atxp login` and the `$ATXP_CONNECTION` string. Money moves here: email sends cost $0.01 each, claiming a username costs $1.00, and topups create Stripe payment links from $1 to $1,000. Paid actions taken by an autonomous agent need a receipt check, because a wrong recipient or a doubled charge is silent until the balance or the other person reports it. This checker reconciles what was asked, what ran, and what it cost.

Three numbers should agree at the end of any run: the documented price of the commands, the balance movement, and the total the agent reports. Any disagreement among them is the finding.

## What the subject claims

- `npx atxp email send` costs "$0.01/email" and `email reply` "$0.01/reply," while inbox, read, search, delete, and get-attachment are marked "(FREE)."
- `npx atxp email claim-username` costs "$1.00," usernames run 3 to 32 characters starting with a letter, and "One username per account."
- `npx atxp balance` checks the account balance and `npx atxp whoami` shows "account info (ID, type, email, wallet)."
- Topup links default to a $10 suggested amount, and "The payer can adjust the amount at checkout ($1–$1,000)."
- `npx atxp agent register` creates an "orphan agent (no human owner)" with no login required, while `agent create` requires human login.
- Funding runs through `npx atxp fund`, which shows USDC deposit addresses per chain or card funding, and email addresses take the form `{user_id}@atxp.email` until a username is claimed.

## Failure modes this checker watches

**Charge drift.**
A sequence of searches, media generations, and sends costs more than the task justified, or a command believed free was billed. Small per-call prices hide the total until the balance is read.

**Wrong-recipient send.**
An email goes to a mistyped or guessed address, or a reply threads onto the wrong message because the messageId came from a stale inbox listing. The send succeeds; only the recipient is wrong.

**Identity confusion.**
The run acts as the wrong account: the human owner instead of the agent, or one agent instead of another after `npx atxp login --token` switched the connection string. Sends, balances, and ownership then belong to someone else.

**Username claim surprise.**
A claim or change of username costs $1.00 and replaces the old address, so correspondents writing to the previous `{username}@atxp.email` address may be missed if the change was not intended and announced.

**Orphan agent exposure.**
An account made with `agent register` has no human owner, yet gets funded or given tasks as if it were owned and recoverable.

**Attachment handling without inspection.**
`email get-attachment` downloads base64 content from a received message, and an agent that forwards or acts on an attachment it never decoded and inspected can pass along the wrong file, or a file whose contents contradict the summary written about it.

## Procedure

1. Run `npx atxp whoami` before trusting any result and record the account ID, type, and email that actually acted.
2. Read `npx atxp balance` before and after a batch of paid calls; reconcile the difference against the documented prices for each command that ran.
3. For every email send or reply, verify the recipient address and, for replies, the messageId against a fresh `email inbox` or `email search` listing before the send is reported as done.
4. List every paid command in the run with its documented price; flag any command whose price the document does not state, and any total that exceeds the task's expected spend.
5. If a username was claimed or released, confirm the change was intended, note the $1.00 charge, and record the address that now receives mail.
6. For any topup link created, record the suggested amount and confirm the link was the one the user approved, since the payer can adjust the amount at checkout.
7. For any agent created, record whether it was made by `agent create` under a human login or by `agent register` as an orphan, and refuse to describe an orphan as owned.
8. For any media generation (image, music, video, or X search), record the command and its output artifact so a claimed deliverable can be matched to the call that produced it.
9. Refuse to pass a run whose acting identity cannot be established, or whose balance change cannot be reconciled with the commands run.

## Verdict form

`ATXP-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: acting account (whoami), balance before and after, paid commands with documented prices, recipients verified, agent accounts created and their ownership class.

## Worked example

An example run: an agent sends a support email and two follow-ups, then reports a total spend of $0.02. The checker reads the balance and finds a $1.02 drop; the command history shows an `email claim-username` call in the same session that nobody requested. The verdict is FAIL charge-drift, with the balance readings and the unrequested claim as evidence, and the username change is surfaced to the user before mail starts arriving at a new address.

On a passing run, the balance movement equals the documented price of the commands listed, every recipient was verified against a fresh listing, and the acting account in the verdict is the account the user intended.

## Limits

This checker reconciles documented prices against balance movement; it cannot see itemized billing inside ATXP, so a discrepancy can be located but not always attributed to a single call from outside. It verifies recipients as addressed, not whether the address belongs to the person the user meant. It cannot judge whether a generated image, song, or video is good, only that the paid call ran under the right identity and cost what the document says.

It also cannot confirm that a sent email was received, read, or acted on at the other end. Delivery evidence stops at the send; anything beyond it needs the recipient's own confirmation.

Small prices invite loose habits. The discipline this checker enforces is that every paid run, however cheap, closes with an identity, a command list, and a balance that agree.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "atxp-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
