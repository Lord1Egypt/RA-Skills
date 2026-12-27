# codebuddy-ide

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**CodeBuddy IDE and IDE plugins** · Evidence: `documented-subset` · Runtime: `not-run`.

Inventory `.codebuddy/skills`, `.codebuddy/rules` (`RULE.mdc` / `*.md`), `.codebuddy/commands`, `.codebuddy/agents`, hooks, MCP (`~/.codebuddy/mcp.json` and `.codebuddy/mcp.json`), and IDE Memory (built-in profile: `codebuddy-ide`). Supported hook events and generated Memory differ from CodeBuddy CLI: inspect the installed IDE build and local/remote extension host, exclude auto-generated Memory and auth tokens, and preserve rule file-scope triggers.

Official sources: [1](https://www.codebuddy.cn/docs/ide/Features/Hooks) · [2](https://www.codebuddy.cn/docs/ide/User-guide/Memory) · [3](https://www.codebuddy.cn/docs/ide/release-notes/release-notes)
