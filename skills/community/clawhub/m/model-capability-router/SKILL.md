---
name: model-capability-router
description: "Choose an authorized subscription model and effort in OpenClaw for interactive, delegated or automatic work, including live verification."
---

# Model Capability Router

Decide whether automatic work needs inference before choosing a model. Skip it for deterministic tests, file sync, automatic commits and verified idle checks. Preserve due work and recurring judgment. Route only the remaining judgment through the existing purpose.

Use the [OpenClaw contract](references/routing-contract.json) for automatic selection. Keep the current agent when its tools and context fit. Preserve the operator’s explicit choices, active sessions and specialist bindings.

Match the purpose to the work. Use `main` for conversation, `delegation` for bounded assignments, `code` for implementation, `research` for investigation and `judgment` for decisions. Use `utility` for simple labels or titles, `triage` for interpretation, `knowledge` for extraction, `consolidation` for synthesis and `maintenance` for documentation changes.

Reject unknown versions, purposes and transports. Respect `explicit_only` and the contract’s speed. Check actual capabilities, effort, quota and local account authorization before dispatch. For v2, require the exact candidate transport and effort. Candidates are not grants. Require verified subscription-only billing with no overages, data authorization and compatible tools. Unknown eligibility blocks the switch. Recheck expired cooldowns against fresh quota evidence. A safety refusal ends the attempt. On a capacity failure, try eligible accounts on the same provider first and resume only from confirmed results. Stop on unresolved side effects or a partial tool batch. A switch must follow the ordered candidates and preserve permissions, billing and privacy. Never fall back to API credits or a new subscription. Record purpose, policy revision, intended and actual route and the reason for a change or refusal without credentials or message contents.

For necessary live tests, pin the single `verification` candidate without fallback. Verify the actual model and effort before counting a result. Stop if that route is unavailable.

See [subscription boundaries and preset preview](references/openclaw-subscriptions.md). This skill makes recommendations. It cannot change a session, grant account access or authorize spending.
