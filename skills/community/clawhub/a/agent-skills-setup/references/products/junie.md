# junie

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Junie IDE and CLI** · Evidence: `documented-subset` · Runtime: `not-run`.

- **Candidate paths & schemas**: Primary instructions `.junie/AGENTS.md` (if absent, Junie falls back to `AGENTS.md` + `.junie/playbook.md` + `.junie/rules/*.md`; legacy `.junie/guidelines.md` / `.junie/guidelines/`; global `~/.junie/AGENTS.md`); Skills `.junie/skills/<name>/SKILL.md`, `~/.junie/skills/<name>/SKILL.md`; Agents `.junie/agents/*.md`, `~/.junie/agents/*.md`; IDE/CLI MCP `.junie/mcp/mcp.json` and `~/.junie/mcp/mcp.json` (`mcpServers`, `timeout` 1000–3600000 ms, default 60000; JetBrains Air shared MCP `~/.jetbrains/mcp/mcp.json`). Built-in profile: `junie`.
- **Cautions & check**: Keep Junie's outbound MCP client config distinct from JetBrains IDE's inbound MCP server and Air's `~/.jetbrains/mcp/mcp.json`; map agent tool/Skill allowlists field-by-field without copying action approvals. Check `/mcp`, `/skills`, or IDE Skill list.

Official sources: [1](https://junie.jetbrains.com/docs/guidelines-and-memory.html) · [2](https://junie.jetbrains.com/docs/agent-skills.html) · [3](https://junie.jetbrains.com/docs/junie-cli-mcp-configuration.html) · [4](https://junie.jetbrains.com/docs/environment-variables.html)
