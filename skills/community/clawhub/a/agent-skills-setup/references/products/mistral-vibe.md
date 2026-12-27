# mistral-vibe

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Mistral Vibe Code and Vibe Work** · Evidence: `documented-subset` · Runtime: `not-run`.

Keep Vibe Code (CLI/IDE/web) distinct from Vibe Work. Vibe Code uses `~/.vibe/config.toml` and `.vibe/config.toml` with TOML **array-of-tables** `[[mcp_servers]]` entries (`name`, `transport = "stdio" | "http" | "streamable-http"`, `command`/`args`/`[mcp_servers.env]` or `url`/`[mcp_servers.auth]`), agents, and `skill_paths`, plus Skills in `.vibe/skills/<name>/SKILL.md`, `~/.vibe/skills`, and `.agents/skills`, agents, hooks, and plugins. Preserve `user-invocable` vs model-selected flags, check user-vs-plugin MCP shadowing, and exclude approval state.

Official sources: [1](https://docs.mistral.ai/vibe/code/overview) · [2](https://docs.mistral.ai/vibe/code/cli/configuration) · [3](https://docs.mistral.ai/vibe/code/cli/skills) · [4](https://docs.mistral.ai/vibe/code/cli/agents) · [5](https://docs.mistral.ai/vibe/code/cli/plugins)
