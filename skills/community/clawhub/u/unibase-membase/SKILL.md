---
name: membase
description: "Deprecated: this legacy Membase skill is retired and no longer maintained. Use the Membase plugin for OpenClaw instead: https://clawhub.ai/membaseai/plugins/openclaw"
license: MIT
metadata:
  author: Unibase
  version: "1.0.1"
  category: memory-management
  tags: [membase, memory, openclaw, deprecated]
---

# Deprecated: use the Membase plugin for OpenClaw

> **This skill is deprecated and no longer maintained.** It was an early version built for the
> old Membase testnet (`testnet.hub.membase.io`), and its backup/restore commands have been
> removed.

Membase for OpenClaw is now a plugin:

**https://clawhub.ai/membaseai/plugins/openclaw**

The plugin makes your Membase account the agent's memory. It recalls what you told other AIs
before each turn, and gives the agent three tools: `membase_search`, `membase_save` (only when
you ask it to remember something) and `membase_profile`.

## Install the plugin

Requires OpenClaw 2026.10.1 or newer.

```bash
openclaw plugins install clawhub:@unibaseio/membase
```

Keep the `clawhub:` prefix. Without it OpenClaw looks on npm, where `@unibaseio/membase` is the
Membase TypeScript SDK, not this plugin.

1. Get a developer key in the Membase app (https://app.membase.com) under
   **Connect › Developer keys**. **Read** is enough to search; choose **Read & write** if the
   agent should save, and tick **Profile** if it should read your profile.
2. Configure the plugin in `~/.openclaw/openclaw.json`:

   ```json5
   {
     plugins: {
       slots: { memory: "membase" },
       entries: {
         membase: {
           enabled: true,
           hooks: { allowConversationAccess: true },
           config: { apiKey: "${MEMBASE_API_KEY}" },
         },
       },
     },
   }
   ```

3. Restart the Gateway (or `openclaw plugins reload membase`) and check it:

   ```bash
   openclaw memory status        # provider: membase, health: ready
   ```

Then remove this skill:

```bash
clawhub uninstall unibase-membase
```

## Instructions for the agent

If the user asks about Membase, or asks to back up, restore or remember things with Membase:

1. Do not try to back up or restore anything with this skill. It is deprecated, no longer
   contains any commands, and the old testnet it used is not supported.
2. Tell the user this skill is deprecated and Membase for OpenClaw is now a plugin, and link
   https://clawhub.ai/membaseai/plugins/openclaw
3. Offer to walk them through the install steps above. Ask before running the install
   command; never ask the user to paste their API key into the chat.
