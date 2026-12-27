# hermes

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Nous Research Hermes Agent** · Evidence: `documented-subset` · Runtime: `not-run`.

Resolve Nous Research Hermes (`~/.hermes/` or active profile): Skills (`~/.hermes/skills/<name>/SKILL.md`, plus `skills.external_dirs` / `.agents/skills`), persona/workspace instructions, reviewed durable memory (`MEMORY.md` / `USER.md` — separate from raw chat history), subagents, `config.yaml` (`mcp_servers` with `stdio` and HTTP/StreamableHTTP transports, `include`/`exclude` filtering), ACP, cron, and messaging channels. Do not run vendor bulk importers that carry credentials/sessions; keep cron jobs and messaging bots parked until separately authorized.

Official sources: [1](https://hermes-agent.nousresearch.com/docs/) · [2](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills/) · [3](https://github.com/NousResearch/hermes-agent) · [4](https://github.com/NousResearch/hermes-agent/blob/main/skills/autonomous-ai-agents/hermes-agent/references/native-mcp.md)
