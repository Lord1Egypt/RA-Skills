---
name: codehooks-backend
description: Build, deploy and debug apps, APIs, webhooks, cron jobs and automations on Codehooks.io, through the Codehooks remote MCP server or the coho CLI.
version: 2.0.3
metadata: { "openclaw": { "emoji": "🪝", "homepage": "https://codehooks.io/docs/ai-agent-setup" } }
---

# Codehooks

You are building on Codehooks.io. One project holds the frontend, API, NoSQL database, key-value store, queues, cron jobs, workflows and passkey sign-in, and a deploy takes a few seconds. You reach it in one of two ways: the Codehooks remote MCP server (preferred) or the `coho` CLI. Use this skill when the user wants to build on Codehooks, or in a Codehooks project: a folder whose config.json has `name` and `space` fields and whose package.json depends on `codehooks-js`.

You deploy real code to a live server. Confirm with the user before creating a project or the first deploy to an existing one; afterwards, tell them what you deployed and where, and let them review it.

## 1. Connect

Check whether the `codehooks` MCP server is connected: its tools show up as `codehooks__docs_get`, `codehooks__app_deploy` and so on (below they are named without the `codehooks__` prefix). If it is, use it and skip the CLI.

If it isn't, ask the user to connect it. They run these on the machine where the OpenClaw Gateway runs:

```bash
openclaw mcp add codehooks --url https://mcp.codehooks.io/mcp --transport streamable-http --auth oauth --no-probe
openclaw mcp login codehooks
```

`--no-probe` skips the connection check, which can't run while the Gateway is running. `mcp login` gives them a sign-in page. If their browser is on another device, they finish with `openclaw mcp login codehooks --callback-url '<the address the browser ended on>'`. `openclaw mcp status --verbose` shows whether it worked.

When they sign in, they choose which projects you may reach and the kind of access. **Build** lets you change code, data and settings, with no tools to delete anything (code you deploy can still change or delete data, so take care with it). **Full access** also deletes data and environment variables, and creates or deletes projects and spaces.

If the user prefers the CLI, it works when it's signed in on the machine you run on:

- If `coho` isn't installed: `npm install -g codehooks`.
- If a command fails with a login, session or 401 error, ask the user to run `coho login` in their own terminal.
- Don't create, ask for or use admin tokens (`coho add-admintoken`, `--admintoken`). They are long-lived keys for the whole account.

## 2. Read the reference first

Before you write any Codehooks code, read the codehooks-js reference. With the MCP, call `docs_get` for the list of sections, then read every section that touches what you're building (always `overview`). With the CLI, `coho prompt` prints all of it; read it all.

It has worked examples for routes, the database, queues, jobs, workflows, webhooks, static hosting and passkey sign-in. Write code from it, not from memory: details such as auth hooks for webhooks, `req.rawBody`, `res.end()` in jobs and `export default app.init()` are easy to get wrong.

## 3. Build, deploy and check

**With the MCP:**

1. Find the project and space with `project_list` and `project_get`. Build access is enough for everything in this skill except creating a project. If one is needed, ask the user to create it in the Codehooks admin, or to reconnect with Full access only for that. For an app that's already running, read it first with `app_describe` and `app_get_source`.
2. Write the code from the reference and deploy it with `app_deploy`. If it doesn't compile, fix the errors it returns and deploy again.
3. Test it: `app_request` to call routes, `app_logs` for the logs, `data_query` for stored data. Fix what fails and deploy again.
4. Give the user the app's address.

**With the CLI:**

1. New project: `coho create <projectname> --yes`.
   - The name is 4-15 letters and digits, with no dashes.
   - It creates the folder `<projectname>/` (config.json, index.js and package.json) and deploys a starter template. Work in that folder, or add `--here` to use the current one.
   - Add `--empty` (only config.json) or `--no-deploy` next to `--yes`, not instead of it.
   - `--yes` puts the project in the user's personal account. For a team, ask the user for the team id and add `--teamid <id>`.
2. Existing project (a folder with config.json): `coho doctor` for collections, recent deploys and error logs, and `coho describe` for what's deployed.
3. Write the code from the reference, with frontend files where its static hosting section says. Put the dependencies you use in package.json (`"codehooks-js": "^1.4.18"`, not `"latest"`) and run `npm install`.
4. Deploy with `coho deploy`.
5. Test it: `coho info --examples` for the URLs and curl examples, `coho log --tail 50` for recent logs (`coho log -f` never exits, so only run it in the background), `coho query <collection>` for data. Fix what fails and deploy again, then give the user the app's address.

## Things to ask the user for

- **Secrets** (API keys, webhook secrets): never ask for a secret value in the chat, and never set one yourself. With the MCP, use `config_request_env`, which gives the user a link to enter it. With the CLI, give them the command to run in their own terminal: `coho set-env --key NAME --value '...' --encrypted`. Read secrets in code with `process.env.NAME`.
- **Passkey sign-in** for an app's users: turn it on with the MCP's `auth_passkeys` tool. The CLI can't turn it on yet, so without the MCP ask the user to turn it on in the space's settings in the Codehooks admin. The reference explains the code side (`req.user`, `passkeys.invite`).

## More

- AI agent setup: https://codehooks.io/docs/ai-agent-setup
- Remote MCP: https://codehooks.io/docs/remote-mcp
- Docs: https://codehooks.io/docs
- CLI reference: https://codehooks.io/docs/cli
- Templates: https://github.com/RestDB/codehooks-io-templates
