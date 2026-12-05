---
name: letra
description: Write in a person's own voice with Letra's MCP server. Use when the user asks for a post, thread, newsletter, article, reply or carousel that sounds like them, wants their own text to sound like them, wants one text adapted for several channels, wants a draft checked for robotic patterns, or wants to set up their writing voice (Letra ID).
version: 1.0.0
license: MIT
homepage: https://letralayer.com
clawdis:
  primaryEnv: LETRA_API_KEY
  envVars:
    - name: LETRA_API_KEY
      required: false
      description: Personal Letra key, sent as a Bearer header by agents that can't sign in with OAuth. Made on the AI apps page of a Letra ID.
  homepage: https://letralayer.com
---

# Letra

A Letra ID is a person's own writing voice. Letra writes in it, checks every draft for robotic patterns and learns from the person's edits. The voice stays in Letra: this skill connects your agent to Letra's remote MCP server and tells it how to use the tools well.

## Setup

1. The user claims a name at [letra.link](https://letra.link/signup). It's free.
2. Add the MCP server `https://letra.link/mcp` (Streamable HTTP) to your agent.
   - Agents with OAuth sign in on their own the first time: the user approves on a Letra page.
   - Agents without OAuth send a personal key as `Authorization: Bearer $LETRA_API_KEY`. The user makes one on the AI apps page of their Letra ID and can revoke it there. Never write a key into code or a file that is shared.
3. Check the connection: call `voice_strength`. It says how complete their Letra ID is.

Claude Code:

```bash
claude mcp add --transport http letra https://letra.link/mcp
```

Any app with an MCP config file:

```json
{
  "mcpServers": {
    "letra": {
      "type": "http",
      "url": "https://letra.link/mcp",
      "headers": { "Authorization": "Bearer ${LETRA_API_KEY}" }
    }
  }
}
```

Leave out `headers` when the app signs in with OAuth.

## How to work with it

**New writing goes to `write_as_me`.** Send the user's brief: the theme, the angle and every fact, link or piece of research you gathered, in `brief` or `context`. Send the brief, never a draft you wrote. Letra writes the first draft from it, keeps to the facts and checks every part. Formats: `post`, `thread`, `newsletter`, `article`, `reply`, `carousel`.

**Their own text goes to `rewrite_as_me`.** Use it only for text the person wrote themselves, when they ask to make it sound like them.

**Several places at once:** `adapt_for_channels` writes one text again for each channel, up to 5. Get the channel names from `list_channels`.

**Show what Letra answered,** with anything the check still flags.

**Check a draft** with `score` (against their voice, answers a Letra Score from 0 to 100) or `check_writing` (any text, no Letra ID needed). Fix what is flagged and check again.

**Learn from edits.** When they change a draft or paste back what they posted, call `learn` with the draft, their version and the `write_id` Letra answered. Send each edit once. `list_rules` shows what Letra found; ask the person about each rule, then pass their answers to `review_rules`.

**Set up a Letra ID** with `voice_strength`, then `add_samples` (only their own writing, never text you wrote) or `import_website` with their own site, then `build_voice`, then `list_rules` and `review_rules`. `import_website` doesn't read LinkedIn, X, Meta or TikTok.

**Know the account.** `voice_summary` describes how they write in a few sentences. `get_usage` shows this month's Letra writes: each started 1,000 words returned is one write.

When a tool says the month's writes are used, or that the plan doesn't include something, pass its answer on as it is.

## What it can't do

- Hand over the voice. No tool answers the person's voice for another model to write from.
- Post or send anything. Letra returns text to the chat and publishes nothing.

## Things to ask

- "Write a LinkedIn post about our new opening hours, in my voice."
- "Make this sound like me."
- "Turn this into a LinkedIn post and a newsletter paragraph."
- "Check this draft before I send it."
- "Set up my Letra ID from a few things I wrote."

## Links

- Letra: [letralayer.com](https://letralayer.com)
- Setup guides: [letralayer.com/integrations](https://letralayer.com/integrations)
- MCP docs: [letralayer.com/docs/mcp](https://letralayer.com/docs/mcp)
- Support: support@letralayer.com

Letra is made by Piik Labs AB in Göteborg, Sweden.
