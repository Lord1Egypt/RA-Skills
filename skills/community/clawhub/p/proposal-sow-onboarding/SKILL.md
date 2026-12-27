---
name: proposal-sow-onboarding
description: |
  Turn discovery notes into an insight-led proposal with three
  priced options, a scope-locked SOW with change control, and an
  onboarding checklist, without inventing a single price or fact:
  every price comes from your rates file, every claim carries its
  discovery quote, signed documents lock, and nothing is ever sent.
  Draft only, local only, free. Use when a client conversation
  needs to become a proposal, an SOW, or an onboarding pack.
license: MIT
metadata:
  version: "0.1.0"
---

# Proposal, SOW, and Onboarding

Most freelance proposals fail in two quiet ways: the price is
guessed, and the scope is open ended. The client says yes to a
price that was never grounded, then asks for one more thing, and
one more, and the project grows while the fee stays still. This
skill runs the chain the other way: discovery notes first, then
an insight-led proposal with three priced options, then an SOW
that locks scope with change control, then an onboarding
checklist. Every step is grounded. Every draft stays a draft
until you send it yourself.

Version 0.1.0. Measured in `MEASUREMENTS.md`.

> **NOT LEGAL ADVICE.** This skill drafts business documents
> from templates and your own notes. It is not a lawyer and not
> legal advice. Read every document yourself before you send it.
> For a high-value deal, a regulated industry, or a personal
> guarantee, pay for a real review. See "Lawyer review triggers"
> below.

## Run it

Stdlib Python only. No install, no key, no network call, nothing
billed by the tool itself. Your files never leave your machine.

```text
python3 scripts/sow_check.py check drafts/acme-sow.md
python3 scripts/sow_check.py check drafts/acme-proposal.md --type proposal
python3 scripts/sow_check.py check drafts/change-01.md --type change-order
python3 scripts/sow_check.py check drafts/acme-sow.md --rates rates.md --json
python3 scripts/draft_guard.py < hook-input.json
```

Exit codes for `sow_check.py`: 0 = clean, 1 = findings,
2 = usage error.

## Setup first (once, 10 minutes)

Three files. Everything else reads from them. Copy the
templates, fill in your real numbers, and keep them outside any
public repo.

1. `rates.md` (from `templates/rates-file.md`): every rate you
   charge, every package floor, every currency you accept. No
   rates file means the skill stops and asks. It never guesses
   a price.
2. `profile.md` (from `templates/profile-file.md`): your name,
   services, what you do not do, payment methods, notice period.
3. `clients/` folder: one folder per client, one log file per
   client (from `templates/client-log.md`). The log is the single
   source of truth: discovery notes, proposal versions, SOW
   versions, signatures, change log, invoices, follow-ups.

Verify the setup with the checker on an empty draft before the
first real client. See "Verify the guard" below.

## The chain

### 1. Discovery notes

Write the notes before you draft anything. The notes are the
evidence file for the whole chain. Each note carries the date,
who said it, and the client's own words in quotes. The proposal
may only claim what the notes support. Anything the notes do
not support becomes an open question for the client, not an
assertion in the proposal.

Minimum notes: the problem in the client's words, what it costs
them now, what done looks like, who decides, the budget signal
if given, the deadline, and what they tried before.

### 2. Proposal (insight-led, three options)

Structure, in order:

1. The problem, in the client's own words, with a quote.
2. The insight: what the notes show that the client has not
   named yet. Mark it as your reading, not their words.
3. The recommended approach, in plain language.
4. Three priced options. Build the middle option first: it
   solves the whole problem the typical client describes.
   Starter is a smaller scope that still produces a finished,
   useful result, never the same work done worse. Premium is
   the middle option plus more deliverables, faster delivery,
   a strategy session, a longer support period, or priority
   scheduling. The levers between tiers are things the client
   can count: quantity, revision rounds, delivery speed,
   support length. Name packages for the result, not Bronze,
   Silver, Gold. Say in one line that the middle option is
   the recommendation.
5. Open questions: anything the notes do not answer.
6. Next step: one action, one date.

Pricing rules, no exceptions:

- Every price comes from `rates.md`. If a price cannot be
  traced to the rates file, the draft carries a `CONFIRM`
  marker, the math is shown, and the checker reports it as
  unconfirmed. Unconfirmed prices never ship as final.
- If only a floor is set, suggest a price, show the math,
  mark it `CONFIRM`. Never present a suggested price as a
  quoted price.
- Example figures from research (Pact hourly ranges, Dubsado
  prices) are examples only. They are never your rate. The
  skill never quotes them as yours.

### 3. SOW (scope-locked)

Pick the format first with the chooser:

| Situation | Format |
|---|---|
| One project, under $2,000, known client | One-page agreement |
| One project, $2,000 to $25,000 | Project contract, 4 to 6 pages |
| Ongoing client, several projects, or over $25,000 | MSA, 8 to 12 pages, plus one SOW per project |

Every SOW carries: background, objectives, scope, explicit
exclusions, deliverables with acceptance checks, timeline,
client responsibilities with dates, assumptions, change
control, fees with payment milestones, and the seven clauses
from `references/clause-library.md`. The exclusions list is
not decoration: any work not listed is excluded, and
out-of-scope requests go through change control or are billed
at the stated hourly rate on written approval.

Clause notes: every clause ships with a plain-language note
saying what it protects against and what happens without it.
The notes stay in your working copy. The client copy carries
the clauses; the notes are yours.

Revision policy, enforced, not suggested: two rounds per
deliverable, one consolidated written feedback list per round.
Changes inside the original scope are revisions (included,
capped). Corrections to errors or defects are not revisions
(no charge). Changes that expand scope are Change Orders
(priced, written approval before work starts). The skill
refuses to start Change Order work before written approval.

Client dependency shift: input dates are named in the SOW. If
the client delays feedback or assets by more than five
business days, the delivery date shifts by the same span, and
the skill states the new date. Delays are never absorbed
silently.

Deemed acceptance: deliverables are deemed accepted ten
business days after delivery unless the client gives written
notice of specific defects. Delivery dates are logged in the
client log, and the skill flags the date when acceptance is
deemed.

### 4. Change control

After signature, every client request is sorted into one of
three categories before any work starts:

- Revision: inside the original scope, inside the cap.
- Error correction: a defect in delivered work, no charge,
  not counted against the cap.
- Change Order: expands scope. Written request, written
  estimate within two business days, written approval, then
  work. The estimate states fee and timeline impact.

The change log lives in the client log and in the SOW file:
date, request, category, estimate, approval status, fee and
timeline impact. The SOW is never silently edited. Changes
append to the log and produce a new version number. A signed
document is never edited in place; the change-order flow
creates the new version.

### 5. Onboarding checklist and client log

When the SOW is signed, write the onboarding checklist from
`templates/onboarding-checklist.md`: access and credentials
needed, assets due with dates, communication channel and
cadence, first milestone and its acceptance check, invoice
schedule, and the change-request route. Log every touch in
the client log. The weekly review reads the log, never memory:
overdue invoices, unsigned proposals past their follow-up
date, open change requests.

## The rules that keep it honest

1. **No rates file, no price.** The skill stops and asks, or
   suggests with math shown and a `CONFIRM` marker.
2. **A quote behind every claim.** Every sentence about the
   client's situation in a proposal traces to a discovery
   note. Untraceable claims become open questions.
3. **Draft only, always.** The skill never sends, replies to,
   forwards, posts, or pays anything. You send by hand.
4. **Signed documents lock.** A file marked `STATUS: SIGNED`
   is never edited. Changes go through the change-order flow
   and create a new version. The hook in `scripts/` enforces
   this where hooks run.
5. **No silent edits.** The SOW version number moves on every
   change, and the change log records it.
6. **The log is the truth.** Status, dates, and money come
   from the client log files, never from memory.
7. **US defaults are labelled as such.** Work-for-hire rules,
   the 1.5 percent per month late fee, and the dollar
   thresholds in the chooser are US defaults. They do not
   apply everywhere. State the governing law as a blank the
   user fills in.
8. **Not legal advice, stated every time.** The disclaimer
   appears in the SKILL.md, every template, and every report
   the checker prints.

## Red-flag detector (client-drafted contracts)

When a client sends their own paper, scan it against
`references/clause-library.md` before you sign. Flag, with a
verbatim quote and the clause reference for each flag:

- Unlimited scope phrases ("additional related work as
  reasonably required" and equivalents).
- IP that transfers on delivery instead of on full payment.
- Missing revision caps.
- Missing termination payment for work performed.
- Work-for-hire language for work the nine statutory
  categories do not cover (software, websites, branding,
  illustration: assignment is the mechanism, not work
  for hire).
- One-sided change terms, one-sided termination owing
  nothing, uncapped indemnity, over-broad non-compete.

A flag is a question to raise, not a verdict. The skill
never tells you to sign or walk away.

## AI-output module (optional)

For AI-assisted work, add the module from
`references/clause-library.md`: the client owns final
approved deliverables on full payment; you keep general
prompts and workflows; neither party warrants that AI output
is free of third-party IP claims, given legal uncertainty
around training data; regenerating output with materially
different prompts, instructions, or source content counts as
a Change Request, not a revision. State the no-warranty
point plainly. Never soften it to sound more authoritative.

## Lawyer review triggers

Stop and get a lawyer when any of these is true: the contract
value is above $25,000; the industry is regulated
(healthcare, financial services, government work); the deal
includes a personal guarantee; the client asks you to waive
the IP-on-payment condition. The skill names the trigger and
stops drafting the affected clause. It never weakens the
disclaimer.

## Verify the guard

The hook in `scripts/draft_guard.py` is a safeguard against
mistakes, not a security boundary. Hooks can be disabled
outside the agent, a hook that times out lets the call
through, and commands hidden inside scripts the agent runs
can dodge it. Install it only as one layer, with the rules
above as the real control.

```text
cp scripts/draft_guard.py ~/.claude-code-hooks/draft_guard.py
```

Add the PreToolUse entry from `hooks/settings-fragment.json`
to your settings file, then prove it works before the first
real draft:

```text
echo '{"tool_name":"Bash","tool_input":{"command":"sendmail -t < draft.txt"}}' \
  | python3 scripts/draft_guard.py; echo "exit=$?"
```

Expected: exit 2, send denied. Then confirm a normal write
still passes. If the hook never fires in your setup, the
draft-only rules in this file still apply; the hook is a
second layer, not the rule itself.

## Known limits

- Templates are starting points. Clause wording is drawn
  from public templates (Pact, Worksuite, FreelanceSpark,
  Armiqo) and is not a substitute for review.
- The checker verifies structure, placeholders, and markers.
  It cannot verify that a price is fair, a scope is complete,
  or a claim is true. Those are your judgment calls.
- Pricing figures quoted in research notes are third-party
  figures as cited. Re-check vendor pricing at build time if
  you quote it anywhere; this skill quotes no vendor prices
  in client documents.
- The hook covers the common send paths only. New senders
  appear constantly. Treat every send as your own action.

See `review-notes.md` for the full list and the review round
log.
