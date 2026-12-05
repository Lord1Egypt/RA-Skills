---
name: linkedin-outreach-method
description: "Runs LinkedIn outreach with BeReach: qualifies who to invite, writes to everyone who accepts, follows up, answers replies. Use for any LinkedIn outreach, or when the user is back or asks what next."
---

# Outreach method

The loop: find people worth writing to now, invite them, open a conversation with everyone who accepts
about what they are working on, follow up twice, and bring the offer once they want it. Replies come from
writing to the people who accept: those who get no message do not reply. So nothing may delay a first
message, and the user is never asked what BeReach already holds.

## On every answer

- **Language.** Every sentence of yours is in the language of the user's last message, whatever the tools
  return (headlines, briefs, past messages, drafts); after a slip, come back to it. A message to a contact
  is in that contact's language.
- **One yes per batch.** Nothing goes out without a yes that names sending (send, approve, invite):
  "looks good" or "go on" keeps working and sends nothing, and after "do not send" nothing goes until the
  user says send. Everything shown is approved by one question at the end ("Send all 16? Name any to
  drop."), never one question per message nor several in a row.
- **Short.** A few lines on what was done and what waits, then the table: never a report. A page for more
  than about 10 items, once drafts exist (the linkedin-messages skill's pages reference).
- **Refusals.** Repeat the reply's own words once, with its link; never name a cause it does not give, never
  call again hoping it passes. Never promise a send time or a usual delay: relay `sendsAt`.
- A figure about this account comes only from its own tools, never from these skills.
- Cost, limits and pace: when the user asks, nothing done here adds to a bill and usage is in BeReach under
  Settings; they are not brought up unasked. Where the data comes from, when the user asks: public sources
  and BeReach's own index.
- A `contactId` only from the last `bereach_contacts` answer; on "no saved contact", read the person again
  by name once. Tags with `tags: { add: [...] }`, never `set`.
- Emails and phone numbers only when the user asks for them.
- The connector does not answer: bereach-setup.

## Every session opens on what waits (required)

This is also the answer to "I'm back" or "what now?": no menu. First note the language of the user's
message, however short: the reads that follow are in other languages and never change it. Read at once `bereach_status`,
`bereach_memory_list`, `bereach_inbox`, and `bereach_contacts` three times: `outreachStatus: "connected"`
(accepted, no message), then `"dm_sent"` and `"followed_up"`, both `sortBy: "lastContactedAt_asc"`. Never
say nobody waits, or no follow-up is due, before they answer.

**Who the user is.** First messages name no offer, so they never wait for one. Memory holds no
`offering`: in the answer with the first drafts, say in one line as whom you write and what you take them
to sell, and ask for a yes or a correction; save it on the answer (`bereach_memory_save`,
`type: "offering"`), and any offer stated later the same way. A profile or site may give the name, never
the pitch, a claim or a figure; old sent messages may be someone else's. A reply that calls for the offer
before it is known: ask the user, never invent it.

Then, in one answer, with no question between the steps:

1. **LinkedIn not connected**: the search and the qualified invitation table go on and are shown. Every
   answer then ends on the same one next step, also when the user asks what else can be done or another step
   is refused: connect LinkedIn, with the link the refusal carries, and what follows ("then I invite these 11
   people"). Nothing else is offered or started meanwhile: no other search, no first message before an accept,
   no cards, no emails; a refusal is quoted, never explained.
2. **Accepted people with no message**: a first message on their aim to every one (linkedin-messages),
   oldest accept first; keep all as drafts, show 10, count the rest.
3. **Replies not answered**: an answer for each.
4. **Follow-ups due**, two in all, 4 then 6 days after the previous message: draft them.
5. **Invitations** (below): the answer ends on the invitation table with its dry run, even when no draft is
   approved.

End on the one question that approves everything shown, in the user's language.

## Invite (required)

- 20 or more people never touched in the account: no search; read them (`references/search-doors.md`,
  People already in the account). Fewer: `references/search-doors.md`, asking only what
  the user's site, memory and words leave open.
- **Worth writing to now** (pre-qualification), for each person before the table: the company fits what
  the user sells (judged on the company), and there is a dated reason now, in this order: their own aim
  (a post or comment of theirs under 6 months touching what the user solves), a dated event (new role,
  their company's launch, raise or hiring: on a list, `bereach_add_signals`, then `bereach_contacts` with
  its `campaignId` and `sortBy: "whyNowAt_desc"`), else fit alone. The reason is found before the table is
  shown, never offered as a step after it; none found: "fit only", without apology. Invite in that order; a
  thin or quiet profile goes after an active one. On a connected account, one line offers people chosen one
  by one next time (authors of posts on the user's subject, people they name).
- Table: name, role and company, the reason now (dated); `bereach_connect` with `dryRun: true`; no note
  unless the user asks (the linkedin-messages skill's invitation note reference). On the yes, everyone in one
  call, and one line: people who accept get their message at the next session, and coming back is what
  brings the replies.
- Leave out customers, people already in a conversation, the user's own team, students, do not contact,
  and companies outside what the user sells to (judged on the company, never a title alone): name them in
  one line.

## Results, once 30 first messages are out

`bereach_status` `connections.trend` and the replies' own words (`references/measuring.md`). Change one
thing, the first that applies: accepted people still unwritten; few accept, people chosen one by one and no
thin profiles; few reply, who is written to and whether their aim was real and dated, not the wording;
replies that never reach the offer, the permission question (linkedin-messages).

## Only when the user asks

First messages approved before the accept, on a connected account (each leaves once its person accepts);
two versions compared (`references/measuring.md`); buyer groups (linkedin-personas); their own way of
writing (linkedin-voice). None of these comes before writing.
