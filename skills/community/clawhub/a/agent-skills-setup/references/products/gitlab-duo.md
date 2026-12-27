# gitlab-duo

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**GitLab Duo IDE, CLI, web and agent flows** · Evidence: `documented-subset` · Runtime: `not-run`.

Check GitLab's per-surface customization table: hierarchical `AGENTS.md` (user path respects `GLAB_CONFIG_DIR` / XDG / Windows `%APPDATA%`), `.gitlab/duo/chat-rules.md`, project `skills/<name>/SKILL.md` or `.agents/skills/<name>/SKILL.md` (`.agents/skills/` wins on name collisions), user skills in `~/.gitlab/duo/skills/` or `~/.agents/skills/` (CLI `GITLAB_ENABLE_GLOBAL_SKILLS=true` / 19.0+), `.gitlab/duo/mcp.json` / `~/.gitlab/duo/mcp.json` (`mcpServers`, outbound MCP client distinct from GitLab's MCP server), `.agents/agents/*.md` subagents, and executable YAML flows.

Official sources: [1](https://docs.gitlab.com/user/duo_agent_platform/customize/) · [2](https://docs.gitlab.com/user/duo_agent_platform/customize/agent_skills/) · [3](https://docs.gitlab.com/user/duo_agent_platform/customize/agents_md/) · [4](https://docs.gitlab.com/user/gitlab_duo/model_context_protocol/mcp_clients/)
