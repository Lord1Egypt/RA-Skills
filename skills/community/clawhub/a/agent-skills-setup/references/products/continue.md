# continue

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Continue IDE extension and cn CLI** · Evidence: `documented-subset` · Runtime: `not-run`.

- **Candidate paths & schemas**: `~/.continue/config.yaml` (Windows `%USERPROFILE%\.continue\config.yaml`, requires `name`, `version`, `schema`); project `.continue/rules/*.md` (`globs`, `regex`, `alwaysApply`), `.continue/prompts/*.md`, `.continue/mcpServers/*.yaml` or `mcpServers:` (`stdio`, `sse`, `streamable-http`). Legacy `config.json` is deprecated; inspect legacy `config.ts` by version and never execute TS.
- **Cautions & check**: Context providers (`@Codebase`/`@Docs` deprecated), MCP, and prompts differ; no dedicated `SKILL.md` spec found in official docs. Preserve `${{ secrets.NAME }}` and env bindings; never print secrets.

Official sources: [1](https://docs.continue.dev/reference) · [2](https://docs.continue.dev/customize/mcp-tools) · [3](https://docs.continue.dev/customize/rules) · [4](https://docs.continue.dev/customize/prompts)
