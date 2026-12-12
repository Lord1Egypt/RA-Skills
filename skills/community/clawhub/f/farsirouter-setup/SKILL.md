---
name: farsirouter-setup
description: Connect an AI coding tool to FarsiRouter (farsirouter.ir), the AI API platform paid in Toman. Use when the user wants to run Claude Code, Codex CLI, OpenCode, Cursor, Aider, Cline, Roo Code, Kilo Code, Continue or any OpenAI-compatible tool on FarsiRouter, or asks to set a FarsiRouter API key, base URL or model id, or when a tool already pointed at FarsiRouter returns 401, 402, 404 or 429.
---

# Connect a tool to FarsiRouter

FarsiRouter gives one API key access to hundreds of AI models through two compatible APIs. A tool that lets you change its base URL works with it.

| What | Value |
| --- | --- |
| OpenAI-compatible base URL | `https://api.farsirouter.ir/v1` |
| Anthropic-compatible base URL | `https://api.farsirouter.ir/anthropic` (no `/v1`; the SDK adds it) |
| API key | starts with `sk-fr-`, created at https://farsirouter.ir/keys, shown once |
| Model list with live prices | `GET https://api.farsirouter.ir/v1/models` (public, no key) |
| Suggested env var for the key | `FARSIROUTER_API_KEY` |

## Steps

1. Find out which tool the user wants to connect. If they did not say, look for its config in the project and home directory (`.claude/`, `~/.codex/config.toml`, `opencode.json`, `.aider.conf.yml`, `~/.continue/`) and ask when more than one is present.
2. Get the key into the environment without reading it back. Ask the user to create one key per tool at https://farsirouter.ir/keys and to set it themselves, or write it only to a file that is not committed (`~/.claude/settings.json`, `.env` listed in `.gitignore`). Never print the key, never put it in a file tracked by Git.
3. Choose model ids. Ids are flat catalogue ids such as `claude-sonnet-4.6` or `deepseek-v4-flash`. Check every id you write against `GET https://api.farsirouter.ir/v1/models` (or the `search_models` tool of the FarsiRouter MCP server when it is connected). Dated provider names such as `claude-sonnet-4-5-20250929` are not in the catalogue and return 404. For a coding agent pick a model whose `supported_features` include `tools`.
4. Write the config for that tool from [references/tools.md](references/tools.md). Keep the user's other settings; change only the provider, base URL, key source and model fields.
5. Test with the tool's own one-shot command from the reference (for example `claude -p "Reply with exactly the word: pong"`). A test request costs a fraction of a cent from the wallet, so say so before running it.
6. Tell the user what you changed, which file holds it, and how to switch back.

## When it fails

| Response | Cause | Fix |
| --- | --- | --- |
| 401 `auth_error` / `authentication_error` | Key missing, malformed or revoked | Check the env var is set in the shell that runs the tool; create a new key |
| 402 `billing_error` | Wallet balance cannot cover the request | Top up at https://farsirouter.ir/wallet, or lower `max_tokens` |
| 403 `permission_error` | Key limited to other models or IPs, or blocked account | Use an allowed model, or another key |
| 404 `model_not_found` / `not_found_error` | The id is not in the catalogue | Take the exact id from `/v1/models` |
| 429 `rate_limit_error` | Per-key requests per minute exceeded | Wait `retryAfter` seconds; most tools retry on their own |
| 502, 503, 504 | Provider or service temporarily unavailable | Retry with backoff, or pick another model |

Claude Code still using a Claude account instead of the key: set `ANTHROPIC_API_KEY` to an empty string, run `/logout`, start again, and check `/status`.

## Current guides

The guides at https://farsirouter.ir/docs/integrations are the source for this skill and are updated first. Each tool has a page: `cli`, `claude-code`, `opencode`, `codex`, `vscode`, `cursor`, `aider`, `sdks`, `chat-apps`, `n8n`, `mcp`. The pages are in Persian. With the FarsiRouter MCP server connected, `read_doc` with the slug `integrations/<name>` returns the page as Markdown.

Answer the user in the language they write in.
