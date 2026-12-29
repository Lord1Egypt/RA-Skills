# ARTEX operations

## Deployment
Verify fork provenance and container image digests. ARTEX uses a server, PostgreSQL and isolated runners. Check Docker Compose, memory and disk. Inspect docker compose ps and service logs. Keep port 8887 private; use authenticated TLS access. Back up database and data before upgrades.

## LLM
Use System > LLM. Anthropic native base URL has no /v1 suffix; OpenAI-compatible and Ollama use /v1. Test connection, configure failover and monitor budgets. Never expose API keys.

## Agents
Goals Agent extracts scope and objectives. Planner creates intents. MainAgent handles operator communication. Workers execute bounded tasks. Asset graph persists across tasks; exploration graph records goals, intents, facts and findings per task.

## Tasks
Define authorized assets, exclusions, evidence requirements, budgets and stop conditions. Use one task per application. Review Sessions, Notifications, Tool Executions, Traffic and LLM Recording. Close completed tasks.

## Diagnostics
No sessions: inspect planner logs and model configuration. No progress: inspect handoffs, rate limits and runner errors. High token consumption: inspect loops and oversized responses. Isolation warning: verify sandbox runtime before production use.

## MCP
Discover tools through System > MCP. Prefer Streamable HTTP where supported. Apply least privilege, visibility and approval gates. Audit tool usage.

## Reporting
Record asset, observation, timestamp, evidence, confidence, impact, severity, remediation and retest criteria. Redact secrets. Independently verify findings.

Source: ARTEX Complete Manual v2.2, chapters 1–11, Joas A Santos, December 2026. Independent summary.
