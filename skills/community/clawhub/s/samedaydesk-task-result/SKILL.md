---
name: samedaydesk-task-result
description: Acquire the published samedaydesk-caller-result 0.1.1 archive and retain a caller-supplied tool result, recovery checkpoint, or optional feedback statement. Use when a delivered MCP or HTTP result is already in hand and the caller wants the exact released client, including loss recovery and an optional free statement. Missing files return the next action.
license: MIT
compatibility: Requires Node.js 22.12.0 or later on a POSIX host with a writable local filesystem. Only acquire --install yes needs npm. Node extracts the archive without tar.
metadata:
  author: neomorphic
  version: "0.1.1"
  hermes:
    tags: [samedaydesk, caller-result, no-spend]
  openclaw:
    requires:
      bins:
        - node
---

# SameDayDesk task result

Run only operations the caller authorizes. Never retry automatically. The executable is `scripts/task-result.mjs`. The byte pins are `references/caller-pin.json`. This skill's license is `references/LICENSE.txt`. The caller archive carries its own MIT license.

## Next action

Retain a caller-owned result locally without changing its bytes. This makes no external call and needs no acquisition.

`node scripts/task-result.mjs retain --result RESULT.json --out COPY.json`

To acquire the pinned 0.1.1 caller, choose a new directory under an existing writable parent. By default, acquisition makes anonymous HTTPS GETs to `neomorphic.io` for the descriptor, provenance, license, source notice and archive.

`node scripts/task-result.mjs acquire --work DIR`

Recovery and MCP feedback need the installed dependencies. To install them, add `--install yes` when acquiring into a fresh directory. Use a trusted npm executable beside Node or on PATH with trusted absolute entries. The skill prefers the adjacent npm and runs `npm ci --ignore-scripts --no-audit --no-fund` inside the extracted caller. This can fetch locked dependencies from `https://registry.npmjs.org`. The caller itself comes from the archive.

Recovery can contact the operation's MCP endpoint. Start only with the caller's authorized operation and current grant. Choose a checkpoint path.

`node scripts/task-result.mjs recover --caller DIR/caller --action start --operation operation.json --checkpoint checkpoint.json --grant grant.json`

Resume only with the existing checkpoint and current grant.

`node scripts/task-result.mjs recover --caller DIR/caller --action resume --checkpoint checkpoint.json --grant grant.json`

Send feedback only on explicit request. The following MCP command can send the result's feedback token and disposition to the supplied endpoint immediately, without `--send yes`. Use only the authorized endpoint.

`node scripts/task-result.mjs feedback --caller DIR/caller --channel mcp --endpoint ENDPOINT --result RESULT.json --disposition useful`

HTTP feedback stays unsent until `--send yes`. The acquired client posts only to an HTTPS origin and the exact free feedback path. `http://127.0.0.1` stays an untrusted origin and is not posted.

A missing result, operation, grant, disposition, or token returns `missing_input` and the next action. The command leaves bundled examples unused.

## What the command keeps

The direct data route is `@modelcontextprotocol/sdk` 1.30. The retained result is the full tool result, including `structuredContent`, `isError`, null, zero, and absent keys. `@x402/mcp` 2.16 is an optional projection and is not this archive. `bin/recover-mcp.mjs` prints a projection. This command also keeps the checkpoint result.

Tool refusal, transport failure, recovery pending, a restored result, and a caller-asserted acceptance stay separate. Usefulness stays `unknown`. The command creates no payment and permits no new payment.

## Boundaries

Public acquisition uses `https://neomorphic.io` and the paths in `references/caller-pin.json`. `--public-root` accepts only `http://127.0.0.1:port` or `http://[::1]:port` and records local receiving. Redirects and other origins are refused. The work directory is the directory you pass. An existing output is left in place.

Payment, signing, wallet access, and settlement stay outside this skill. `--pay`, `--settle`, `--sign`, and `--wallet` stop before any request. Running this command does not select or prove a native model.
