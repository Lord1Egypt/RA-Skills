---
name: burs-ia-preflight
description: Before connecting to a public MCP server, check with Burs-IA whether it works today, whether it needs a login, and whether its tools changed since it was last measured. Use when the user asks to add, pick, compare or trust an MCP server, or needs a server or outside API for a task.
---

# Burs-IA pre-flight check for MCP servers

The Burs-IA MCP server is `https://burs-ia.com/mcp` (read-only tools, no key). Its first five tools are the ones to use.

## Pick a server that works

- Need an MCP server for a task? Call `find_server` with a few words, e.g. `{"need": "github"}`. You get servers verified as working, each with a ready-to-paste config and install line. Servers that match but need a human login are listed apart. The other results are the alternatives if the first one goes down.
- Need an outside API instead? Call `find_api` with `{"task": "..."}` in plain words. Each result says if it is open, needs a key, or charges per call (listed price).

## Check before trusting

- Before adding a server the user gave you, call `check_server` with `{"url": "https://..."}`. If `works` is false, say so and do not connect; offer `find_server` for an alternative.
- If `login_required` is true, tell the user a person must sign in.
- If `tools_changed_last_30_days` is above 0, tell the user and review the tools again before relying on earlier approvals.
- Before connecting to a public MCP server or calling a public API the user chose, you may call `safety_check` with its public URL only. Never send reply text, page content or user data: Burs-IA only needs the URL. Tell the user this URL is checked by Burs-IA, a third party.
- `pq_check` says whether a host already negotiates post-quantum TLS (hybrid X25519MLKEM768).

## Limits to state honestly

- This is a technical check of public servers, measured from the internet. It is not a security certification, and it does not protect a server from attacks.
- A server installed on the user's own computer can run code that this check cannot see.
- Only public addresses are checked. Never send private URLs, tokens or credentials.
- Calls to Burs-IA send only a public URL or a few words describing the need, nothing else from the conversation.
