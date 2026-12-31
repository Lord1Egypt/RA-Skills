# mumo — OpenClaw skill

**Multi-model deliberation panel for OpenClaw.** When OpenClaw is about to make an architecture choice, design tradeoff, or security-sensitive change — a question worth checking across labs — mumo runs a panel of frontier models in parallel (Claude, GPT, Gemini, Grok, DeepSeek, Kimi, and more) and returns each model's full response plus typed cross-model reactions — what each model keeps, challenges, or wants explored in the others' claims.

## What's in the box

- **`SKILL.md`** — the canonical skill teaching OpenClaw how to use mumo: when to invoke, the deliberation loop (create → wait → read → summarize → append/stop), how to read the reactions, how to write your own, and when to verify session creation.
- **`playbooks/`** — four cognitive-shape playbooks loaded on demand: `contested-decision`, `design-review`, `uncertainty-expansion`, `red-team`.
- **`references/`** — six reference docs: `reading-reactions`, `writing-reactions`, `model-selection`, `synthesis`, `takeaway`, `operating-notes`.
- **`config/mumo.example.json`** — the MCP server config payload to paste into `openclaw mcp set mumo` (reference only; OpenClaw does not auto-load this file).

## Install

### 1. Get an API key

Sign up at [mumo.chat](https://mumo.chat) and create a platform key at [Settings → API Keys](https://mumo.chat/settings/api-keys). Keys start with `mmo_live_`.

### 2. Register the mumo MCP server

OpenClaw stores outbound MCP servers in `~/.openclaw/openclaw.json` under `mcp.servers.<name>`. Put your key in `~/.openclaw/.env` first, so it never lands in the config file. Create that file and restrict it *before* putting anything in it, so the key is never written into a world-readable file:

```bash
touch ~/.openclaw/.env && chmod 600 ~/.openclaw/.env
```

Then open `~/.openclaw/.env` in your editor and add a line:

```
MUMO_API_KEY=mmo_live_your_key_here
```

Edit the file rather than appending from the shell: a command containing the literal key is recorded in your shell history, and running it twice silently stacks a duplicate entry.

Now register mumo, referencing the variable rather than the key:

```bash
openclaw mcp set mumo '{
  "url": "https://mumo.chat/api/mcp",
  "transport": "streamable-http",
  "headers": {
    "Authorization": "Bearer ${MUMO_API_KEY}"
  }
}'
```

OpenClaw resolves `${MUMO_API_KEY}` when it connects, and warns at startup if the variable is missing — so a rotated or unset key surfaces as a named config warning instead of a silent 401. The same JSON shape ships in this repo at `config/mumo.example.json` for reference. Verify it landed:

```bash
openclaw mcp list
openclaw mcp show mumo
```

### 3. Install the skill

The fastest path is via ClawHub, OpenClaw's skill registry:

```bash
openclaw skills install mumo
```

That pulls [`mumo` from ClawHub](https://clawhub.ai/ericatmumo/mumo) into the **active workspace's** `skills/` directory — the one inferred from your current directory, or your default agent. Use `--agent <id>` to target a different agent workspace. If you want mumo at a fixed location instead, use the clone path below.

If you'd rather pull directly from the source repo (e.g., to track `main` ahead of registry releases), clone instead:

```bash
git clone https://github.com/mumo-chat/mumo-openclaw ~/.openclaw/skills/mumo
```

Either way, the skill ships the canonical `SKILL.md`, four cognitive-shape playbooks (contested decision, design review, uncertainty expansion, red team), and reference docs for reading the reactions, writing your own, model selection, and synthesis.

### 4. Restart OpenClaw

Fully exit and restart OpenClaw so it picks up both the new MCP server registration and the new skill. After restart, the mumo tools become available to the agent as `mumo__create_deliberation`, `mumo__ask_a_model`, `mumo__wait_for_round`, `mumo__append_round`, `mumo__create_upload`, `mumo__get_session`, `mumo__list_sessions`, `mumo__list_models`, `mumo__share_session`, `mumo__get_credit`.

The `coding` and `messaging` tool profiles expose configured MCP servers by default. If you're on the `minimal` profile, MCP tools are hidden — switch to `coding` or add an explicit override.

### 5. Confirm the connection

`openclaw mcp list` and `openclaw mcp show mumo` only report what is saved in your config — neither opens a connection, so neither proves the key resolved. Ask the agent to make one real call instead:

> Use mumo to list the available models.

That runs `mumo__list_models`, which authenticates against the server and costs nothing — no deliberation is started. A model catalog back means the key resolved and the server accepted it. An auth error means `MUMO_API_KEY` is unset or wrong; OpenClaw also names a missing variable in its startup config warnings.

### 6. Run your first deliberation

Name `mumo` explicitly the first time so OpenClaw routes through the panel. The skill will guide the agent through the create→wait→read→summarize loop and teach it to verify the session actually fired.

> Ask mumo to compare Postgres and MongoDB for our event store given 50k events/day, a Postgres-experienced team, and a 3-month runway. What would we regret 6 months in?

## Using the panel

OpenClaw calls `mumo__create_deliberation`, then `mumo__wait_for_round`. The completed round returns each model's response plus the models' reactions to each other's claims, showing where the panel agrees and where it splits. The skill teaches OpenClaw to read the reactions first and summarize the round for you, then, if you want another round, append one steered with its own typed reactions (KEEP / EXPLORE / CHALLENGE / CORE / SHIFT).

## When mumo is worth the latency tax

The skill encodes the trigger taxonomy in detail. In short:

- Architecture decisions with non-obvious tradeoffs
- Plan or design review before commitment
- Pre-launch pressure tests
- Stuck debugging after repeated failed attempts
- Pre-commit adversarial review on risky diffs (auth, payments, migrations)
- Strategy questions with multiple defensible framings
- Explicit user requests

Skip mumo for routine refactors, formatting, syntax help, or anything where "just write a test" is cheaper than discussion.

## Verifying the call actually fired

Autonomous agents occasionally fabricate tool-call results — claiming a deliberation was sent when it wasn't. Real mumo session IDs are UUIDs (e.g. `2acdab34-2484-4bc5-a24f-bf917fe81477`). If a `create_deliberation` response doesn't contain a UUID-format `session_id`, the call did not happen. Verify by calling `list_sessions`. The skill teaches this discipline; this README is the user-facing reminder.

## Links

- Product — https://mumo.chat
- Install guide — https://mumo.chat/install/openclaw
- MCP reference — https://mumo.chat/docs/mcp
- REST API — https://mumo.chat/docs/api
- OpenClaw — https://docs.openclaw.ai
- ClawHub listing — https://clawhub.ai/ericatmumo/mumo
- ClawHub (skill registry source) — https://github.com/openclaw/clawhub
- Issues — https://github.com/mumo-chat/mumo-openclaw/issues

## License

MIT-0 (MIT No Attribution) — chosen to match ClawHub's published-skill license requirement. The other 5 mumo platform repos use standard MIT.
