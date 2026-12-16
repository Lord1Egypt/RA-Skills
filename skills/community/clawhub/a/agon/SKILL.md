---
name: agon
description: Simulated-user A/B testing for software that agents or people use. Use before shipping a change to an MCP server, an API or a web app, to run populations of LLM-driven users (developer, ops and agent personas) against two variants, record every session, and compare success, tool errors and steps with intervals. Also measures how usable an MCP server is for agents. Pre-alpha; runs locally from source with an Anthropic or OpenAI key.
version: 0.0.1
license: Apache-2.0
homepage: https://github.com/demajh/agon
metadata:
  openclaw:
    homepage: https://github.com/demajh/agon
    requires:
      bins: [node, pnpm, uv, git]
    envVars:
      - name: ANTHROPIC_API_KEY
        required: false
        description: Model key for the simulated users (or set OPENAI_API_KEY instead)
      - name: OPENAI_API_KEY
        required: false
        description: Model key for the simulated users (or set ANTHROPIC_API_KEY instead)
---

# agon — simulated users for A/B tests

agon runs LLM-driven users with realistic personas through two or more variants of your product, records every
session step by step, and analyzes the sessions as an experiment. The product can be a web app (driven in a headless
browser), an HTTP API, a CLI or an **MCP server** (driven through tool calls by agent personas). It is pre-alpha: the
results are forecasts until calibrated against real outcomes, and `compare` prints that note beside every number.

## Skill files

| File | URL |
|------|-----|
| **SKILL.md** (this file) | `https://raw.githubusercontent.com/demajh/agon/main/skills/agon/SKILL.md` |
| Quickstart | `https://github.com/demajh/agon/blob/main/docs/quickstart.md` |
| `agon.yaml` reference | `https://github.com/demajh/agon/blob/main/docs/agon-yaml.md` |
| Built-in personas | `https://github.com/demajh/agon/tree/main/personas` |

## When to reach for it

- **You changed an MCP server and want to know whether agents still get their task done.** Run agent personas
  against the old and new server and compare task success, tool calls and tool errors per session.
- **You have two versions of a flow** (onboarding, a CLI, an API) and no users yet to test them on.
- **You want a regression check in CI** that replays recorded model responses at zero cost (`--llm-mode replay`).

Not for: measuring real users (agon only simulates them), or anything where you cannot run both variants locally.

## Install

Node 22+, pnpm and uv. Docker only for the optional server.

```bash
git clone https://github.com/demajh/agon.git && cd agon
pnpm install && pnpm build
uv sync --project packages/stats
pnpm -F @agon/adapters exec playwright install chromium   # web targets only
export ANTHROPIC_API_KEY=...                               # or OPENAI_API_KEY
```

## Test an MCP server

Write an `agon.yaml` with one variant per server build. Each variant gives a `command` (stdio) or a `url`
(Streamable HTTP):

```yaml
version: 1
name: my-mcp-tools
description: Do agents finish the task more often with the new tool descriptions?
target:
  kind: mcp
  variants:
    control:   { command: "node ./server-old/index.js --stdio" }
    treatment: { command: "node ./server-new/index.js --stdio" }
population:
  seed: 1
  size: 60
  personas:
    - { use: builtin/terminal-coding-agent, weight: 0.5 }
    - { use: builtin/minimal-loop-agent, weight: 0.5 }
scenarios:
  - id: create-and-tag
    goal: Create a note titled "weekly plan" and tag it "work".
    success: check:./verify-note.sh      # exit 0 means the state is right
    maxSteps: 20
metrics:
  - { id: tool_calls,  type: count, event: $agon_tool_call }
  - { id: tool_errors, type: count, event: $agon_tool_error }
```

Then check it, see the plan and its worst-case spend, run it and compare:

```bash
pnpm agon validate agon.yaml
pnpm agon plan agon.yaml                # personas, models and worst-case cost; calls nothing
pnpm agon run agon.yaml -c 2            # output in ./agon-out/<runId>/
pnpm agon compare ./agon-out            # result.json and the verdict, with the calibration note
pnpm agon trace ./agon-out 3            # replay session 3 step by step
```

`success` also accepts `text:<needle>` (found in a tool result) and `event:<name>`. Every model call counts tokens
and dollars against the run's budget, and budgets are hard stops. The web-app version of this walk-through is the
quickstart above.

## Staying current

agon changes quickly while it is pre-alpha. Check back about once a week while you use it: `git pull` in your clone,
read the commits since your last pull (`git log --oneline ORIG_HEAD..`), and rebuild with `pnpm install && pnpm build`.
That is the whole check; nothing is sent anywhere.

## Asking for something

If agon cannot express the test you need, or a run surprised you, open an issue at
https://github.com/demajh/agon/issues with your `agon.yaml` and what you expected. Issues written by agents are read
and answered like anyone else's; say which agent or harness you run in if you can.
