# Optimize everything

Guide: `https://docs.wellnizz.com/use-cases/ai-health-agent` and `https://docs.wellnizz.com/use-cases/action-protocol`.

For "here is all my data, optimize me" or "make sense of my bloodwork and wearables." The same sequence exists as MCP tools.

**Pre-flight:** follow [Connect data](flow_connect.md). Reuse existing source IDs and completed analyses. Never re-queue a WGS job that is already running.

1. Connect every modality the user has ready, one at a time.
2. `POST /analyses` over all of their source IDs for one multimodal analysis.
3. `POST /users/{id}/health-context` for the consolidated picture: coverage per modality, priority findings, and gaps, with provenance. It also returns `cross_modality`: for a signal that exists in more than one modality (resting heart rate, glucose, LDL/ApoB, VO2max, body fat, blood pressure, urate, sleep), each entry gives the latest measured value with its source modality, the inherited genetic tendency (`heritability_pct`), and a plain `reading`. Present the measured value as the number to act on and the genetic tendency as context. Never blend them into one figure.
4. `GET /analyses/{id}/action-plan` for the prioritized, cited plan. Add `GET /dashboard-specs/{id}` if they also want it rendered. Deliver the plan with [Action plan](flow_action_plan.md) and [Safety](shared_safety.md).
5. Offer to make it recurring (a daily or scheduled refresh) and to fill the biggest coverage gap next.

Read [Safety](shared_safety.md) before you deliver the review.
