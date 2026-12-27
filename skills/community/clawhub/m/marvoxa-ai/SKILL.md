---
name: marvoxa-ai
description: Connect and use Marvoxa AI, the AI business suite (Brain, Autopilot, Customer Agents, Voice Studio), from OpenClaw. Use when someone wants to work in their Marvoxa AI account.
---

# Marvoxa AI

Marvoxa AI is an AI business suite: Brain (the company's knowledge), Autopilot (workflows that run from triggers), Customer Agents (AI agents that answer the business's customers on the website, messaging apps, phone and email) and Voice Studio.

## Connect

The person needs a Marvoxa AI account (https://ai.marvoxa.com). Add the server, then sign in with that account in the browser window that opens:

```
openclaw mcp add marvoxa-ai --url https://ai-api.marvoxa.com/mcp --transport streamable-http
openclaw mcp login marvoxa-ai
openclaw mcp doctor marvoxa-ai --probe
```

Always pass `--transport streamable-http`. The connection acts as the signed-in person, with their team role's access.

## Use

1. Call `account_overview` first to see whose account this is, their role and what this connection may do.
2. For questions about the business itself (products, prices, policies), call `search_knowledge` and answer from the passages it returns.
3. For conversations, leads, agents and autopilots, use the named tools. For anything else in the console, call `find_actions`, then `read_console` or `change_console`.
4. Before any change, say exactly what will change and wait for a yes. Before `reply_to_customer`, show the exact reply.
5. Payments, plans, API keys and sign-in settings are only in the console at https://ai.marvoxa.com/portal.
6. When something isn't possible, point to Feedback in the console's top bar or support@marvoxa.com, with a short message ready to paste.
