# Fix pack: what to build after the audit

Each finding in the report maps to one fix. Build the fix that matches the
finding, in the order the report lists them.

## Fix 1: after-hours cover

**Finding:** a large share of leads arrive outside business hours, and their
median wait is measured in hours, not minutes.

**Build:** an after-hours acknowledgement plus AI reception.

- Every channel (form, inbox, missed call) gets an instant acknowledgement
  the moment a lead arrives, at any hour: "Thanks, we have it. We will call
  you tomorrow at [time]." No lead waits overnight wondering if the message
  arrived.
- An AI receptionist takes the call or message after hours, confirms the
  need, books the first available slot, and writes it into the same queue the
  team works in the morning.
- The morning queue is sorted oldest first, so last night's leads are
  handled before today's walk-ins.

**Measure:** after-hours median wait in the next audit. It should fall to the
same range as in-hours waits.

## Fix 2: named owner plus reassignment

**Finding:** too many leads never get a first reply at all.

**Build:** one named owner per lead, with automatic reassignment on timeout.

- The moment a lead arrives, one person owns it. A shared inbox with no
  owner is how leads go quiet.
- If the owner has not replied within the SLA (default 60 minutes), the lead
  moves to the next owner automatically, and the first owner gets a nudge.
- The never-answered list from the audit becomes the daily stand-up list
  until it is empty.

**Measure:** never-answered share in the next audit. Under 10% is the first
milestone; under 5% is the standard to hold.

## Fix 3: live queue with a 15-minute nudge

**Finding:** the in-hours median is slow, even though staff are at work.

**Build:** a live queue, oldest first, with a nudge.

- One screen shows unanswered leads sorted by waiting time, with the
  waiting time in large type.
- A nudge fires 15 minutes after a lead arrives unclaimed. Not an email that
  can wait: a message in the tool the team already watches.
- The owner replies from the queue, so the reply time is recorded in the
  same place the audit reads it from.

**Measure:** in-hours median business minutes in the next audit. The goal is
5 minutes; the hard limit is 60.

## Fix 4: three-touch follow-up

**Finding:** most answered leads got one touch and nothing after.

**Build:** a 3-touch sequence that stops the moment a lead replies.

- Touch 1: day 1, the answer to the question they asked.
- Touch 2: day 3, one useful detail (a time slot, a price range, a photo).
- Touch 3: day 7, a short close: "Shall I hold the slot, or close this?"
- Every touch stops automatically on any reply, booking or "not interested".
  Never chase a lead that said no.

**Measure:** one-and-done share in the next audit, and won rate by band
once the `won` column is filled in.

## n8n webhook sketch (for the freelancer)

The audit itself needs no live connection, but the fixes are easier with one.
A minimal n8n flow:

1. Webhook receives the new lead (form, inbox or call log).
2. An IF node checks business hours (a simple time-range check, or a
   calendar lookup for holidays).
3. Inside hours: assign the owner (round robin or by source), send the
   acknowledgement, and start a 15-minute Wait node that reassigns on
   timeout.
4. Outside hours: send the after-hours acknowledgement and book the lead
   into the morning queue.
5. Every reply writes `first_response_at` back to the sheet or CRM, so the
   next audit reads real data.

The CLI also accepts `--json`, so a weekly n8n schedule can run the audit
and post the verdict to a chat channel without a human in the loop.

## What not to build

- Do not build a faster auto-reply and call the job done. Speed without a
  useful answer scores well in this audit and fails the customer.
- Do not build follow-up that cannot stop. A lead that said no and keeps
  getting messages is a complaint waiting to happen.
- Do not hide a slow owner behind a team average. The per-owner table exists
  so the conversation stays specific.
