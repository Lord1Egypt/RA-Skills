# Orkosi for OpenClaw

`SKILL.md` is a skill in the Agent Skills format (YAML frontmatter, then instructions). It tells an OpenClaw agent when to use [Orkosi](https://orkosi.com), how to connect to the Orkosi MCP server or the REST API, and the rules for anything that publishes or spends. The folder stands alone: it needs no other file.

## Install

Copy this folder into your OpenClaw skills directory (the directory your workspace configuration lists under skills), as `orkosi/`.

## Connect

Give the agent an MCP client entry for the remote server and sign in when the browser opens:

```text
https://orkosi.com/api/v1/public/mcp
```

Without an MCP client, set `ORKOSI_API_KEY` in the agent's environment for the REST path. Create the key in the Orkosi app under **Integrations, API**; keep it in the environment, never in a prompt.

Then ask: "list my Orkosi products", "audit my website for search", "create a task on my notes app to add a contact page".

Documentation: https://orkosi.com/docs/ai-agents and https://orkosi.com/docs/public-api.
