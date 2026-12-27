# minimax-code

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**MiniMax Code CLI (`mcode`, v0.8.5) and separately identified desktop/cloud products** · Evidence: `documented-subset` · Runtime: `not-run`.

`MiniMax-AI/minimax-code` provides a local coding CLI (`~/.minimax`, named profiles under `~/.minimax-<profile>`, or `MINIMAX_DATA_DIR`/`MAVIS_DATA_DIR`), `AGENTS.md` project guidance (`mcode init .`), `SKILL.md` discovery (`~/.agents/skills/`, `~/.minimax/skills/`, and workspace equivalents), Plugin V1 + Hooks, and MCP configs (`~/.minimax/mcp.json` and workspace-root `.mcp.json` using `stdio`, `http`, `streamable-http`, `sse`, and `${VAR}` interpolation); keep desktop/cloud MiniMax products separate. Exclude provider auth/session state and verify supported categories against the installed CLI build.

Official sources: [1](https://github.com/MiniMax-AI/minimax-code), [2](https://github.com/MiniMax-AI/minimax-code/blob/main/docs/examples.md), [3](https://github.com/MiniMax-AI/minimax-code/blob/main/packages/local-runtime-v2/docs/project-mcp.md)
