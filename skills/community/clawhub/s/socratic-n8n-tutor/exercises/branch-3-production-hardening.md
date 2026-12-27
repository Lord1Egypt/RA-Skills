# Exercise Bank: Branch 3, Production Hardening

Every exercise ships with a task, a sample input payload, the
expected output, and the common wrong output with its diagnosis.
All payloads are invented example data, clearly labeled as examples.
Never use real credentials or real personal data in an exercise.

The learner pastes execution output, node JSON, or an expression
plus its preview result. The tutor checks the real output, never
the learner's summary of what they did.

## 11. Error handling, three layers

Task: build a workflow where an HTTP Request node is set to Retry
On Fail (Max Tries 3, Wait Between Tries 1000 ms) with On Error set
to Stop Workflow, and an Error Trigger workflow is assigned in
workflow Settings. Force the HTTP node to fail with an invalid
example URL. Paste the execution output showing the retry count,
and state whether the error workflow fired on this manual run.

Sample input (example data): none. The failing URL is
`https://invalid.example.invalid/api`.

Expected output: the execution shows the node retried (3 attempts
in the execution log), the workflow stops, and the learner states
the error workflow did NOT fire because this was a manual run.
Error workflows fire only on automated executions.

Common wrong output: the learner sets On Error to Continue using
error output, sees one attempt and an error branch taken, and
reports retries worked. Diagnosis: the retry gotcha. With Continue
or Continue using error output, Max Tries is ignored and the item
branches on the first failure. See misconception catalog entry 2.
A second common error is expecting the error workflow to fire on
the manual run. See entry 3.

## 12. Debugging

Task: a workflow fails on the third of five items. Use the
execution inspector to find the failing item, isolate it, and
rerun only that item after fixing the cause. Paste the failing
item's input, the error message, and the rerun output.

Sample input (example data): five items
`[{"id": 1, "amount": "10"}, {"id": 2, "amount": "20"}, {"id": 3,
"amount": "not-a-number"}, {"id": 4, "amount": "40"}, {"id": 5,
"amount": "50"}]`, and an expression that adds 5 to `amount`.

Expected output: the learner identifies item 3, quotes the error
about the non numeric value, and shows a rerun where item 3 is
handled (filtered, defaulted, or corrected) while items 1, 2, 4,
5 pass unchanged.

Common wrong output: the learner reruns the whole batch and
reports success without showing which item failed, or edits the
expression to skip the error silently for all items. Diagnosis:
no isolation, no evidence. Debugging is reading the failing
item's input and the exact error, not rerunning until green.

## 13. Sub-workflows

Task: move a data shaping step into a sub-workflow with an Execute
Workflow Trigger. The main workflow calls it with an Execute
Workflow node and uses the returned output. Paste the main
workflow output and state the data contract in one sentence.

Sample input (example data): `{"name": "Example Person",
"email": "example@example.com"}`.

Expected output: the main workflow output holds the shaped result
from the sub-workflow's last node, and the learner states the
contract: input items in, last node output out.

Common wrong output: the learner tries to call the sub-workflow
over HTTP with a webhook URL, or the main workflow receives the
sub-workflow's intermediate output instead of its last node.
Diagnosis: sub-workflows are not reachable over HTTP; they need a
caller. See misconception catalog entry 5. The output contract is
the last node, always.

## 14. Code node

Task: write a Code node in Run Once for Each Item mode that adds a
field `total` equal to `price` times `qty`, for the sample input.
Then switch the same node to Run Once for All Items and describe
what changes. Paste both outputs.

Sample input (example data): `{"price": 10, "qty": 3}`.

Expected output: per item mode returns `{"price": 10, "qty": 3,
"total": 30}`. All items mode receives the full array through
`$input.all()`, and the learner states the code must loop or map
over it and return an array.

Common wrong output: in all items mode the code returns one object
and the workflow errors, or the learner mutates `$input` items in
place and reports inconsistent results. Diagnosis: mode confusion.
Run Once for Each Item hands the code one `$json` at a time; Run
Once for All Items hands the whole array. Returning a single
object where an array is expected breaks the run.

## 15. Variables, data tables, and state

Task: store a counter in a Data Table, read it at the start of a
run, increment it, and write it back. Run the workflow twice and
paste both outputs showing the counter moved from 1 to 2.

Sample input (example data): none. The table holds one invented
example row: `{"key": "example-counter", "value": 0}` before the
first run.

Expected output: run 1 outputs `{"key": "example-counter",
"value": 1}`, run 2 outputs value `2`. The learner states where
the state lives (the table, not the workflow) and why a rerun
does not reset it.

Common wrong output: the counter reads 1 on both runs, or the
learner stores the counter in a workflow variable and expects it
to survive across executions. Diagnosis: the write back step is
missing or pointed at the wrong row, or state lifetime is
misunderstood. Workflow variables do not persist across
executions the way a table row does.
