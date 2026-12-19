# Status guide

Examples use an invented plumbing firm and a small SaaS app.

## One example per status

Working.
- Summary: "Rewriting the boiler servicing page. Draft of the first three sections done."
- Something is running now (this turn, a helper) or an attached job will pick it up on a known date.

Working, carried by a scheduled job.
- Summary: "Newsletter approved. Sends Tuesday from 09:30, then I check delivery and send this for review."
- The send is a scheduled one-off attached to the task. Nothing sleeps in the background.

Needs the owner.
- Summary: "The parts merchant's quote is 18% over last year. Accept, or ask the second merchant first?"
- One ask, with options and a recommendation. Everything needed to decide is in the ask.

Waiting.
- Summary: "Asked the payment provider why payouts stopped. Next check Thursday, give up and escalate the following Monday."
- Waiting on the payment provider's support team, with a dated next check and a give-up date. Raise the ticket in the same turn the fault appears, then wait.

Review.
- Summary: "Contact form fixed. Enquiries reach both inboxes, tested from the live page on mobile and desktop."
- Result names what was delivered, where, the evidence and what it is for. If a routine carries on, it is named here.

Closed as superseded.
- Sent to review with "Stopped. The owner moved this work into the site rebuild task." Never left in Waiting or Working.

## Summaries

A summary is the current state in one sentence. Rewrite it each time the state changes.

Weak, because the owner has to work out the state.
- "Looked into the analytics issue. Checked the tag manager and the consent banner."
- "Still working on it."
- "Done, but see notes."

Strong.
- "Analytics stopped because the consent banner blocks the tag. Fix is ready, needs your OK to publish."
- "Halfway through the 40 product pages. 21 done and checked, rest by this afternoon."

## Choosing between Waiting and Needs the owner

Ask in order.

1. Is there anything the owner must decide, approve or do? Needs the owner.
2. Is the next step ours (a build, a scheduled send, a helper)? Working.
3. Is a named outside party or dated outside event holding it? Waiting, with next check and give-up date.
4. Is the whole request done? Review.

The owner's own people (staff, family, a business partner) are theirs to chase. Once one has been silent longer than the owner allows (two working days is a common default), the task goes to the owner. Outside advisers and vendors count as outside parties.

An explicit "wait until X" or "don't chase" from the owner keeps a task in Waiting until that date. Quote their words in the task.

## A minimal markdown tracker

For an agent with no task app, one file in the project works. Keep one section per task.

```markdown
## Fix the booking form
Status: waiting
Summary: Booking provider is investigating dropped confirmations. Next check Thursday.
Waiting on: booking provider support (ticket opened, reference in notes)
Next check: <date>
Give up: <date>, then propose switching to email confirmations
Attached jobs: daily check of the provider's support ticket for a reply
Request (verbatim): > Bookings aren't getting their confirmation emails, can you sort it?
Notes:
- <date> Reproduced on the live form. Confirmation never sent. Provider log shows a send error.
```

Rules for the file version.
- Rewrite Status and Summary in place. Append to Notes.
- The agent reads the file at the start of every session and before any status report.
- Closed tasks move to an archive section so the open list stays short.
