# blackbox

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Blackbox CLI and agent platform** · Evidence: `documented-subset` · Runtime: `not-run`.

Inventory `.blackbox/skills/<name>/SKILL.md` (YAML `name` and `description` frontmatter; restart after edits), `AGENTS.md`/project instructions, commands/recipes, custom agents, MCP (`blackbox mcp` / `~/.blackbox/mcp.json` / `mcpServers`), hooks/plugins, schedules (`blackbox schedule`), and underlying ACP settings (`--experimental-acp`). Preserve explicit slash invocation, keep schedules/plugins inactive during migration, resolve WSL vs Windows `HOME` accurately, and exclude session history/provider tokens.

Official sources: [1](https://www.blackbox.ai/cli) · [2](https://docs.blackbox.ai/features/blackbox-cli/skills) · [3](https://docs.blackbox.ai/features/blackbox-cli/commands-reference) · [4](https://docs.blackbox.ai/features/blackbox-cli/getting-started)
