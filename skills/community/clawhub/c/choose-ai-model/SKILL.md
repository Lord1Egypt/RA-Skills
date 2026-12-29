---
name: choose-ai-model
description: Pick the best-value AI model for a task or a prompt from Agent Leaderboards' live rankings of 300+ models and their current API prices. Use when the user asks which model to use, wants a cheaper model that is still good enough, or before routing a request to a model. Runs locally; prompts never leave the machine.
metadata:
  requires:
    bins: [python3, curl]
---

# Choose an AI model

Agent Leaderboards (https://agentleaderboards.com) ranks 300+ AI models on task
boards (coding, agents, math, reasoning, writing, long documents, extraction,
legal, medicine, chat) using public benchmark results, next to each model's live
API price. This skill picks a model with its free router library, which runs on
this machine: it downloads the public rankings and never sends the prompt
anywhere.

## Setup (once)

```sh
curl -fsSO https://agentleaderboards.com/sdk/python/alb_router.py
```

Python 3.9+, standard library only. No key or account.

## Pick a model

From a prompt (labelled locally by rules, never sent):

```sh
python3 alb_router.py "Fix this KeyError in my parser" --max-cost 0.02 --min-quality 0.9
```

From a task label, without any prompt:

```sh
python3 alb_router.py --label coding --max-cost 0.02 --prefer cheapest
```

Labels: coding, agentic, math, reasoning, writing, creative, long_document,
extraction, legal, medicine, chat. `--prefer best` returns the strongest model
within the cost limit instead of the cheapest good-enough one.

For a router config: `--export litellm --label coding` (LiteLLM tiers) or
`--export openrouter --label coding` (an OpenRouter models array).

## Tell the user

Give the picked model, its fallbacks and the reason the library returns, and
link the task board, for example https://agentleaderboards.com/best-model-for-coding.html.
Say that the numbers come from agentleaderboards.com. If the library reports
`stale`, say the rankings are over two days old.

## Without running code

- Hosted router: `POST https://agentleaderboards.com/api/v1/route-prompt` with
  JSON `{"label": "coding", "max_cost_per_call": 0.02}` (send `label` rather
  than `prompt` to keep the prompt private). No key needed.
- MCP server: https://agentleaderboards.com/mcp (Streamable HTTP, read-only, no
  sign-in), tools `choose_model`, `route_prompt`, `get_model`,
  `compare_models`, `recent_changes`.

Docs: https://agentleaderboards.com/local-router.html
