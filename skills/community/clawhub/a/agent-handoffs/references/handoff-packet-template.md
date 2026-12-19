# Handoff packet template

Copy, fill and send. Keep it to what this task needs. Delete a section only when it does not apply.

## The packet

```markdown
# Handoff: <short task title>

## From and to
- From: <sending agent or person>
- To: <receiving agent or person>
- Written: <timestamp with timezone>
- Visibility: <who may see this packet>

## Goal in the owner's words
> <quote the owner's request word for word>
> <quote any later corrections>

## Why, and what done looks like
<One or two sentences on the purpose. Then the acceptance list, one line per outcome,
each with how it will be proved.>

## Current state (observed for this handoff)
- <fact> (seen in <system> at <time>)
- <fact> (assumed, not checked: <why>)

## Done so far, with evidence
- <item>: <link / path / record / command and output>

## Left to do, in order
1. <first step>
2. <next step>

## Decisions already made
- <decision>. Reason: <why>. Reversible: <yes / no / unknown>

## Open questions
- <question>. Who can answer: <sender / owner / a named role>

## Where things live
- <file, record, link or dashboard>: <what it is, may the receiver change it>

## Access needed (by capability, never the secret)
- <e.g. "can edit the shop's product records", "read access to the shared order records">
- How to get it: <the shared store entry name or the person who grants it>

## Limits
- Don't touch: <...>
- Needs the owner's approval: <...>

## Recurring jobs
- <job>: <schedule, what it does, where it runs now, who owns it after the move>
```

## The receiver's reply

```text
Read the handoff.

Questions for the sender
1. ...
2. ...

Checked from my side
- <claim>: confirmed / differs (see gap below)

Questions only the owner can answer
1. ...

Ownership
- I now own: ...
- Stays with the sender: ...
- Stays with the owner: ...
- Known limits: ...

First step: ...
```

## Gap report

```text
Gap found
- Packet says: <claim>
- I see: <what you found, and where>
- Impact: <what breaks if ignored>
- Proposed fix: <recreate here / adapt / leave with sender / ask owner>
```

## Relay message for a non-technical person

Write it so they can paste it unchanged and know what to send back.

```text
Could you paste the message below to <name> on <channel>?

---
<two to four short plain sentences: what is needed, by when, and what to reply>
---

When they answer, just forward me their reply.
```

## Privacy check before sending

- No secret values, tokens or passwords. Access is described by capability and where to get it.
- No memory exports, session logs or transcripts.
- No details from other clients, other tasks or the owner's private matters.
- Any quote is the single sentence that matters, not the surrounding conversation.
