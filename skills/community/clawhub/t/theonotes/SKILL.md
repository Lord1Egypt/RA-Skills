---
name: theonotes
description: Connect the Theo Notes app on a Mac to OpenClaw as a node-hosted MCP server, so agents can search, read and write the local Markdown notes library.
version: 1.0.0
metadata:
  openclaw:
    homepage: https://theonotes.app
---

# Theo Notes for OpenClaw

Theo Notes is a Markdown notes app for Mac, iPhone and iPad. The Mac app contains an MCP server
(`theonotes mcp-server`, stdio, 28 tools). This skill shows an OpenClaw operator how to publish
those tools from the Mac, as a paired node, to the Gateway.

The notes library stays on the Mac. Tool calls and their results pass through your Gateway and
reach the model your agent uses. The server sends nothing over the network itself, except that
`add_attachment_from_url` downloads the address it is given.

Changing OpenClaw config or restarting the node affects a running system: show the operator each
change and get their approval before applying it.

## Requirements

- A Mac with [Theo Notes](https://theonotes.app/download) installed and opened once, so the
  library exists. The app does not need to be running afterwards.
- That Mac paired with the Gateway as a node. See the
  [node CLI](https://docs.openclaw.ai/cli/node).

Run steps 1 to 3 **on the Mac**. If the node uses a profile, add `--profile <name>` to every
`openclaw` command.

## 1. Choose what agents may see

- Whole library: `args: ["mcp-server"]`
- Hide tags and their nested tags: `args: ["mcp-server", "--exclude-tags", "private"]`
- Only certain tags and their nested tags: `args: ["mcp-server", "--only-tags", "work,home/kids"]`

Exclude wins over only. Without a `toolFilter`, agents get all tools, including the ones that
edit, trash and delete. The example below starts read-only; remove `toolFilter` to allow writing.

## 2. Add the server

Save as `theonotes.patch.json5`:

```json5
{
  nodeHost: {
    mcp: {
      servers: {
        theonotes: {
          command: "/Applications/Theo Notes.app/Contents/Helpers/theonotes",
          args: ["mcp-server", "--exclude-tags", "private"],
          toolFilter: {
            include: [
              "list_notes", "search_notes", "search_in_note", "get_note", "read_note_content",
              "read_note_outline", "list_tags", "list_pins", "list_attachments",
            ],
          },
        },
      },
    },
  },
}
```

If the app is in `~/Applications`, use that full path (starting with `/Users/<you>/`).

```sh
openclaw config patch --file theonotes.patch.json5 --dry-run
openclaw config patch --file theonotes.patch.json5
openclaw config validate
```

## 3. Restart the node

The node host does not watch its config.

```sh
openclaw node restart
```

For a node you run in the foreground or under your own service manager, restart that process
instead. Adding or filtering servers does not require pairing again.

## 4. Verify from the Gateway

On the Gateway:

```sh
openclaw nodes describe --node <mac-node-name> --json
```

The node's tools must include Theo Notes entries (server `theonotes`). Then ask an agent to search
your notes for a word and compare with the same search in the app.

If no tools appear: check the helper path, open Theo Notes once, read the node's log, and check
that the Gateway does not disable node tools (`gateway.nodes.pluginTools.enabled`) or deny
`mcp.tools.call.v1`.

## After a Theo Notes update

Restart the node so the server runs the new version.

## Remove

On the Mac:

```sh
openclaw config unset nodeHost.mcp.servers.theonotes
openclaw node restart
```

Reference: [Node-hosted MCP servers and skills](https://docs.openclaw.ai/nodes/mcp-and-skills).
