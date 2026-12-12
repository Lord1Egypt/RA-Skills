---
name: memory-graph-3d
description: Show the user's Supermemory agent memory as a 3D map in their browser. Runs locally; one lobe per agent namespace.
homepage: https://github.com/macman321/memory-graph-3d
metadata:
  {
    "openclaw":
      {
        "emoji": "🧠",
        "homepage": "https://github.com/macman321/memory-graph-3d",
        "os": ["darwin", "linux"],
        "requires": { "bins": ["node", "git"] },
        "primaryEnv": "SUPERMEMORY_API_KEY",
      },
  }
---

# 3D memory map

Opens a 3D map of the memory stored in Supermemory: every memory and document is a node, every relation a link,
and each namespace (usually one per agent) is its own lobe. The user can rotate it, search a topic, click a
memory to read it, and switch agents on and off.

Use this when the user asks to see, show, visualize, map or explore their memory, their agents' memories, or
their "memory graph" or "memory map".

It runs a small web page on this machine only (`127.0.0.1`). Nothing is uploaded anywhere: the page reads the
user's memory from Supermemory with their own key, and the key never reaches the browser.

## Start it

```bash
{baseDir}/scripts/memory-map.sh start <namespaces>
```

- `<namespaces>`: the Supermemory namespaces (container tags) to show, separated by commas, for example
  `agent_one,agent_two`. Each becomes one lobe.
- Leave it out and the script tries the namespace the OpenClaw Supermemory plugin normally uses for this
  machine (`openclaw_` followed by the host name). That is a guess: if the map comes up empty, ask the user for
  the names shown in their Supermemory console.
- The script prints the address, for example `http://localhost:4173/?theme=dark`. Give that address to the user.
  If you are running on the user's own computer you may also open it for them (`open <address>` on macOS,
  `xdg-open <address>` on Linux).
- A large memory (tens of thousands of items) takes up to a minute to load the first time. The page shows a
  running count. Tell the user so they do not think it is stuck.

Other commands:

```bash
{baseDir}/scripts/memory-map.sh sample    # the same map on made-up sample data, no key needed
{baseDir}/scripts/memory-map.sh status    # is it running, and where
{baseDir}/scripts/memory-map.sh stop      # stop it
```

Stop it when the user is done.

## The Supermemory key

The script needs `SUPERMEMORY_API_KEY` in its environment (it also accepts `SUPERMEMORY_OPENCLAW_API_KEY`).

- If the script says the key is missing, tell the user to add it to OpenClaw's settings for this skill
  (`skills.entries.memory-graph-3d.apiKey` in `openclaw.json`) or to export `SUPERMEMORY_API_KEY`, then try again.
- It must be a normal, full-access key. A scoped key cannot read the graph.
- **Never** print the key, write it to a file, put it in a command line, or ask the user to paste it into chat.

## Rules

- This shows private memories. Keep it on `127.0.0.1`. Do not start it on another interface, do not put it
  behind a tunnel or public address, and do not send screenshots of real memories anywhere unless the user asks.
- If the machine you run on is not the one the user is sitting at, say so: the address only works on the machine
  where this runs. To host it privately for other devices, point them to "Host it privately on Cloudflare" in
  the project README; do not improvise a public link.
- The first run downloads the viewer from https://github.com/macman321/memory-graph-3d at a fixed release tag
  into `~/.cache/memory-graph-3d`. It installs no packages and runs no install scripts.
- Do not edit the viewer's files. To report a problem, send the user to the project's issue page.

## What the user can do in the page

Drag to rotate, scroll or pinch to zoom, click a node to read it. **Find a topic or keyword** lights up matching
memories and dims the rest. **Namespaces** switches agents on and off. **Settings** changes node size, connector
brightness, how many nodes are shown, and which kinds of node are visible.
