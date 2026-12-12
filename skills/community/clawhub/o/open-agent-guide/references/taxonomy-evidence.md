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
   assess capabilities and jobs semantically from the cited pages.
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
