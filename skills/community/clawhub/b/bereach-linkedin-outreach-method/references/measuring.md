# Reading the numbers

## What to read

`bereach_status`, `connections.trend`, every account together:

| Field | Meaning |
|---|---|
| `weeks[]`, `days[]` | 6 weeks and 14 days, oldest first |
| `counting` | true: the period is younger than 7 days, never compare it |
| `invitations.sent / won / rate` | sent in the period, accepted within 7 days |
| `firstMessages.sent / won / rate` | first messages sent, answered within 7 days |

`rate` is absent under 10 sent: give the counts, never a percent. Every period is read at the same age (7
days), so the newest week never looks worst by accident.

Three figures, one line each:

1. Accepted people written to: `bereach_contacts` with `outreachStatus: "connected"` should read 0.
2. Accepted of invited.
3. Replied of written to. A reply is any answer, so read the words: a question, a yes or a
   request is interest; a thanks or "not now" is an answer, not interest.

Per group: `bereach_contacts` with `tag`, `limit: 100`, follow `nextPage`, and count `outreachStatus`
yourself. Accepted is connected, dm_sent, followed_up, replied, in_conversation, meeting_booked or
not_interested. Answered is the last four.

## Comparing two versions (optional, only when the user asks)

- Both versions are good messages and one thing differs (the offer, or who is written to). Never a message
  against no message, never a fact against no fact.
- Every accepted person still gets a message the same day. A comparison holds nobody back.
- Shuffle the list, alternate people between the two and tag them: `tags: { add: ["arm:a"] }` and
  `arm:b`. Fix the size before starting and read once: stopping at the first good-looking gap makes false
  wins common (Evan Miller).
- Size (Evan Miller's rule: people per version = 16 x p x (1 - p) / gap squared): seeing 10% become 20%
  takes about 200 first messages per version; 10% to 15%, about 700. Under that, say which is ahead and
  that it is not proven. A change of wording is not worth testing: it needs thousands.
- The user's past messages were never split at random: a hint, never proof.
