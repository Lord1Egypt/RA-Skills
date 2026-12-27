# Exercise Bank: Branch 1, Foundations

Every exercise ships with a task, a sample input payload, the
expected output, and the common wrong output with its diagnosis.
All payloads are invented example data, clearly labeled as examples.
Never use real credentials or real personal data in an exercise.

The learner pastes execution output, node JSON, or an expression
plus its preview result. The tutor checks the real output, never
the learner's summary of what they did.

## 1. Canvas, nodes, connections, executions

Task: build a workflow with a Manual Trigger connected to an Edit
Fields node that sets `greeting` to `hello`. Run it manually, then
find the execution in the Executions list and paste the execution
output JSON.

Sample input: none. The Manual Trigger starts with an empty item.

Expected output: one item, `{"greeting": "hello"}`, and the
execution record shows Success with one execution listed.

Common wrong output: the learner pastes the node panel screenshot
description instead of the execution output, or reports "it worked"
with no output. Diagnosis: no evidence. Ask for the execution
output JSON from the Executions list.

## 2. The data model: items, JSON, binary

Task: an Edit Fields node outputs two items. A second Edit Fields
node adds a field `seen` set to `true`. Paste the output of the
second node and state how many items it holds.

Sample input (example data): the first node outputs
`[{"id": 1}, {"id": 2}]`.

Expected output: two items, `[{"id": 1, "seen": true}, {"id": 2,
"seen": true}]`. The learner states the node ran once per item and
the output is still an array.

Common wrong output: one merged object `{"id": 2, "seen": true}`,
or the claim that the node ran once total. Diagnosis: items versus
single object confusion. Each node receives and emits an array;
the node ran once per item.

## 3. Triggers

Task: add a Webhook node with path `contact-form`. Copy both URLs
from the node panel. State which URL you would give to a form tool
and why, and what happens if you give the other one.

Sample input (example data): a test POST with body
`{"name": "Example Person", "email": "example@example.com"}`.

Expected output: the learner names the production URL
(`/webhook/contact-form`) for the form tool, explains the test URL
(`/webhook-test/contact-form`) listens only after "Listen for test
event" is clicked, captures one request, and stops, and states the
workflow must be Active for the production URL to answer.

Common wrong output: "give them the test URL, it worked when I
tried it." Diagnosis: test URL trap. It worked once in the editor
and will fail as soon as the listening window closes. See
misconception catalog entry 6.

## 4. Fixed mode versus expression mode

Task: an Edit Fields node sets `label` to the fixed text `new
customer` and `email` to an expression reading the incoming
`contactEmail` field. Paste the node JSON and the output for the
sample input.

Sample input (example data): `{"contactEmail":
"example@example.com"}`.

Expected output: `{"label": "new customer", "email":
"example@example.com"}`. The node JSON shows `label` in fixed mode
and `email` in expression mode.

Common wrong output: `{"label": "new customer", "email":
"{{ $json.contactEmail }}"}` as literal text, or an empty email.
Diagnosis: the email parameter was left in fixed mode, so the
braces were typed as text, or the expression referenced a field
that does not exist on the current item.
