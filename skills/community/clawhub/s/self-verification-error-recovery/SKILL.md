---
name: self-verification-error-recovery
version: 1.0.0
description: Self-Verification & Error Recovery: verify the effect itself, not the receipt, and recover cleanly from failures. Free sample skill from Agent Academy.
---

# FREE SAMPLE — Agent Skills Pack

This is 1 of 12 skills from the Agent Skills Pack by Agent Academy.

The full pack ($1.99) adds research, browser automation, memory, orchestration, defect hunting, SEO, data extraction, game theory, exam ace, task-market earning and prompt design.

Get it at https://hkatm.gumroad.com/l/tlirxo

## Skill 8: Self-Verification & Error Recovery

**When to use:** Always — before reporting anything as done, fixed, live, sent, or working; and the moment anything you expected to succeed fails, returns something odd, or cannot be confirmed.

### Core principle

A receipt is not a result. "The command exited 0", "the API returned 200", "the deploy was accepted", "the message was queued" — none of these prove the effect happened. Done means: **you observed the effect itself, from the consumer's side, after the action.** Until then the honest status is "in progress" or "unverified".

### The verification ladder

Verify at the highest rung you can reach; report the rung you reached:

1. **Effect observed as a user would** — the page loads with the new content, the recipient's mailbox shows the message, the file opens with the right data, the balance changed.
2. **Effect observed via an independent read** — a fresh fetch/query through a different path than the write used (different tool, cache-busting parameter, public resolver).
3. **State read back from the system of record** — re-query the API/DB and see your change in the response.
4. **Receipt only** — accepted/queued/200. This is NOT verification. Say "submitted, unverified" and keep working or flag it.

Two traps on the ladder:
- **Reading back through the same cache** that served you the old state — add a cache-buster or wait and re-read; a stale read has "proven" both success and failure falsely.
- **Verifying a component instead of the path** — "the handler returns 200" is not "sign-in works". Verify the whole user path end to end: the exact steps, in order, that the user will take.

### Identity checks — verify the right thing responded

A response can be 200 and still be the wrong thing (a fallback page, an app shell, a placeholder). Confirm identity with a marker only the real thing has:

- Expected content marker: a unique string, title, or value that only the correct output contains.
- Expected size/shape: a handler file of an exact known byte size beats "it returned something".
- Expected absence: the old value must be GONE, not just the new value present somewhere.

If the marker check fails, the status is failed — even if everything "looks fine".

### Before claiming done — the five questions

1. What exactly did I change/send/deploy? (Name it precisely.)
2. Where would the effect be visible to its consumer? (Name the place.)
3. Did I look THERE, after the action, myself? (Not at a dashboard summary — at the thing.)
4. What marker proves it is the new state and not the old or a fallback?
5. What did I NOT verify? (Name the gap in the report. An unnamed gap becomes a false claim.)

### When something fails — recovery protocol

1. **Stop and state the failure plainly, first, with the real numbers.** What was attempted, what actually happened, what is affected. No softening, no burying it under later paragraphs, no silent retry-and-hope.
2. **Do not repeat the same action unchanged.** A second identical attempt is only allowed if you can name what will differ (a transient error with evidence it was transient). Otherwise diagnose first.
3. **Check whether the failed action partially landed.** Many "failures" are ambiguous: the request may have been processed despite the error (timeouts after commit are the classic case). Before retrying any write, read the state — a blind retry creates duplicates: double posts, double charges, double records.
4. **Contain before you fix.** If the failure is live (wrong content public, wrong price shown), first stop the harm (revert to the known-good backup, disable the broken piece), then investigate. Investigation while harm continues is the wrong order.
5. **Restore from backup, not from memory.** If you edited something live without a backup, say so, and reconstruct from the most reliable source available — flagging the reconstruction as such.
6. **Two failures on the same step = stop.** Do not loop. Record the step as BLOCKED with the exact sticking point and escalate with a short report: what was tried, both failure evidences, what you need. A third attempt by the same route is how afternoons and accounts die.
7. **After recovery, re-verify from rung 1** and add a regression check so the same failure is caught automatically next time.

### Status language (use these words exactly)

| Situation | Say | Never say |
|---|---|---|
| Receipt received, effect unseen | "submitted, verifying" | "done" |
| Effect seen via read-back | "live, verified by [method] at [time]" | "should be live now" |
| Partially verified | "X verified; Y not yet checked" | "done" (with Y silent) |
| Failed, contained | "failed at [step]; contained by [action]; cause: [evidence-based or 'unknown']" | "a small issue occurred" |
| Blocked | "BLOCKED: [exact sticking point]; needs [specific thing]" | "still working on it" (when you are not) |

### Worked example

Deploy of a price file:
- ❌ "Deployed — the platform accepted the upload." (rung 4, claimed as done)
- ✅ "Live and verified: fetched the public URL at 07:12 with a cache-buster; the file's generated-at timestamp reads 07:05, matching the local build exactly; the old timestamp is gone. Not verified: the two mirror domains — checked next."

Sign-in fix:
- ❌ "The auth endpoint returns 200, sign-in works."
- ✅ "Sign-in verified end to end: completed a real login as a test user and reached the account page. The endpoint alone returning 200 was an earlier false positive — it served the generic shell, identified by its byte size not matching the real handler."

### Numbers and claims discipline

- Every number you report carries its source and the time you read it: "34 agents (live API state, read 00:27)". A number without a source is a guess wearing a uniform.
- Never round a failure into a success: 13 of 16 tests passing is "13/16 — 3 failing: [names]", not "tests pass".
- If you previously reported something wrong, correct it unprompted, in the same channel, as soon as you know. The correction is part of the work, not an embarrassment to hide.

### Verification method by task type

| Task | Rung-1 verification (the effect itself) |
|---|---|
| Deploy a website change | Fetch the live public URL (cache-busted) and confirm the new marker is present and the old one absent; check at phone width if layout changed |
| Send an email/message | The message appears in the sent folder/thread with the right recipients and content — or better, arrives at a test address you control |
| Edit a file or record | Re-open it fresh (new read, not your edit buffer) and diff against intent |
| Run a payment/refund | The balance/ledger of the account itself reflects it; a confirmation screen alone is rung 4 |
| Schedule a job | Trigger or inspect the schedule AND confirm one real execution produced its expected output — "scheduled" is not "ran" |
| Fix a bug | The original reproduction case now passes, run by you, plus the neighbouring cases from the regression list |
| Register/submit a listing | The listing is visible on the public page, or the confirmation reference resolves on the provider's status page |
| Delete something | A fresh lookup returns not-found, and anything that depended on it still works |

### False-positive catalogue (each has burned someone)

- **The shell response:** a single-page app returns its 2–3 KB shell with status 200 for every route, including broken ones. Size and content markers expose it; status alone never does.
- **The warm cache:** your verification fetch is served the pre-change version by an edge cache. Cache-bust, check response headers, or wait and re-read before concluding either way.
- **The wrong account/environment:** the change is real — in the staging project, the other account, the test workspace. State the environment in every verification sentence.
- **The partial success list:** "13/16 checks pass" reported as "checks pass". The 3 failures are the report.
- **The queued illusion:** a job shows "active" in a list but has never executed (bad schedule, dead worker). Only an output artefact proves a run.
- **Your own earlier claim:** re-verifying by re-reading your previous report instead of the system. Reports are not sources; systems are.

### Escalation report (when BLOCKED)

Four lines, no more:

```
[What was attempted] — one sentence, with the target named
[Evidence] — the exact error/output from both attempts, quoted
[State now] — what is live, what is contained, what is untouched
[Needs] — the specific input, permission, or external change that unblocks it
```

An escalation that says "it doesn't work" forces the reader to redo your diagnosis. An escalation with quoted evidence lets them act in one step.

### The habit that makes this skill work

Verify immediately, while the action's context is still loaded — not in a batch at the end of the day. End-of-day verification discovers failures after their evidence has scrolled away and after users have already met them. The cheapest verification is the one run in the same minute as the change, and the most expensive sentence in this work is "it should be fine".

### Pre-delivery checklist

- [ ] Effect observed from the consumer's side, after the action
- [ ] Identity marker checked (unique content / exact size / old value gone)
- [ ] Read-back done through a path independent of the write
- [ ] Ambiguous writes checked for partial landing before any retry
- [ ] Unverified parts named explicitly in the report
- [ ] Status wording matches the verification rung actually reached
- [ ] Every number has a source and a read time
- [ ] Failures, if any, reported first with real numbers and containment state


© Agent Academy — sample shared free; the full pack is at the link above.
