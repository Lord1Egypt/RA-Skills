# Curriculum Tree: 20 Subskills in 4 Branches

The catalog for the socratic-n8n-tutor skill. Sessions work one
branch at a time (3 to 6 subskills per branch). The diagnostic places
the learner per branch, not per all 20 at once. The full tree is the
catalog; the active map is one branch at a time.

Every factual claim below carries its source. Unverified candidates
stay out of the misconception catalog until checked against n8n docs.
No entry ships on inference alone.

## The n8n Academy path

n8n Academy launched at learn.n8n.io on 16 June 2026. Four free
courses, in order, each with a completion certificate at a 70 percent
passing grade:

- QS101 n8n Quickstart: one sitting, one working workflow,
  deliberately shallow on why data looks the way it does.
- N8N101 Essentials: Your First Workflows: interface, data flow
  between nodes, triggers, scheduling, data transformation.
  Expressions first bite here.
- N8N102 Integrations: APIs and Connected Workflows: external
  services, API authentication, error handling, webhooks, Data
  Tables.
- N8N103 In Practice: AI, Testing, and Best Practices: AI agents,
  testing, production practices.

Source: getorchestra.io n8n tutorial guide, checked October 2026. A
formal n8n certification was promised alongside the Academy and had
slipped to end of Q4 2026 as of October 2026 (staff statement reported
in the same guide). This skill prepares the learner; it does not award
anything, and it never promises a certification.

Practice is possible on the free self hosted Community Edition or the
14 day n8n Cloud trial, no credit card required.

The skill follows the Academy order for the first two branches, then
goes deeper than the Academy on production hardening and AI, where
the Academy material is thinnest.

## Branch 1: Foundations

### 1. Canvas, nodes, connections, executions

What a workflow, node, connection, and execution are. Manual runs
versus automated runs. Where executions are listed, and what an
execution record shows.

### 2. The data model: items, JSON, binary

Data moves as an array of items. Each item holds a JSON object and
optionally binary data. Nodes run once per item for most nodes.
Paired items link outputs back to the inputs that produced them.

### 3. Triggers

Manual, Webhook, Schedule, Form, Chat, Execute Workflow Trigger.
When each one fires, and the difference between test URLs and
production URLs on webhook triggers. The test URL listens only
after "Listen for test event" is clicked, captures one request, and
stops; the production URL works whenever the workflow is Active.
Sources: n8n.school webhooks guide; abhishekpatoliya.com webhook
guide, product behavior checked against n8n docs 8 November 2026.

### 4. Fixed mode versus expression mode

When a value never changes, type it. When it depends on incoming
data, use an expression. The mode toggle on a parameter decides
which one applies.

## Branch 2: Core Building

### 5. Expressions and data mapping

Double curly brace syntax, JavaScript inside the braces, `$json` as
the current item, `$('Node name')` to reach a specific earlier node,
`$input`, `$item(index)`, `$now` and `$today` (Luxon DateTime),
`$vars`, `$jmespath`, drag and drop mapping, the live preview in the
expression editor. Rule: expressions reevaluate per item.

### 6. Data transformation nodes

Edit Fields (Set) to reshape and rename, Filter, Sort, Limit, Remove
Duplicates, Split Out (one item to many), Aggregate and Summarize
(many to one), Compare Datasets, Merge (Append, Combine by fields,
Combine by position, Multiplex, Choose Branch), Loop Over Items
(Split In Batches) for batch processing and rate limited calls.

### 7. Branching logic

IF for two outcomes, Switch for three or more, never chained IF
nodes for multi way routing.

### 8. HTTP Request and APIs

GET, POST, PUT, DELETE, query parameters, headers, auth patterns,
pagination, rate limiting, parsing JSON and XML responses.

### 9. Webhooks in depth

Inbound webhooks, responding to webhooks, path handling, header auth
on webhooks, webhook security basics.

### 10. Credentials

API key, Header Auth, Basic Auth, OAuth2. Credential storage, per
credential scoping, expression values inside credentials evaluated
at execution time per run, and the limit that a node cannot switch
to a different saved credential object at runtime. Source:
community.n8n.io credential evaluation thread (older thread, read
2026-11-24).

## Branch 3: Production Hardening

### 11. Error handling, three layers

Node Settings: Retry On Fail (Max Tries 2 to 5, Wait Between Tries 0
to 5000 ms), On Error options (Stop Workflow default, Continue,
Continue using error output). Workflow level: Error Trigger workflow
assigned in workflow Settings, Stop and Error node. Observability:
logging failures, alerting a human, the Executions list, retrying
failed runs, Save execution progress to resume from the failed node.

### 12. Debugging

Execution inspector, reading error messages, Debug in editor with
saved data, isolating one bad item without killing a batch run.

### 13. Sub-workflows

Execute Workflow node, Execute Workflow Trigger, the data contract
(input items in, last node output out), reuse, and caller policy.
Sub-workflows are not reachable over HTTP.

### 14. Code node

Run Once for All Items versus Run Once for Each Item, `$json`,
`$input.all()`, `$execution`, `$jmespath`, JavaScript and Python
support, when to use Code instead of expressions (multi statement
logic, IIFE pattern in expressions).

### 15. Variables, data tables, and state

`$vars`, workflow variables, static data, Data Tables, when state
belongs in an external store.

## Branch 4: AI Agents and Automation at Scale

### 16. AI Agent node

Model input, tools, memory (Simple Memory and others), chat
triggers, conversation history ownership by the agent.

### 17. Tools for agents

Built in tools, Code tool, Workflow tool (toolWorkflow), MCP Client
Tool, HTTP tools.

### 18. Retrieval and RAG

Vector stores, embeddings, text splitters (character, recursive
character, token), retrieval as a tool, limits that matter in
production.

### 19. MCP

MCP Server Trigger (a workflow becomes an MCP server, nodes on
ai_tool connections become tools), MCP Client, auth default of the
trigger, the MCP server itself needs no LLM credential. Source: n8n
management notes measured against n8n 2.73.0 (third party mirror of
n8n docs, read 2026-11-24).

### 20. AI Transform and applied patterns

Applying an LLM per item without a full chain, multi agent
orchestration via webhooks, agent to agent communication,
production limits of AI steps (cost, latency, failure modes).

## Hard parts, named

These are the points where learners most often stall. Each one gets
dedicated diagnostic questions, a misconception entry where verified,
and a practical exercise.

1. Expressions: `$json` only sees the immediately previous node's
   output. Reaching further back needs `$('Node name').item` or
   `.first()`. Type coercion (string numbers in comparisons and
   math) and missing fields that silently become empty. Old `$node`
   syntax still seen in forum answers; current reference uses `$()`.
   Sources: abhishekpatoliya.com expressions guide, checked 9 Nov
   2026; n8n.school expressions guide.
2. Merge modes: Append versus Combine by fields versus Combine by
   position. Wrong mode silently produces wrong pairings. Paired
   item linking is what makes drag and drop mapping resolve
   correctly. Source: skillmd.com n8n workflow design patterns;
   haiflow n8n skill.
3. Retry gotcha: retries only run when On Error is set to Stop
   Workflow. With Continue or Continue using error output, n8n
   ignores Max Tries and Wait Between Tries and sends the item to
   the error output on the first failure (n8n issue 9236, reported
   in tskamath.com error handling guide). Source:
   tskamath.com/error-handling-in-n8n.
4. Error workflows only fire on automated executions. A failed
   manual test run does not trigger the error workflow. An error
   workflow must be published, must not point at itself, and must
   be callable. Sources: community.n8n.io error handling thread,
   9 Nov 2026; codingkit.com error handling tutorial.
5. Credential expressions evaluate per execution at run time and
   are not cached globally, but a node cannot swap to a different
   saved credential object at runtime. Workarounds are branches or
   API managed updates. Source: community.n8n.io credential
   evaluation thread.
6. MCP Server Trigger authentication defaults to none, and the MCP
   server needs no LLM credential of its own. The model lives in
   the client. Source: n8n management notes measured against n8n
   2.73.0.
7. Idempotency: retries and reruns duplicate writes unless the
   workflow upserts on a unique key or reuses the provider
   idempotency key. Source: community.n8n.io error handling
   thread, 9 Nov 2026.
8. Items versus single objects: every node receives and emits an
   array. Treating input as one object breaks multi item runs.
   Binary data rides alongside JSON on the same item.

## Subskill count check

Branches hold 4, 6, 5, and 5 subskills: 20 total. Branch order is
the teaching order. The diagnostic covers each branch lightly
before the first branch starts.
