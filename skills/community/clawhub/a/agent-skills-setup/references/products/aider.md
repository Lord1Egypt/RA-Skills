# aider

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Aider** · Evidence: `documented-subset` · Runtime: `not-run`.

Aider does **not** auto-load `CONVENTIONS.md`, Agent Skills (`SKILL.md`), or MCP servers natively: convention files must be bound via `read: [CONVENTIONS.md]` in `.aider.conf.yml` (loaded from home, git repo root, and current directory in priority order) or `--read` / `/read-only`. Migrate rules into a read-only convention Markdown file and add its `read:` entry surgically while excluding `.aider.chat.history.md`, `.aider.input.history`, caches, and API keys in `.aider.conf.yml` or `.env` unless requested.

Official sources: [1](https://aider.chat/docs/usage/conventions.html) · [2](https://aider.chat/docs/faq.html) · [3](https://aider.chat/docs/config/aider_conf.html)
