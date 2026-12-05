# AI health agent

Guide: `https://docs.wellnizz.com/use-cases/ai-health-agent`.

1. `GET /capabilities` and `GET /.well-known/health-agent.json` to self-configure. Authentication is in [Start](flow_start.md).
2. `POST /users/{id}/health-context` (MCP `get_health_context`) for one consolidated context: coverage per modality, priority findings, and gaps, with provenance. Responses are cached. Watch for `x-cache: HIT`.
3. `POST /query` (MCP `query_health_context`) to answer natural-language questions against that context.
4. `GET /analyses/{id}/action-plan` (MCP `get_action_plan`) when the user asks what to do. Deliver that with [Action plan](flow_action_plan.md). Register per-user keys with `POST /api-keys` to serve many users, each scoped to their own data.

Connect missing sources with [Connect data](flow_connect.md) before you answer from an empty context. Read [Safety](shared_safety.md) before you deliver an answer.
