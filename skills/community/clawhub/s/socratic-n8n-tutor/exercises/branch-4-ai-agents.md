# Exercise Bank: Branch 4, AI Agents and Automation at Scale

Every exercise ships with a task, a sample input payload, the
expected output, and the common wrong output with its diagnosis.
All payloads are invented example data, clearly labeled as examples.
Never use real credentials or real personal data in an exercise.

The learner pastes execution output, node JSON, or an expression
plus its preview result. The tutor checks the real output, never
the learner's summary of what they did.

## 16. AI Agent node

Task: build a chat triggered AI Agent with Simple Memory and one
tool (a Code tool that returns an invented example fact). Send two
messages in one session: first give the agent a name to remember,
then ask what the name was. Paste both turns of the conversation
output.

Sample input (example data): message 1: "My name is Example
Person." Message 2: "What is my name?"

Expected output: the second turn answers with the name from the
first turn, and the learner states the agent owns the
conversation history through its memory.

Common wrong output: the second turn answers that it does not
know, or each turn starts a fresh session. Diagnosis: memory is
not attached, or the session key changes per message so history
is not shared. The agent owns history only when memory and a
stable session are wired.

## 17. Tools for agents

Task: give an agent a Workflow tool that calls a sub-workflow
returning an invented example fact, and a Code tool that doubles a
number. Ask the agent a question that needs the workflow tool.
Paste the execution output showing which tool was called and what
it returned.

Sample input (example data): question: "What is the example status
for order EXAMPLE-1?" The sub-workflow returns
`{"status": "example-shipped"}`.

Expected output: the execution shows the Workflow tool called with
the order id, the sub-workflow output returned, and the agent's
answer naming the status from the tool result, not from memory.

Common wrong output: the agent answers from its own guess without
calling any tool, or the tool call fails. Diagnosis: the tool was
not described clearly enough for the model to choose it, or the
sub-workflow contract is wrong (input items in, last node output
out). An agent that guesses instead of calling is a tool
description problem first.

## 18. Retrieval and RAG

Task: build a retrieval step where a question is answered only
from a small vector store holding three invented example
documents. Ask a question whose answer is in exactly one document.
Paste the retrieved chunk and the final answer, and state which
document it came from.

Sample input (example data): documents: "Example Store returns
example items within 30 days.", "Example Store ships on weekdays
only.", "Example Store support hours are 9 to 5." Question: "How
long do I have to return an example item?"

Expected output: the retrieved chunk is the returns document, the
answer says 30 days, and the learner names the source document.

Common wrong output: the answer is fluent but cites the wrong
document, or the retrieval returns all three documents and the
answer blends them. Diagnosis: retrieval quality, not answer
fluency, is the check. A blended answer means the chunking or the
top-k setting let in noise. Retrieval as a tool is only as good
as what it retrieves.

## 19. MCP

Task: expose a workflow as an MCP server with the MCP Server
Trigger, with one node on an ai_tool connection as a tool. From a
separate client workflow, call it with the MCP Client Tool. Paste
the tool list the client sees and one successful call output.
State whether the MCP server workflow itself needed an LLM
credential.

Sample input (example data): tool name `example_lookup`, input
`{"query": "example"}`.

Expected output: the client lists `example_lookup`, the call
returns the workflow's output, and the learner states the MCP
server needed no LLM credential of its own. The model lives in
the client.

Common wrong output: the learner adds an LLM credential to the
server workflow, or the tool list is empty. Diagnosis: the server
needs no model credential; an empty tool list means no node is
connected on an ai_tool connection, or the trigger auth default
was changed without the client matching it.

## 20. AI Transform and applied patterns

Task: use an AI step to classify five invented example support
messages as "billing" or "shipping", one per item, without a full
agent chain. Paste the input items and the classified outputs,
and state the cost and latency limit you would watch in
production.

Sample input (example data): messages: "Example invoice question",
"Example parcel tracking question", "Example refund question",
"Example delivery delay question", "Example payment question".

Expected output: five items, each with its original text plus a
`category` of billing or shipping, and the learner names a
production limit: per item model cost times volume, latency per
item, and the failure mode when the model returns an unusable
category.

Common wrong output: one call classifies all five at once with no
per item evidence, or the learner reports categories with no
limit named. Diagnosis: the pattern is one LLM application per
item; batching the classification into one call hides per item
failures. And an AI step without a stated cost, latency, and
failure limit is not production ready.
