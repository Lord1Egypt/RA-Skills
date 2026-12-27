---
license: MIT-0
name: iron-bird-interview
description: Interview a stakeholder before implementation. Trace needs to their words and keep proposals separate from agreed acceptance criteria.
---

# What decision will this sensor support?

Use on paper or in conversation without plugins. Ask one question at a
time. Start with the last occasion the person needed the device, not a
list of features. Leave unanswered questions open.

## Copy one row per need

- Interview ID, date, revision, speaker, role and decision owner:
- Source ID and exact words (or mark a paraphrase):
- Need in your words, user, setting and consequence of failure:
- Unknowns, conflicting accounts and who can resolve them:
- Proposed check: starting conditions, action, observable result, units,
  threshold and evidence to retain. Who suggested it?
- Status: open, proposed, agreed or rejected. Record the owner's response,
  date and exact criterion revision. Keep earlier versions.

Ask what failure would look like. Which constraints are mandatory? What
would change the user's action? Read back each criterion separately.
A suggestion, silence or agreement about another criterion is not consent.
A changed criterion needs fresh confirmation. Agreement is not a test pass.

## Synthetic field interview F1 · revision 1 · 2026-12-17

Brief B1, field lead and decision owner: “I need a portable temperature
sensor I can carry between plots and read where there's no signal.”

- N1, B1: carry the kit between plots. Ask what else is carried and which
  route to use. Candidate C1 v1: carry the complete kit on the agreed
  route and document any assistance. Route and success rule still open.
- N2, B1: read temperature offline. Ask whether the reading must be fresh.
  Candidate C2 v1: start with no saved samples and networking disabled,
  request a sample and check for a new local reading in °C. Save the
  display and network state. Reply R1, field lead: “I agree to C2 v1.”
- Q3, N2: what decision depends on the reading? What error is tolerable
  over which range, against which reference? The interviewer suggests
  C3 v1, a maximum absolute error of 0.5 °C. The lead has not answered.
  Accuracy is open. Do not use display resolution as evidence of accuracy.

Return C1 and C3 to the lead. Keep C2 as agreed but untested. No
implementation or acceptance decision follows from this interview.

Optional desk check: run node interview.test.mjs here with Node 24.

```json
{
  "brief":"B1",
  "needs":[{"id":"N1","source":"B1"},{"id":"N2","source":"B1"}],
  "criteria":[
    {"id":"C1","revision":1,"need":"N1","status":"open"},
    {"id":"C2","revision":1,"need":"N2","status":"agreed"},
    {"id":"C3","revision":1,"need":"N2","status":"proposed","suggestedErrorC":0.5,"agreedErrorC":null}
  ],
  "agreement":{"source":"R1","id":"C2","revision":1,"owner":"field lead"}
}
```
