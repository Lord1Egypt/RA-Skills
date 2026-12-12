---
name: dolbila
description: Make real phone calls for the user. Calls a business, clinic or helpline, gets through the menu, waits on hold, books, cancels or disputes, reports back.
homepage: https://www.dolbila.com
---

# Dolbila: phone calls for the user

Dolbila's tools come from its MCP server: `make_call`, `call_status`, `guide_call`, `hang_up`, `list_calls`,
`get_transcript`, `three_way_call`. If they are missing, do one of the setups below first.

## Setup: Dolbila (hosted, easiest)

Dolbila runs the calls. The user needs a US or Canadian mobile number to sign in. The first 3 errands are free
with no card; after that it is $9 a month with 5 errands included and $2.99 for each one after. A call nobody
answers is never charged. Details: https://www.dolbila.com/about

1. Add the server to `openclaw.json`:

   ```json5
   {
     mcp: {
       servers: {
         dolbila: {
           url: "https://www.dolbila.com/mcp",
           transport: "streamable-http",
           auth: "oauth",
           requestTimeoutMs: 120000,
         },
       },
     },
   }
   ```

2. Run `openclaw mcp login dolbila` and give the user the link it prints. They sign in with their mobile number
   and a texted code. Never type the code for them.

3. Check: `openclaw mcp doctor dolbila --probe`.

## Setup: run it yourself (open source)

The call engine is open source: https://github.com/bandura-git/dolbila-engine. The user brings their own keys
(LiveKit, Anthropic, a phone line) and pays those providers directly. Follow the engine's `AGENTS.md`, then
connect it:

```json5
{
  mcp: {
    servers: {
      dolbila: {
        command: "uv",
        args: ["run", "--directory", "/full/path/to/dolbila-engine", "dolbila", "mcp"],
        env: { DOLBILA_WORKER: "auto" },
        requestTimeoutMs: 120000,
      },
    },
  },
}
```

## Placing a call

- Call only when the user asked for that call. Never call emergency numbers.
- Plan before dialing: the agent on the line knows only what you pass and cannot ask you anything. Fill
  `evidence` (what you know about the place and where you saw it) and `prep` (each thing they will ask, with its
  answer, and what the agent may agree to). Ask the user only for what you can't find.
- A call takes minutes. Poll `call_status` every 20 to 30 seconds and tell the user how it is going in a line.
- If `call_status` returns a dial-in notice, send it to the user at once and in full: their phone is already
  ringing.
- When it ends, report the result in a few lines. `get_transcript` has the full call if they want it.
