# deepseek-harness

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**DeepSeek Harness (`dsh`)** · Evidence: `discovery-required` · Runtime: `not-run`.

DeepSeek Harness (`@deepseek-ai/dsh`, Cordis plugin-based CLI/Web UI/desktop agent harness) does not publicly document its local filesystem state, home/agent directories, profile layout, YAML config/patch files, MCP client package name, or session/credential storage paths in the cited official sources. Treat local paths, environment variables, and migration exclusions as discovery-required rather than fixed before running host discovery (note that the repository includes `.agents/` and `.claude/` directories in source checkouts, and `AGENTS.md` / `CLAUDE.md` project files, without a corroborated `$DSH_HOME`, `~/.dsh`, `profiles/`, `settings.yaml`, `cordis.patch.yml`, `@deepseek-ai/dsh-mcp-client`, `sessions/`, or `.credentials.yaml` contract).

Official sources: [1](https://www.deepseek.com/en/harness/) · [2](https://github.com/deepseek-ai/deepseek-harness)
