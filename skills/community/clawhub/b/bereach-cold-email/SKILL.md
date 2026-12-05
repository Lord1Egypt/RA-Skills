---
name: cold-email
description: "Writes cold emails and follow-ups for people in a BeReach list: finds work emails, drafts the user sends from their own mailbox. Use for any cold email or email outreach, not LinkedIn messages."
---

# Cold email

BeReach finds the work email and Claude writes the drafts. The user sends them from their own mailbox or
email tool: nothing here sends or reads an email. `bereach_draft_dm`, `bereach_send_dm` and
`bereach_schedule_drafts` are for LinkedIn messages, never for an email.

The fast path: read the list, find the emails on one yes, show the drafts. The sending questions are asked
once, beside the first drafts, never before them.

## 1. Who (required)

- `bereach_contacts` with the list's `campaignId` and `engaged: false`. Leave out, counted and not listed:
  anyone marked do not contact, anyone tagged `cold-email`, customers.
- What the user sells and to whom: `bereach_memory_list` with `fullContent: true` (`offering`, and
  `playbook` for how they write). Missing: ask the one thing that is missing, not a questionnaire.
- At most 2 people per company and 25 per batch.

## 2. Emails (required, waits for a yes)

- On the user's yes, `bereach_find_emails` with every `contactId` in one call (25 at most).
- Only `verified: true` is sendable. `personalMailbox: true`: show it flagged, the user decides. No email:
  say the row's `reason` in plain words. `excluded`: never write to them.
- A reply that stops part way or refuses: say it once as the reply gives it, with its link, and go on with
  the addresses found.

## 3. The emails (required)

`bereach_brief` for each person first (`contactId`, `campaignId`, no `include`). Then per person:

- **Email 1**, 50 to 90 words: a dated fact about them under 6 months tied to why the user writes (else a
  moment of their work they would recognise); who writes, name and trade in one clause; one yes/no question
  naming an offer from the user's own trade that the reader keeps. No proof, link, image or attachment.
  Subject of 1 to 5 plain words, never a fake "Re:". Its shape comes from what is known about the person,
  one row, the first that fits:

  | What the brief or the row gives | Shape of email 1 |
  |---|---|
  | A dated event under 6 months (`whyNow`) | Trigger, Think, Talk (Josh Braun's 4T): the event, one neutral question, who writes, one yes/no offer |
  | Something they wrote or said | Premise, hook, ask (Becc Holland): their words and what they mean for them, who writes, one yes/no offer |
  | A senior person, unclear who owns the subject | Referral ask (Aaron Ross): two lines, what it is about, are you the right person |
  | A busy executive, an offer about their own case exists | Value offer: the useful thing in place of any meeting |
  | Nothing personal | PAS, gently: the role's problem, what it costs, how it is solved; never a fake fact |

  `references/shapes.md` when a shape is used for the first time in a session: 4T and premise spelled out
  with illustrations, the use-when limits of the others.
- **Follow-up, day 4**, 20 to 40 words, as a reply in the same thread: one new angle or one real customer
  case in the user's words.
- **Last, day 8 to 14**, 15 to 30 words: the offer and a plain way out in one question.
- This default is applied without asking; a rhythm the user states replaces it and is saved in
  `offering` under `## Sequence`. Stop at the first reply, on any channel.
- Nothing invented: no fact, figure, customer or offer the user did not give. The offer exists before the
  send.
- The footer for the recipient's country goes on email 1: `references/legal.md` when the first email to a
  country is drafted (Germany is left out unless the user says otherwise).

Check the batch once before showing it, these six by name, fix what fails, no second pass:

1. **About them**: line one is their situation, not the sender, and recites no title or company blurb.
2. **Nothing invented**: every fact is in the row or the brief, under 6 months; every word about the user,
   a customer or a result is the user's own. Not there: the sentence goes.
3. **No meeting**: no call, slot or demo in email 1; one yes/no question naming the offer.
4. **Plain**: no link, image, attachment or tracking in email 1; subject of 1 to 5 words; within the sizes.
5. **Varied**: no two emails of the batch share their opening words or their shape line for line.
6. **Lawful**: a verified address, the country's footer on email 1, the opt-out line on each follow-up.

Short, about them and an interest ask is what large sending datasets share (sellers' data); nobody has
compared the shapes.

Show the drafts as one table (name, address, subject, body). Beside the first batch, once: the sending
check in `references/deliverability.md` (work mailbox, SPF and DKIM and DMARC, 20 to 50 a day, tracking off).

## 4. Hand over

- The user approves, edits or removes rows, then sends from their mailbox.
- `bereach_contact_update` for everyone handed over: `tags: { add: ["cold-email", "cold-email-YYYY-MM-DD"] }`,
  never `set`.
- Tell them once: found addresses they do not email are deleted; a hard bounce is never retried.

## 5. Replies

- Stop, unsubscribe, not interested: `bereach_contact_update` with `doNotContact: true`, and the user takes
  them out of any running sequence the same day.
- A positive reply the user pastes: `bereach_brief`, then answer what they asked with one next step.
- Results are the user's own counts of replies. Never estimate a rate, never quote an open rate (opens are
  mostly automatic loads), no rate under 10 sent.

## Never

- Send to a guessed or unverified address.
- Write to anyone who asked to stop, on any channel.
- Mention cost unless the user asks.
