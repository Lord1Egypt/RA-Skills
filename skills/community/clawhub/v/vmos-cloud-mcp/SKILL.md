---
name: vmos-cloud-mcp
description: Connect an AI assistant to VMOS Cloud MCP and verify access by listing cloud phones. Use when someone asks about VMOS Cloud MCP installation, account setup, or their first device query.
---

# VMOS Cloud MCP

VMOS Cloud MCP connects an AI assistant to a user's Android cloud phones. Once connected, the assistant can list devices, inspect installed apps, request screenshots and track existing automation tasks. Available operations depend on account permissions and device state. Cloud phones and related services are billed under the user's VMOS Cloud plan.

## Install and connect

1. Sign in to the VMOS Cloud console with an account that has API access. The connection page provides the current installers and client-specific setup instructions. [Open the official MCP connection page](https://cloud.vmoscloud.com/mcp)
2. Follow the instructions for the operating system and AI client on the machine that will run the MCP server. For a client with manual local MCP configuration, choose the installed `vmos` executable as the command, pass `mcp` as its sole argument and select the stdio transport.
3. Configure the account privately on that machine with `vmos configure`. Enter the access key and secret key locally. Keep keys and personalized connection prompts out of shared chats and logs.
4. Reload the client's MCP connection if needed and check its available tools for VMOS Cloud. If the tools are missing, check the executable path and run `vmos configure --check` in the same user environment.

## Verify with a device query

Ask the assistant: “List my VMOS Cloud phones with their device IDs, names and current status. Include all pages.”

Use the connected VMOS device-list tool and follow its pagination. Report the returned devices, an empty list, or the actual error. Compare the result with the VMOS console. If troubleshooting locally, `vmos device list --json` tests CLI account access. Verify MCP separately by running the query through the AI client's tool.

For further examples, see the [VMOS Cloud MCP guide](https://github.com/VMOSCloud-tech/vmos-cloud-mcp).
