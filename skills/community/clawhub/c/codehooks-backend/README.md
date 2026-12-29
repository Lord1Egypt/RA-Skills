# codehooks-openclaw-skill

An [OpenClaw](https://openclaw.ai) skill for building apps, APIs, automations and integrations on [Codehooks.io](https://codehooks.io). One Codehooks project holds the frontend, API, NoSQL database, key-value store, queues, cron jobs and workflows, and your agent deploys to it in a few seconds.

## Install

```bash
openclaw skills install @canuto/codehooks-backend
```

## Connect your agent to Codehooks

The skill works through the Codehooks remote MCP server, or through the `coho` CLI if you prefer.

**Remote MCP (recommended).** Run these on the machine where the OpenClaw Gateway runs. The second one gives you a sign-in page:

```bash
openclaw mcp add codehooks --url https://mcp.codehooks.io/mcp --transport streamable-http --auth oauth --no-probe
openclaw mcp login codehooks
```

`--no-probe` skips the connection check, which can't run while the Gateway is running. `openclaw mcp status --verbose` shows whether the sign-in worked.

When you sign in, you choose which projects the agent may reach and what it may do. **Build** lets it change code, data and settings, with no tools to delete anything (code it deploys can still change or delete data in those projects). **Full access** also deletes data and environment variables, and creates or deletes projects and spaces. `openclaw mcp logout codehooks` signs out, and `openclaw mcp unset codehooks` removes the server. See [Remote MCP](https://codehooks.io/docs/remote-mcp) for what the tools do.

**CLI.** Install it and sign in on the machine where OpenClaw runs:

```bash
npm install -g codehooks
coho login
```

The agent then uses your signed-in CLI. The skill tells it never to create or use admin tokens, which are long-lived keys for the whole account.

## What the skill tells the agent

- Read the codehooks-js reference (through the MCP, or `coho prompt`) before writing code, so it doesn't work from memory.
- Deploy, then test the result: call the routes, read the logs, query the data.
- Keep secrets out of the chat. It asks you to enter API keys through a link (remote MCP) or with `coho set-env` in your own terminal.
- Turn on [passkey sign-in](https://codehooks.io/docs/passkeys) for an app's users when you ask for it.

You review what it deploys. It runs on a live server.

## Resources

- [AI agent setup](https://codehooks.io/docs/ai-agent-setup)
- [Codehooks documentation](https://codehooks.io/docs)
- [CLI reference](https://codehooks.io/docs/cli)
- [Templates](https://github.com/RestDB/codehooks-io-templates)

## License

MIT-0, as for every skill on ClawHub.
