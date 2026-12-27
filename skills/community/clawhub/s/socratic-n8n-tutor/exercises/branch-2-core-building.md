# Exercise Bank: Branch 2, Core Building

Every exercise ships with a task, a sample input payload, the
expected output, and the common wrong output with its diagnosis.
All payloads are invented example data, clearly labeled as examples.
Never use real credentials or real personal data in an exercise.

The learner pastes execution output, node JSON, or an expression
plus its preview result. The tutor checks the real output, never
the learner's summary of what they did.

## 5. Expressions and data mapping

Task: the previous node outputs customer records. Write an
expression that returns the customer's email in upper case. Paste
the expression and its preview result for the sample input.

Sample input (example data): `{"name": "Example Person", "email":
"example@example.com"}`.

Expected output: expression `{{ $json.email.toUpperCase() }}`,
preview `EXAMPLE@EXAMPLE.COM`.

Common wrong output: empty preview, or the literal text of the
expression. Diagnosis: empty means the field name does not match
the current item; literal text means the parameter is in fixed
mode, not expression mode. A second common error is reaching for
a field from two nodes back with `$json`; that needs
`$('Node name').item`.

## 6. Data transformation nodes

Task: a Webhook delivers one item holding an array of 3 line items
under `lines`. Use Split Out to make one item per line, then
Aggregate to count them. Paste the output after each node.

Sample input (example data):
`{"orderId": "EXAMPLE-1", "lines": [{"sku": "A1"}, {"sku": "B2"},
{"sku": "C3"}]}`.

Expected output: after Split Out, 3 items each holding one `sku`
plus `orderId`; after Aggregate, one item with the count `3`.

Common wrong output: after Split Out there is still 1 item, or the
count is 1. Diagnosis: Split Out was pointed at the wrong field,
or Aggregate ran before the split. Split Out turns one item to
many; Aggregate turns many to one.

## 7. Branching logic

Task: route orders by `total`: 100 or more goes to the "large"
branch, under 100 goes to "standard". Use one Switch node with two
rules. Paste the node JSON and the output for both sample inputs.

Sample inputs (example data): `{"total": 150}` and
`{"total": 40}`.

Expected output: `{"total": 150}` exits the "large" output,
`{"total": 40}` exits the "standard" output, from a single Switch
node.

Common wrong output: two chained IF nodes, or both inputs exiting
the same output. Diagnosis: chained IF nodes for multi way routing
is the pattern to unlearn; one Switch with two rules is the
shape. Same output for both means the rule compares a string, so
`"40"` compared as text, or the field path is wrong.

## 8. HTTP Request and APIs

Task: call a public JSON placeholder API with a GET request that
passes `userId` as a query parameter, then read the `title` of the
first returned item with an expression. Paste the node JSON and the
first item output.

Sample input (example data): none. The request builds its own
query: `userId` set to `1`.

Expected output: a list of items for user 1, and the expression
`{{ $json.title }}` returning the first item's title text.

Common wrong output: an authentication error, or an empty result
with a 404. Diagnosis: the query parameter was typed into the URL
as text instead of the parameter field, or the URL path is wrong.
Auth errors on a public endpoint usually mean a credential was
attached that the endpoint does not expect.

## 9. Webhooks in depth

Task: build a workflow with a Webhook node that accepts POST, uses
header auth, and responds with a JSON body `{"received": true}`.
Paste the node JSON (with the credential name redacted to
`REDACTED`) and the response body from a test call.

Sample input (example data): POST body
`{"event": "example.created"}` with header
`X-Example-Signature: example-signature-value`.

Expected output: HTTP 200 with body `{"received": true}`. A call
without the header is rejected by the auth check.

Common wrong output: the workflow runs but the caller gets a 404,
or every call is accepted with no header. Diagnosis: 404 means
the workflow is not Active and the production URL was used, or
the test URL window closed. Accepted without a header means auth
is not actually set on the node.

## 10. Credentials

Task: create a Header Auth credential with an invented example
header name and value, attach it to an HTTP Request node, and run
the workflow twice with different incoming `apiKey` values driving
a credential expression. Paste the two execution outputs showing
the header value used each time (redact the value itself as
`REDACTED`, show only that it changed).

Sample inputs (example data): run 1 `{"apiKey": "example-key-one"}`,
run 2 `{"apiKey": "example-key-two"}`.

Expected output: both runs succeed, and the learner can show the
credential expression reevaluated per execution (the sent header
differs between runs, values redacted).

Common wrong output: both runs send the same header, or the
learner claims one node can switch between two saved credential
objects at runtime. Diagnosis: a fixed credential value is cached
thinking; expressions evaluate per execution. And a node cannot
swap saved credential objects at runtime; the workaround is
branches or API managed updates. See misconception catalog
entry 4.
