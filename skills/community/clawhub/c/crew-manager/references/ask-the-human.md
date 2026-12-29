# Asking the human (ask once, make it answerable at a glance)

Use plain text, no tables. One message. Only things only the human can decide: money, accounts, legal, public statements.

```
WHAT I NEED
<one sentence: what is blocked and by when>

QUESTIONS
1. <question>? My pick: <your recommendation and the one-line reason>
2. <question>? My pick: <...>

HOW TO ANSWER
Reply "ok" to accept all my picks, or give the numbers you want changed (e.g. "2: B").

THEN
<what happens as soon as they answer; what happens at the deadline if they do not>
```

Rules:
- Check the ledger and earlier messages first. Never re-ask what was already answered.
- Give the task a deadline (`crew.py wait T3 --on "owner" --reason "..." --deadline +2d`). Park it; it is not in progress.
- Ask on the day the answer is needed, with the deadline in the ask.
- No internal notes, task jargon or progress chatter in the message. Progress goes in your normal report, not in the ask.
- Deadline passed, no answer: `crew.py fail T3 --reason "lapsed: no answer by <date>"`. The fix for lapses is asking earlier, not a different close status.
