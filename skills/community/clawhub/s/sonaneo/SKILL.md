---
name: sonaneo
description: Phone businesses for the user (bookings, quotes, appointments, order follow-ups) through Sonaneo's remote MCP server, and report back.
homepage: https://sonaneo.com/en/docs/skill
metadata: {"openclaw": {"emoji": "📞", "homepage": "https://sonaneo.com/en/docs/skill"}}
---

# Sonaneo: calls businesses for you

Sonaneo places phone calls to businesses on the user's behalf: book a table, ask for a quote, request an appointment
or follow up on an order. Sonaneo's voice agent always introduces itself as an AI calling on the user's behalf and
says the call is transcribed (and that it is recorded, when it is recorded). When the call ends you get a summary, the
agreements and next steps (and the full transcript, if you ask for it).

Sonaneo only calls businesses: no telemarketing, no sales calls and no calls to private individuals. Availability depends
on the country, and some numbers can't be called (for example, mobile lines in the US).

## Connect (once)

Sonaneo is a remote MCP server over streamable HTTP with OAuth. Add it and sign in:

```bash
openclaw mcp add sonaneo --url https://sonaneo.com/mcp/agentes --transport streamable-http
openclaw mcp login sonaneo
openclaw mcp doctor sonaneo --probe
```

The user signs in (or creates an account) on sonaneo.com and chooses what the connection may do. Plans, balance and
billing are managed on sonaneo.com, never from the agent.

## When to use it

Use Sonaneo when the user asks you to call a business: a restaurant, a garage, a clinic, a shop, a hotel. Do not use it
to call people, to sell, or to call many numbers at once.

## How to place a call

1. If the user is not sure what the business will ask, call `sonaneo_preparar_llamada` first. It places no call.
2. Before calling, confirm with the user the number, the goal of the call and what Sonaneo may share (for example, the
   name for a booking). Only then call `sonaneo_llamar` with `confirmado: true`. Ask for this confirmation in the
   conversation for every call. Never set `confirmado: true` on your own, in scheduled or unattended tasks, or for
   several numbers at once.
3. Follow the call with `sonaneo_llamada`. If the voice agent asks a question during the call, ask the user and answer
   with `sonaneo_responder_llamada`.
4. When it ends, tell the user the outcome, the agreements and the next steps.

`sonaneo_estado` says whether the account is ready to make calls and what is missing.

## Example prompts

- Call the restaurant and book a table for 4 this Friday at 8:30 pm.
- Ask the garage how much an oil change costs and when they can take my car.
- What will the clinic probably ask me before booking an appointment?
- Is my Sonaneo account ready to make calls?

Docs: https://sonaneo.com/en/docs/mcp · Support: hello@sonaneo.com · Privacy: https://sonaneo.com/en/privacy ·
Terms: https://sonaneo.com/en/terms
