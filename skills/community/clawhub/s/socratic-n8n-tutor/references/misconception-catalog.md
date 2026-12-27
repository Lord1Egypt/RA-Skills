# Misconception Catalog

Verified entries only. Each entry: the wrong belief, the concrete
case that breaks it, the sourced correction. A candidate stays out
of this file until it is verified against n8n docs. No entry ships
on inference alone.

Tutors use these entries with elenchus (see
`socratic-method.md`): restate the belief, build the breaking case,
wait, name the tension, stop. Do not hand the learner the correction
before they collide with it.

## 1. "$json holds everything from all previous nodes."

Break it: node A outputs `customerEmail`. Node B replaces the item
with an API response. Node C reads `$json.customerEmail` and gets
empty.

Correction: `$json` is the current input item only. Reach back with
`$('Fetch customer').item`. Source: abhishekpatoliya.com expressions
guide, checked 9 Nov 2026; n8n.school expressions guide.

## 2. "Retry On Fail plus an error output branch gives me retries then branching."

Break it: with Continue using error output, Max Tries is ignored and
the item branches on the first failure. No retry happens.

Correction: retries run only under Stop Workflow. Use the workflow
level error workflow for notification after retries are exhausted.
Source: tskamath.com error handling guide (n8n issue 9236).

## 3. "My error workflow will alert me when my manual test fails."

Break it: a manual run fails, and no alert arrives. The error
workflow never fires.

Correction: error workflows fire only on automated executions, and
the error workflow itself must be published. Source:
community.n8n.io error handling thread, 9 Nov 2026; codingkit.com
error handling tutorial.

## 4. "Credentials with expressions are resolved once and reused."

Break it: the same credential expression reevaluates per execution
with that run's data. A value that changed between runs is picked
up, which surprises learners who expected caching.

Correction: per execution evaluation, no cross run caching. A node
still cannot swap to a different saved credential object at
runtime. Source: community.n8n.io credential evaluation thread.

## 5. "A sub-workflow has its own webhook URL I can call."

Break it: the learner pastes a URL for the sub-workflow, and the
call fails. There is no URL to call.

Correction: Execute Workflow Trigger workflows are not reachable
over HTTP and need a caller. Call through an Execute Workflow node
or a wrapper workflow with a Webhook trigger. Source: skillmd.com
n8n workflow design patterns; haiflow n8n skill.

## 6. "The test URL is the URL I give to the sending system."

Break it: the learner pastes the test URL into a form tool. It works
once during building, then deliveries fail as soon as the 120
second listening window closes or the editor is closed.

Correction: the test URL (`/webhook-test/...`) listens only after
"Listen for test event" is clicked, captures one request, and
stops. The production URL (`/webhook/...`) works whenever the
workflow is Active. Give senders the production URL, and only
after publishing. Source: n8n.school webhooks guide;
abhishekpatoliya.com webhook guide, product behavior checked
against n8n docs 8 November 2026.

## Candidates awaiting verification

These were proposed during research and are NOT entries. Do not
teach them as fact until each is verified against docs.n8n.io:

- Merge default mode assumptions (which mode a fresh Merge node
  uses, and what it pairs by default).
- Loop Over Items output index semantics (output 1 items, output 0
  done, typeVersion 3).
- Code node mutation of `$input` items.
- Schedule trigger timezone behavior.

When a candidate is verified, add it above with its source and date,
and remove it from this list.
