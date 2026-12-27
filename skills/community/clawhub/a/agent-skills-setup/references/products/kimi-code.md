# kimi-code

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Kimi Code current CLI and IDE/ACP use** · Evidence: `version-sensitive` · Runtime: `not-run`.

- **Candidate paths & schemas**: Active home is `$KIMI_CODE_HOME` or **`~/.kimi-code`** (legacy Python `kimi-cli` / `~/.kimi` archived Sept 2026; shared `~/.agents/skills` and `~/.agents/agents` stay under `$HOME`). Files: `~/.kimi-code/AGENTS.md` and workspace `AGENTS.md`; Skills `.kimi-code/skills/<name>/SKILL.md`, `.agents/skills/`, `~/.kimi-code/skills/<name>/SKILL.md` (plus flat `<name>.md` and `extra_skill_dirs`); MCP `.kimi-code/mcp.json`, repo `.mcp.json`, and `~/.kimi-code/mcp.json` (`mcpServers` with stdio/HTTP/SSE); plus `config.toml` (`[[hooks]]`, `config.d/*.toml`), `tui.toml`, and `plugins/installed.json`. Built-in profile: `kimi-code` (`kimiai`).
- **Cautions**: Exclude sessions, `credentials/`, and provider API keys in `config.toml` unless authorized; for ACP, resolve the agent process's execution `HOME`.

Official sources: [1](https://moonshotai.github.io/kimi-code/en/configuration/data-locations.html) · [2](https://moonshotai.github.io/kimi-code/en/customization/skills) · [3](https://moonshotai.github.io/kimi-code/en/customization/mcp) · [4](https://moonshotai.github.io/kimi-code/en/guides/ides)
