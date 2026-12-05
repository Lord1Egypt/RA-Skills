---
name: cotlet
description: Your own cloud Chrome that stays signed in to your sites. Work in apps with no API, run jobs on a schedule, turn a job into your own API.
homepage: https://cotlet.dev
---

# Cotlet

Cotlet is the user's own cloud browser: a real Chrome that Cotlet runs for them, signed in to their sites, open when their computer is off. It is a hosted MCP server, so nothing runs on this machine.

## Connect once

```bash
openclaw mcp set cotlet '{"url":"https://cotlet.dev/mcp/v1/connect","transport":"streamable-http","auth":"oauth"}'
openclaw mcp login cotlet
```

`login` prints a sign-in link on cotlet.dev. The user creates a Cotlet account there (new accounts get trial credits) and approves OpenClaw. Check with `openclaw mcp status --verbose`. The user signs in to their own sites in the Cotlet console at https://cotlet.dev/app.

## Use

- Use the `cotlet` tools when a task needs a website, above all one the user is signed in to or one with no API.
- Start with `cotlet_whoami` to see the account and its credits, then open the browser and work page by page: open, read, click, type, fill forms, download.
- A job the user repeats can become an automation that runs on a schedule with no chat. Test it once with every write skipped, show the rows and the cost, and save it only after the user agrees.
- A job done once can become the user's own HTTP endpoint (JSON in, JSON out, called with their Cotlet key). Save it only after the user agrees.
- Ask the user before a step that sends, publishes, deletes or pays. Cotlet refuses payment buttons, card fields and pages that change a password, email or sign-in settings.
- When a tool answers that sign-in is needed, run `openclaw mcp login cotlet` again.

Docs: https://cotlet.dev/docs/mcp. Support: contact@cotlet.dev.
