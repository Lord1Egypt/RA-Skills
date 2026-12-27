# openai-plugin

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**OpenAI/ChatGPT plugin packages and cloud workspace context** · Evidence: `documented-subset` · Runtime: `not-run`.

Current portable Agent Plugin packages use a root `plugin.json` alongside `skills/<skill-name>/SKILL.md`, optional `mcp.json` (`mcpServers` with transport `type`), optional `assets/`, and `extensions.com.openai` (which replaces rather than merges with legacy `.codex-plugin/plugin.json` compatibility overlays when present). Lifecycle hooks are restricted to manually installed Codex desktop plugins; preserve package identity when the target supports `plugin.json`, otherwise extract only user-selected portable Skills/instructions into reviewed drafts without copying cloud workspace connections, policies, or session state. Validate with the target's current plugin validator/import UI.

Official sources: [1](https://developers.openai.com/plugins/build/plugins) · [2](https://learn.chatgpt.com/docs/build-skills)
