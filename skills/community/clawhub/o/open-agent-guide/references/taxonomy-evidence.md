# Categories, capabilities, and documented tasks

Read this when changing categories, capabilities, jobs to be done, or documented
tasks.

## Review categories, capabilities, and jobs to be done together

During initial product research and enrichment, assess all three relations,
including when the assignment focuses on a category:

- `categories` describe the kind of product, for example **Deep Research**.
- `capabilities` describe what it can do, for example **Multi-step research**.
- `jobs_to_be_done` describe the user's goal, for example **Research a topic in
  depth**.

These are distinct associations. Category membership alone does not establish
that the product supports a capability or serves a job. Do not copy the same
wording into all three relations or require a new term for every product.

1. Read the current product's associations and the published vocabulary at
   `/api/v1/catalog/categories/`, `/api/v1/catalog/capabilities/`, and
   `/api/v1/catalog/jobs-to-be-done/`. Follow pagination and check equivalent
   meanings as well as names before proposing terms.
2. Compare each relation with the product's primary sources. Reuse equivalent
   published terms by slug. Propose a new term only when no equivalent exists
   and the sources support its meaning and the product's association with it.
   Keep the existing citation and verification requirements for each relation;
   assess capabilities and jobs semantically from the cited pages. For jobs,
   [match by outcome](#match-jobs-by-outcome) before you reuse or propose a
   term.
3. Preserve existing associations unless evidence supports a correction. Submit
   only changes through `add`, `remove`, or `propose`; omit unchanged relations.
   A category-focused assignment still needs the capability and job assessment,
   even when neither needs a change.
4. In the research and final reports, cover each relation: supported
   associations already present, changes proposed, and anything deliberately
   left unchanged or unresolved, with reasons and evidence or evidence gaps.
   Distinguish proposed changes from confirmed published associations after
   submission.

For example, sources describing a product that conducts iterative research to
produce an in-depth answer may support the Deep Research category, Multi-step
research capability, and Research a topic in depth job. Check the published
vocabulary and the specific product's evidence before attaching any of them. If
one association is already present, retain it and report it; if support for
another is uncertain, leave it unresolved rather than inventing a term.

### Classify a directory by what users choose

Inspect the listings and follow one through to the result. If users select a
reusable set of instructions to copy or install in an AI agent, look for an
agent skill directory category. If they compare applications to decide which
product to use, look for software discovery and comparison. A product that
publishes its own skill needs separate evidence that it runs a directory.

Check each collection in a mixed directory. Both categories can apply when users
can independently find skills and software products. Check the job separately.
Use **Discover agent skills** when users compare reusable skills or playbooks
for a task. Use **Discover business software** when users can choose between
applications for a business need. A dedicated selection guide can serve this
job. An incidental article comparing the apps that run the skills does not
establish it. Link both jobs only when users can make both choices as distinct
parts of the service.

### Add supported associations

For supported additions, the payload can reuse existing terms and propose a
missing concept inline:

```jsonc
"capabilities": {
  "add": ["brand-asset-retrieval"],
  "propose": [ { "name": "Web Navigation", "slug": "web-navigation", "description": "…" } ]
},
"jobs_to_be_done": {
  "add": ["find-brand-assets"],
  "propose": [ { "name": "Automate a browser workflow", "slug": "automate-browser-workflow", "description": "…" } ]
}
```

A proposed slug that **exactly** matches an existing one just links the existing
row (deduped), so re-proposing a known term is safe. A *near*-duplicate with a
different slug (e.g. proposing `data-scraping` when `web-scraping` already
exists) is **not** auto-merged: the advisory `taxonomy_dedup` check compares
every newly proposed term against the existing vocabulary and records
near-duplicate candidates for the curator. It never rejects a submission, but it
does mean the curator may ask you to reuse the existing term — so search the
vocabulary first (`GET /capabilities/`, `/jobs-to-be-done/`, `/categories/`) and
prefer an existing term over minting a slight variant. A `capability` names
*what the product can do* ("Web Navigation"); a `jobs_to_be_done` names *the
user goal it serves* ("Automate a browser workflow") — phrase each accordingly,
not as a marketing feature.

## Match jobs by outcome

1. Write the result a user could delegate. Name the thing the user wants to
   change or learn and how the user would know the work is done.
2. Read the closest job's definition. Compare the product with other products
   linked to that job when available. Could a user consider them for the same
   result? Check primary sources for each proposed link. A shared operation such
   as scoring, filtering or choosing an option is insufficient.
3. Reuse the slug when the result matches. A different interface, budget,
   hardware configuration or supported input alone does not justify a new job.
   Record relevant conditions in the documented task completion description.
   Explain any partial contribution against the full job.
4. If the result differs, check for another equivalent job. If none fits,
   propose a reusable outcome when evidence and scope permit. Otherwise report
   the gap and explain why the closest job fails. Check each distinct outcome
   separately. Leave existing links in place pending an authorized correction.

For example, a buyer may ask how much memory a local AI model needs. Two
calculators can serve that job even if they support different memory sizes. A
service that selects a support queue cannot answer the buyer's question. Both
products select an option, but the user needs different results.

“Estimate memory requirements for local AI inference” describes the result. The
model size, quantization and runtime overhead are inputs. “Compare hardware for
local AI inference” is a separate outcome. Evidence for a memory estimate alone
cannot establish a hardware comparison.

### General-purpose agents

For a personal assistant, first check whether the user can assign work and
receive a result. If so, look up **Delegate tasks to a personal AI assistant**.
Apply the same outcome test to agents that work for teams. Choose the job that
fits the documented user and scope. Category membership alone proves neither.

Before adding a more specific job, answer these questions from the publisher's
documentation.

1. What dedicated workflow would make someone choose this agent for that result?
   Identify a mode, operation or feature that the product supports.
2. What inputs or controls does it provide for that job? What result can the
   user inspect? Explain which part the agent owns and which part a connected
   service or person performs. A list of actions such as tracking deals and
   drafting follow-ups describes what the agent does. Identify a choice the user
   or agent can make within that workflow beyond requesting the outcome.
3. Would the workflow still be evident if you removed the example prompt? If
   only a sample request, generic tool or partner integration remains, describe
   the example under delegation and omit the extra job.

| Evidence                                                                                        | Submission decision                                                                            |
| ----------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| A prompt asks an assistant to order dinner through a delivery app.                              | Use it as a delegation example. Omit meal delivery.                                            |
| The assistant lets the user choose an address, approve the charge and track a partner delivery. | Consider meal delivery if the workflow orders meals. Name the service that fulfills the order. |
| A calendar connector suggests a time.                                                           | Omit meeting scheduling unless the product supports a dedicated booking workflow.              |
| A webhook recipe tells the agent to inspect a pull request.                                     | The recipe alone does not establish a code review product.                                     |
| A research mode accepts a question, tracks progress and returns a cited report.                 | Consider **Research a topic in depth** even when the agent also accepts general requests.      |

For **Operate AI agents across business tools**, look for a way to assign work
across tools, inspect individual results and continue a task. A walkthrough can
show these controls even when it uses sample requests. If the example asks an
agent to create slides, evaluate slide creation separately using the same
questions.

Review each proposed link separately. State which part of the job the evidence
supports and why it belongs in the comparison. A partial assessment can explain
a contribution after the job qualifies. It cannot establish membership by
itself. For a removal, identify the mismatch and the job that still fits. Flag
any dependent assessment for review before unlinking. Preserve valid links.

## Documented task completion

Use `documented_task_completions` for one evidence-backed account per declared
product/job. Assume account creation and initial agent connection are complete.
Describe the selected workflow, outcome, required human work and approval, and
material uncertainty. Exclude pricing and connection instructions. Unknown is
not none. A partial contribution does not establish product-wide inability.

Each account requires `description`, `completion` (`full`, `partial`,
`unknown`), `interfaces` (exactly one of `api`, `sdk`, `cli`, `mcp`, `a2a`,
`browser`), `human_work` and `human_approval` (each `none`, `required`,
`conditional`, `unknown`). Substantive input inside the product counts as human
work; approve or deny during execution is human approval. Cite sources in the
submission and state conditional triggers in the narrative.

Create an account only when the declared job has no existing assessment:

```json
{"documented_task_completions":{"create":[{
  "job_to_be_done":"resolve-support-tickets",
  "description":"The connected agent resolves the assigned ticket through the API.",
  "completion":"full","interfaces":["api"],
  "human_work":"unknown","human_approval":"unknown"
}]}}
```

A partial contribution must explain the established contribution:

```json
{"documented_task_completions":{"create":[{
  "job_to_be_done":"resolve-support-tickets",
  "description":"The agent drafts a response; the documentation does not establish ticket resolution.",
  "completion":"partial","interfaces":["api"],
  "human_work":"unknown","human_approval":"unknown"
}]}}
```

For an existing account, use `update` with its `id` and `expected_revision`
copied from a fresh expanded read's `revision`, plus changed account fields.
Never remove/create a replacement. Retired fields are rejected. Review covers
the complete resulting account against the shared job definition and sources.
