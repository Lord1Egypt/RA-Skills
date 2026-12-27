# letta-code

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Letta Code CLI/desktop and hosted agent** · Evidence: `version-sensitive` · Runtime: `not-run`.

Inventory `AGENTS.md`, Skills (`${MEMORY_DIR}/skills`, `~/.letta/skills`, `.agents/skills` — distinct ownership/precedence), agent-scoped memory Markdown files (git-backed MemFS), subagents, schedules, and MCP. Current Letta Code removes/deprecates legacy `.af` AgentFile export/import — use plain reviewed memory/Skill files instead, never share one agent's private `${MEMORY_DIR}` blindly across agents, and exclude recall DBs/chat histories/tokens.

Official sources: [1](https://docs.letta.com/configuration/skills) · [2](https://github.com/letta-ai/letta-code/blob/main/README.md) · [3](https://docs.letta.com/v1-sdk/tools/mcp-tools)
