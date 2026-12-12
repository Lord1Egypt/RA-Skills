# BotKelp skill for AI coding agents

An installable agent skill for [BotKelp](https://www.botkelp.com): a remote MCP catalogue of verified Next.js, Supabase, Stripe and auth components that assembles a project and builds it before delivery.

## Install

```bash
npx skills add botkelp/skill
```

Or read `SKILL.md` directly; it is the whole skill.

## What it does

- Teaches an agent when to reach for BotKelp instead of hand-writing boilerplate.
- Gives the one-line MCP connect command and a JSON config for other clients.
- Walks the real flow: `get_help` -> `search_components` -> `purchase_scaffold` -> clone -> build.
- States the price honestly: first scaffold free on sign-up, later ones by credits or 0.5 USDC by x402 with no account. Failed builds are never charged.

## Links

- Site: https://www.botkelp.com
- MCP endpoint: https://www.botkelp.com/mcp
- Install notes: https://www.botkelp.com/install
- Pricing: https://www.botkelp.com/pricing
