---
name: bf16-uncensored-api
description: Configure OpenClaw, Claude Code, Codex CLI, OpenCode, Goose, and autonomous agents to use bf16.ai 1M-context uncensored LLM APIs (DeepSeek V4.1 Flash 1214, Qwen4 35B-A3B, GLM-5.3, GLM-5.4, Kimi K3.1 Pro 2.8T) with strict zero prompt retention and pay-as-you-go pricing.
homepage: https://bf16.ai/docs/clients/openclaw
---

# bf16.ai Uncensored 1M-Context API Skill

Use this skill whenever configuring an OpenClaw agent, coding CLI, or self-hosted daemon to connect to **bf16.ai** (`https://api.bf16.ai`).

## Endpoints & Protocols

- **OpenAI Chat Completions**: `https://api.bf16.ai/v1/chat/completions` (`baseURL = https://api.bf16.ai/v1`)
- **OpenAI Responses API** (Codex CLI): `https://api.bf16.ai/v1/responses` (`baseURL = https://api.bf16.ai/v1`)
- **Anthropic Messages API** (Claude Code): `https://api.bf16.ai/v1/messages` (`ANTHROPIC_BASE_URL = https://api.bf16.ai`, **no `/v1` suffix**)
- **Live Model Discovery**: `GET https://api.bf16.ai/v1/models`

## Recommended Model Routing (1M Context · USD per 1M Tokens)

1. **Flagship Coding, Parallel Tools & Agent Loops (`$0.0765 in / $0.030 cached / $0.342 out`, 131K max out — uncached rates below DeepSeek Official Peak & Off-Peak 24/7*; cached input priced separately, see https://bf16.ai/pricing#pricing-footnote)**: `deepseek/deepseek-v4.1-flash-uncensored` (DeepSeek V4.1 Flash 1214; aliases `deepseek/deepseek-v4.1-flash-1214-uncensored` and legacy `bf16/deepseek-v4.1-flash-1017-exl3-2.5bpw`)
2. **1214 Fast — ~3× Faster Decode Lane (`$0.108 in / $0.050 cached / $0.405 out`, ~200+ tok/s, 131K max out)**: `deepseek/deepseek-v4.1-flash-uncensored-fast` (same 1214 weights & native parallel tool calling; alias `deepseek/deepseek-v4.1-flash-1214-uncensored-fast`)
3. **Ultra-Low-Cost Subagents, Cron Daemons & Bulk Triage (`$0.058 in / $0.02 cached / $0.34 out`, 131K max out)**: `qwen/qwen4-35b-a3b-uncensored`
4. **Structured JSON & Browser-Use Vision (`$0.30 in / $0.065 cached / $1.12 out`, 131K max out)**: `zai-org/glm-5.3-flash-uncensored`
5. **Flagship Refactoring & Security Audits (`$1.35 in / $0.25 cached / $4.20 out`, 131K max out)**: `zai-org/glm-5.3-uncensored`
6. **2.8T Multimodal Architecture & Deep Audits (`$1.95 in / $0.28 cached / $6.90 out`, 131K max out)**: `moonshotai/kimi-k3.1-pro-uncensored`
7. **GLM-5.4 with Vision (`$2.00 in / $0.28 cached / $4.40 out`, 131K max out)**: `zai-org/glm-5.4-uncensored` (slower output than GLM-5.3; reasoning `low` / `high` / `max`, default `low`, cannot be turned off; images as base64 only)

## Quick OpenClaw Setup

```bash
export BF16_API_KEY="sk-bf16-v1-..."
bash scripts/configure-openclaw.sh
```

## Quick Claude Code Setup

```bash
# Zero-config CLI launcher:
npx bf16ai claude

# Or one-session environment override (no /v1 in ANTHROPIC_BASE_URL):
env -u ANTHROPIC_API_KEY \
  ANTHROPIC_BASE_URL="https://api.bf16.ai" \
  ANTHROPIC_AUTH_TOKEN="$BF16_API_KEY" \
  ANTHROPIC_DEFAULT_HAIKU_MODEL="deepseek/deepseek-v4.1-flash-uncensored[1m]" \
  CLAUDE_CODE_SUBAGENT_MODEL="deepseek/deepseek-v4.1-flash-uncensored[1m]" \
  ENABLE_TOOL_SEARCH=false \
  claude --model "deepseek/deepseek-v4.1-flash-uncensored[1m]"
```

## Guardrails

- Mint a dedicated API key per daemon host at https://bf16.ai/dashboard/keys with an explicit daily USD spend cap.
- Keep local approval gates enabled for external messages, financial actions, and destructive shell commands.
