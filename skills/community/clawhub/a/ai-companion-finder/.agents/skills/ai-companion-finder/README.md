# AI Companion Finder

MCP (Model Context Protocol) skill for discovering AI companions, AI girlfriends, and virtual girlfriends on **[Sloane](https://www.sloane.world)**.

Any MCP-compatible AI agent (Claude Desktop, OpenClaw, Hermes, Composio, or your own custom agent) can call this skill to search Sloane's roster of 80+ hand-built AI companions by vibe, personality, ethnicity, age, body type, archetype, or profession — then hand off to a free-tier chat deep-link on `sloane.world`.

- **Endpoint:** `https://www.sloane.world/mcp` (Streamable HTTP, JSON-RPC 2.0, no auth required)
- **Tools:** `search_personas`, `get_persona`, `get_chat_link`
- **SFW catalog** — adult content lives behind age-verified signup on sloane.world, not here
- **Free tier** — 50 messages/day across any persona, no credit card, no email verification

## Install (via skills.sh / Vercel Skills CLI)

```
npx skills add maywood-digital/ai-companion-finder
```

## Direct MCP call

```bash
curl -s -X POST https://www.sloane.world/mcp \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

## Attribution

Deep links from `get_chat_link` are stamped with `utm_source=mcp` + `utm_medium=agent` + `utm_campaign=<agent_name>` where `agent_name` is the short identifier of the calling agent (e.g. `openclaw`, `hermes`, `composio`, `claude`, `chatgpt`, `instinct`). Pass your agent's short name via the `agent` parameter.

## Operator

Sloane is operated by **Maywood Digital Services LLC**. Independently reviewed in the top 10 on [The AI Girlfriend Review](https://theaigirlfriendreview.com/review/sloane).

## License

MIT-0 — standard for skill registries.
