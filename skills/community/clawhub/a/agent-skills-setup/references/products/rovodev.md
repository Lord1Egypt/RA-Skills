# rovodev

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Atlassian Rovo Dev CLI, IDE and cloud** · Evidence: `documented-subset` · Runtime: `not-run`.

Rovo Dev CLI uses `.rovodev/skills/<name>/SKILL.md` and `.agents/skills` (plus user-level `~/.rovodev/skills/` and `~/.agents/skills/`), `AGENTS.md`, `.rovodev/prompts.yml` (saved prompts referencing markdown `content_file`s across repo root, working directory, and `~/.rovodev/prompts.yml`), subagents (`.rovodev/subagents/` and user-level `~/.rovodev/subagents/`), and `~/.rovodev/config.yml` (`mcp.mcpConfigPath` — Atlassian settings docs cite `~/.rovodev/mcp_config.json` while MCP CLI docs cite `~/.rovodev/mcp.json`; inspect `mcp.mcpConfigPath` before editing, alongside `mcp.allowedMcpServers`, and `mcp.disabledMcpServers`, managed via `acli rovodev mcp` or `/mcp` in interactive mode). Keep Rovo Studio / A2A AgentCard skills, IDE/cloud settings, and Atlassian auth tokens separate.

Official sources: [1](https://support.atlassian.com/rovo/docs/extend-rovo-dev-cli-with-agent-skills/) · [2](https://support.atlassian.com/rovo/docs/manage-rovo-dev-cli-settings/) · [3](https://support.atlassian.com/rovo/docs/connect-to-an-mcp-server-in-rovo-dev-cli/) · [4](https://support.atlassian.com/rovo/docs/use-subagents-in-rovo-dev-cli/) · [5](https://support.atlassian.com/rovo/docs/save-and-reuse-a-prompt-in-rovo-dev-cli/)
