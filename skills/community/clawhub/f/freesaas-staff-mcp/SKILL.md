---
name: freesaas-staff-mcp
description: Connect OpenClaw to the staff MCP of a self-hosted FreeSaaS instance and make the first read call.
version: 0.1.0
metadata:
  openclaw:
    requires:
      bins:
        - curl
    homepage: https://github.com/FreeSaaSProject/freesaas/blob/main/docs/agents/connect-mcp.md
---

# FreeSaaS staff MCP

Use this skill when the user wants OpenClaw to read or operate **their own** FreeSaaS instance through the staff MCP.

ClawHub publishes this skill under MIT-0. That license applies only to this skill text. The FreeSaaS product and the existing AGPL skills stay AGPL-3.0-or-later.

## What to connect

Staff MCP URL:

```text
https://HOST/llm/mcp
```

`HOST` is the admin host of that instance, without a path. The instance must have modules `llm` and `assistant` enabled.

This is not the storefront client server `/mcp`. That server is anonymous and belongs to a public site host.

Do not use the platform agent token, and do not call `/agent/*`, from this skill. Those are install and lifecycle credentials.

## Connect

1. Ask the user for the admin host if it is not already known.
2. Add a remote MCP server with Streamable HTTP and OAuth. Use the client's MCP add flow. The server URL is only `https://HOST/llm/mcp`.
3. Let the user finish staff login and consent in the browser. FreeSaaS supports OAuth discovery, dynamic client registration, and PKCE S256.
4. Confirm the client can list tools. A public `tools/list` is not proof of access. A tool call without a bearer token returns 401.

If the client cannot do OAuth discovery, stop and say so. Do not invent a password grant, and do not ask the user to paste a long-lived staff password into the skill.

## First read call

Call `core__doctor` with an empty argument object.

If that tool is missing, the `llm` or `assistant` module is off, or the signed-in staff user cannot use MCP tools.

Other safe first reads:

- `core__health__detail`
- `core__modules__list`

Treat a successful doctor result as the connection check. After that, follow the user's request and the tool descriptions returned by the server. Prefer a read tool before any write.

## Stop conditions

- The host is a public demo with MCP disabled.
- The user asks to connect a storefront `/mcp` URL for staff administration.
- OAuth never starts, or the callback is rejected.
