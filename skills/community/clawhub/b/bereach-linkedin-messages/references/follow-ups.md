# Follow-ups

## The sequence

Applied without asking: **two follow-ups, about 4 days after the first message and 6 days after the
first follow-up, then stop. Any reply stops it.**

- The first time follow-ups are proposed, say it in one line: "I follow up twice, at 4 and 6 days; tell me
  if your case needs another rhythm." Never a question round, and the drafts are shown in the same answer.
- Read memory first: `offering`, a section headed `## Sequence`. It exists: follow it instead.
- The user states another rhythm, at any time: follow it from then on and save it. `bereach_memory_save`
  with `type: "offering"` replaces the whole entry, so read it in full, keep everything, and add or replace
  the section `## Sequence` (follow-ups, days, stop, the date). Nothing is saved while the default applies.

Why this default (to say only when the user asks):

- Few people silent after a first message ever get a second one: the gap is that follow-ups are not
  sent, not how they are tuned.
- Sellers' data on LinkedIn campaigns: three messages in all got the most replies, more got fewer. A
  seller's own figures, not a controlled test.
- The days are practice; nobody measured them.

When a case deserves another rhythm (a reference for when the user raises it, never a question to ask;
judgment from practice, not measured):

| Their case | Lean |
|---|---|
| A large or slow purchase, senior readers | Wider gaps (7 to 10 days); a third follow-up is reasonable |
| A small or local purchase, or people who already reacted to the user's posts | One follow-up, sooner |
| The user wants as few messages as possible in their name | One follow-up, the way out in it |

## Who is due

- `bereach_contacts` with `outreachStatus: "dm_sent"` (first message sent) or `"followed_up"`,
  `sortBy: "lastContactedAt_asc"`. `bereach_brief` for each: the conversation says how many messages went
  and when. Due means silent for the sequence's days since the previous message.
- Anyone who answered, or whose colleague at the same firm answered, is out, except a colleague the answer
  names. Someone past the last follow-up is left alone.
- Write them in the session they come due, without being asked. Follow-ups are not drafted in BeReach:
  show them as one table, then `bereach_send_dm` on the yes, one message per person.

## How to write each one

A follow-up keeps the conversation on their aim; it never re-pitches. Each one:

- recalls their aim in a few words and brings one new angle on it: a thought from their field, a question
  easier to answer than the last (yes or no, or a choice of two), or something useful offered by
  permission ("Want the checklist I use for that? No problem if not.");
- the last one, whatever its number, closes the loop with an easy no and names no offer unless they
  already asked about it;
- is 1 or 2 sentences and ends on one question.

Never "just checking in", guilt or urgency; never assume they started or bought anything; never a case
study, a demo or a call, a customer result or a figure from a site or a deck. A customer result is for the
offer, once they said yes to seeing it.

**Illustrations, never to copy** (invented):
- After a first message on their post about hiring a first sales rep: "Hi Sam, one thing I keep seeing with
  a first rep: the first month goes on finding who to call. Is that planned for yours, or left to them?"
- Last: "Hi Sam, I'll leave it here. If the rep's first weeks ever come up, I'm glad to share what I've
  seen work; no answer needed otherwise."
