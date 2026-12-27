---
name: agent-skill-architect
description: "Design a reusable agent skill from a repeated workflow. Use for scope, inputs, routing and deliverable design before implementation."
---

# Design a skill
Collect two genuine requests and one lookalike that should stay outside the workflow. Use synthetic stand-ins for missing samples and label them. State the smallest repeatable outcome and the evidence required to verify it. If an existing skill covers that outcome, propose a focused revision.
 
Define an input contract with required fields, optional context, authorised destinations and behaviour for missing facts. Split workflows when write permissions or acceptance tests differ. Give the description a user-facing trigger. Keep the main instructions short. Put expensive lookups in optional references, deterministic checks in inspectable scripts and examples in fixtures.

Deliver a proposed folder tree, SKILL.md draft, one positive and one negative test with observable expectations, and a rollback plan. Keep design separate from installation or publishing. For a dashboard audit, an unreachable link produces an unresolved status. A request to deploy the dashboard goes to a different workflow.

## Decision checks

Map each dependency to a capability, minimum input, permission and fallback. Separate required tools from optional enrichment. Draw a directed dependency list, detect cycles and define one handoff per output. Return a minimal folder plan and an offline acceptance test. Avoid a new skill if a mode shares the same trigger and output.

## Worked example

Design an invoice reviewer with optional OCR.

Specify text input fallback and a readable invoice fixture.

**Boundary case** — Two required steps depend on each other. Break the cycle before packaging.
