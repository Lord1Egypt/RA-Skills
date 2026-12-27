# crush

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Charm Crush** · Evidence: `documented-subset` · Runtime: `not-run`.

Inspect `crushrc` (Bash-based config using `mcp` builtins, with legacy `crush.json` / `.crush.json` and `~/.config/crush/crush.json` deep-merged for compatibility — keep `lsp` servers, provider credentials, and UI prefs separate), context attachments (`AGENTS.md`, `CRUSH.md`, `CLAUDE.md`, `GEMINI.md`, and `.local` variants), and Agent Skills (`SKILL.md`) across default project/global directories (`.agents/skills`, `.crush/skills`, `.claude/skills`, `.cursor/skills`, `~/.config/crush/skills`, and `CRUSH_SKILLS_DIR`, which replaces default global skill directories when set). Patch only the MCP subobject out-of-band.

Official sources: [1](https://github.com/charmbracelet/crush), [2](https://crush.charm.land/integrations/skills/), [3](https://crush.charm.land/reference/environment-variables/)
