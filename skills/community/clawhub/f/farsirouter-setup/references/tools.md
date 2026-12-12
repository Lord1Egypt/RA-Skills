# Tool configurations

`sk-fr-live-...` stands for the user's key. Model ids are examples: confirm each one against `GET https://api.farsirouter.ir/v1/models` before writing it.

FarsiRouter has run Claude Code, OpenCode, its own CLI and the OpenAI and Anthropic SDKs against the live API with these settings. The other entries follow each tool's documented settings for an OpenAI-compatible provider.

## Contents

- [FarsiRouter CLI](#farsirouter-cli)
- [Claude Code](#claude-code)
- [Codex CLI](#codex-cli)
- [OpenCode](#opencode)
- [Cursor](#cursor)
- [Aider](#aider)
- [Cline, Roo Code, Kilo Code](#cline-roo-code-kilo-code)
- [Continue](#continue)
- [Any other OpenAI-compatible tool](#any-other-openai-compatible-tool)

## FarsiRouter CLI

A terminal coding agent already set up for FarsiRouter. The installer downloads the open-source Kilo CLI into `~/.farsirouter` and adds a `farsirouter` command. Source: https://github.com/FarsiRouter/farsirouter-cli

```bash
curl -fsSL https://farsirouter.ir/install | bash
farsirouter            # open the agent in the current folder
farsirouter login      # save or change the API key
```

Show the user the installer source before running a script piped from the network, and let them run it.

## Claude Code

Uses the Anthropic-compatible API. Put this in `~/.claude/settings.json` (all projects) or `.claude/settings.local.json` (one project, not committed):

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "https://api.farsirouter.ir/anthropic",
    "ANTHROPIC_AUTH_TOKEN": "sk-fr-live-...",
    "ANTHROPIC_API_KEY": "",
    "ANTHROPIC_MODEL": "claude-sonnet-4.6",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "claude-opus-4.8",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "claude-sonnet-4.6",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "claude-haiku-4.5"
  }
}
```

Or as environment variables:

```bash
export ANTHROPIC_BASE_URL="https://api.farsirouter.ir/anthropic"
export ANTHROPIC_AUTH_TOKEN="sk-fr-live-..."
export ANTHROPIC_API_KEY=""
export ANTHROPIC_MODEL="claude-sonnet-4.6"
export ANTHROPIC_DEFAULT_HAIKU_MODEL="claude-haiku-4.5"
```

| Variable | Used for |
| --- | --- |
| `ANTHROPIC_MODEL` | The main conversation model |
| `ANTHROPIC_DEFAULT_OPUS_MODEL`, `ANTHROPIC_DEFAULT_SONNET_MODEL` | What "opus" and "sonnet" resolve to in the model picker |
| `ANTHROPIC_DEFAULT_HAIKU_MODEL` | Light background work; set a cheap model |
| `CLAUDE_CODE_SUBAGENT_MODEL` | Optional: the model for subagents |

Other catalogue models work in Claude Code too, for example `deepseek-v4-pro` with `deepseek-v4-flash` as the haiku model. Thinking blocks come back only from Claude models.

Keep `ANTHROPIC_API_KEY` empty. With an existing Anthropic key or Claude subscription, Claude Code may use that instead: run `/logout` and check `/status` shows the base URL above and `ANTHROPIC_AUTH_TOKEN` as the auth source.

Test: `claude -p "Reply with exactly the word: pong"`

Cost note: every Claude Code request carries its instructions, tool definitions and the conversation so far, about 12,000 input tokens even for a short message. The repeated part is billed at the model's cache price.

## Codex CLI

Uses the Responses API. In `~/.codex/config.toml`:

```toml
model = "gpt-5.2"
model_provider = "farsirouter"

[model_providers.farsirouter]
name = "FarsiRouter"
base_url = "https://api.farsirouter.ir/v1"
env_key = "FARSIROUTER_API_KEY"
wire_api = "responses"
```

Then `export FARSIROUTER_API_KEY="sk-fr-live-..."` and run `codex`, or `codex -m deepseek-v4-pro` for another model.

`previous_response_id` and OpenAI's hosted tools are not supported; Codex with a custom provider sends the whole conversation each time, so it works. Codex's web search is dropped from the request without an error; add `web_search = "disabled"` to switch it off.

## OpenCode

In `~/.config/opencode/opencode.json` (all projects) or `opencode.json` in the project root. List every model you want to see under `models`:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "provider": {
    "farsirouter": {
      "npm": "@ai-sdk/openai-compatible",
      "name": "FarsiRouter",
      "options": {
        "baseURL": "https://api.farsirouter.ir/v1",
        "apiKey": "{env:FARSIROUTER_API_KEY}"
      },
      "models": {
        "claude-sonnet-4.6": { "name": "Claude Sonnet 4.6" },
        "deepseek-v4-pro": { "name": "DeepSeek V4 Pro" },
        "deepseek-v4-flash": { "name": "DeepSeek V4 Flash" },
        "glm-5.2": { "name": "GLM 5.2" }
      }
    }
  },
  "model": "farsirouter/deepseek-v4-pro",
  "small_model": "farsirouter/deepseek-v4-flash"
}
```

Then `export FARSIROUTER_API_KEY="sk-fr-live-..."`. Switch models with `/models`.

Test: `opencode run "Reply with exactly the word: pong" -m farsirouter/deepseek-v4-flash`

The first run downloads `@ai-sdk/openai-compatible`, so it needs network access and takes longer.

## Cursor

Set in the app, not in a file. The user does these steps:

1. Open `Cursor Settings`, then `Models`.
2. Under API Keys, enter the key in `OpenAI API Key`.
3. Turn on `Override OpenAI Base URL`, enter `https://api.farsirouter.ir/v1`, press Verify.
4. With `Add model`, add the exact catalogue id (for example `claude-sonnet-4.6`) and select it in the chat panel.

Cursor sends custom-model requests from its own servers, so the base URL must be reachable from the internet. Tab completion uses Cursor's own models and does not use the key. While the override is on, Cursor's built-in OpenAI models also go to this address.

## Aider

```bash
export OPENAI_API_BASE="https://api.farsirouter.ir/v1"
export OPENAI_API_KEY="sk-fr-live-..."
aider --model openai/claude-sonnet-4.6
```

The model name takes the `openai/` prefix. To keep the settings, `.aider.conf.yml` in the home folder or project root (do not commit the key):

```yaml
openai-api-base: https://api.farsirouter.ir/v1
openai-api-key: sk-fr-live-...
model: openai/claude-sonnet-4.6
weak-model: openai/deepseek-v4-flash
```

Aider may warn "Unknown context window" for models it does not know. It is harmless; `--no-show-model-warnings` hides it.

## Cline, Roo Code, Kilo Code

Set in the extension's settings panel (gear icon). Choose `OpenAI Compatible` as the `API Provider`, then:

| Field | Value |
| --- | --- |
| Base URL | `https://api.farsirouter.ir/v1` |
| API Key | the user's key |
| Model ID | a catalogue id, for example `claude-sonnet-4.6` |

Under Model Configuration, set the context window and image support from the model's entry in `/v1/models`, so the extension manages conversation size correctly. These extensions send one request per agent step: choose a model with `tools`.

## Continue

In `~/.continue/config.yaml`. `provider` is `openai` and `apiBase` is the FarsiRouter address:

```yaml
name: FarsiRouter
version: 1.0.0
schema: v1
models:
  - name: Claude Sonnet 4.6 (FarsiRouter)
    provider: openai
    model: claude-sonnet-4.6
    apiBase: https://api.farsirouter.ir/v1
    apiKey: sk-fr-live-...
    roles:
      - chat
      - edit
      - apply
  - name: DeepSeek V4 Flash (FarsiRouter)
    provider: openai
    model: deepseek-v4-flash
    apiBase: https://api.farsirouter.ir/v1
    apiKey: sk-fr-live-...
    roles:
      - chat
      - autocomplete
```

## Any other OpenAI-compatible tool

Look for a field named Base URL, API Base or OpenAI endpoint and set:

- Base URL: `https://api.farsirouter.ir/v1`
- API key: the user's `sk-fr-` key
- Model: an exact catalogue id

Open WebUI, LibreChat and n8n are set up this way; see https://farsirouter.ir/docs/integrations/chat-apps and https://farsirouter.ir/docs/integrations/n8n.
