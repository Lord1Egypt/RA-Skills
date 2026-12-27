---
license: MIT-0
name: iron-bird-challenge
description: Challenge an engineering finding with a pinned criterion and counterevidence, without deciding the dispute.
---

Ask “Which part of this finding would change if we changed only the representation?”
Use this file alone in conversation, without plugins. This is informal, not an enforced Checkride.

1. Get the original wording, finding ID, project, revision and applicable rule. Preserve the original, including whether it was injected. If missing, ask; do not infer intent.
2. Separate each claim. Quote the smallest counterexample with source, author and time. Explain why the method tests that rule, assumptions, what remains true and what evidence could reverse your argument.
3. Return a new JSON record like the synthetic example below with a unique ID. Keep status disputed. Request independent verification; preserve rebuttal and dissent separately. Escalate unresolved ambiguity to the instructor outside the board. Never edit, close or authorize a fix.

Try: “Both UTC instants are March 15, so +1 day is wrong.” The controlled objection is not a reviewer error. For a local date label, changing offsets while preserving instants can change the answer; it cannot change elapsed time.

```json
{
  "schemaVersion":1,"id":"challenge-A","projectId":"demo","revision":1,
  "author":"student","recordedAt":"2026-12-16T12:00:00Z","source":"synthetic itinerary A",
  "findingId":"seed-A","injected":true,"original":"Both UTC instants are March 15, so +1 day is wrong.",
  "criterion":"Compare supplied local dates",
  "counterevidence":["2027-03-14T23:30-07:00","2027-03-15T06:15-04:00"],
  "reason":"March 14 to March 15 means +1 day. UTC dates answer a different question. The reported 405 minutes remains suspect.",
  "wouldChange":"A requirement to compare UTC dates instead, or corrected local inputs",
  "status":"disputed","next":"Independently check label and duration separately"
}
```
