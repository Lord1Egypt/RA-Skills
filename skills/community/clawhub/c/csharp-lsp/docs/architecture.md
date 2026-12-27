# Architecture

## Overview

csharp-lsp provides C# code intelligence through a three-layer architecture:

```
┌─────────────┐     Unix Socket     ┌──────────────────┐     stdin/stdout     ┌───────────┐
│ lsp-query   │ ──────────────────▸ │ lsp-query daemon │ ─────────────────▸  │ csharp-ls │
│ CLI         │                     │ (Python)         │   JSON-RPC (LSP)    │ (Roslyn)  │
└─────────────┘                     └──────────────────┘                     └───────────┘
  one-shot                            persistent                              persistent
  process                             background                              subprocess
```

## Components

### lsp-query CLI

The user-facing command. Each invocation:

1. Checks if daemon is running (via pid file)
2. If not, forks a new daemon process (`fork()` + `setsid()`)
3. Connects to daemon via Unix socket (`~/.cache/lsp-query/daemon.sock`)
4. Sends JSON request, receives JSON response, prints result, exits

### lsp-query Daemon

A single Python process managing one `csharp-ls` per workspace:

1. Receives query from CLI via Unix socket
2. Refuses files other than `.cs` and `.csx`
3. Lazy-starts `csharp-ls` subprocess if not already running
4. Forwards LSP request, collects response
5. Returns result to CLI

**Lifecycle:**
- Created on first `lsp-query` call (auto-fork)
- Stays alive serving subsequent requests
- Shuts down after 5 minutes of inactivity (configurable via `LSP_TIMEOUT`)
- `lsp-query shutdown` stops all servers and ends the daemon; `lsp-query shutdown csharp` stops only the servers
- On exit it removes the socket and pid files only if they are still its own

**Server failure:** if a language server dies, the running query returns an error and the next query starts a new server. A server that dies during startup is reported as a start failure and is not retried automatically.

### csharp-ls (Language Server)

Roslyn-based C# language server running as a subprocess:

1. Communicates via stdin/stdout using JSON-RPC (LSP protocol)
2. On startup, loads the solution file (`.sln` or `.slnx`) and builds the full type system
3. Responds to LSP requests: hover, definition, references, symbols, diagnostics

**Key behavior:**
- **Initialize handshake**: Daemon sends `rootUri` (solution path). Server responds with capabilities.
- **Server-to-client requests**: csharp-ls sends `client/registerCapability`, `workspace/configuration`, `window/workDoneProgress/create` — daemon responds with `result: null` to unblock.
- **Solution loading**: Roslyn compiles all `.csproj` → full type system. Takes 30–60s for large solutions.
- **Load signal**: the daemon waits for the `$/progress` end notification before it opens a file or sends a query. Up to 0.21, csharp-ls ignores `didOpen` and returns empty results while loading; newer versions hold answers back and start loading only at the first request, so the daemon sends one right after `initialized`.
- **Load limits**: 30s for the load to be announced (then the daemon proceeds without the signal), 90s per query for it to finish. After that the query fails with "still loading" while the server keeps going, and the next query waits again.

## Communication Flow

```
CLI                    Daemon                   csharp-ls
 │                       │                         │
 │──── connect ─────────▸│                         │
 │                       │──── spawn ─────────────▸│
 │                       │◂──── initialize ───────▸│
 │                       │◂── registerCapability ──│
 │                       │── result: null ────────▸│
 │                       │◂── workspace/config ────│
 │                       │── result: null ────────▸│
 │                       │◂── $/progress end ──────│ (loading done)
 │                       │── didOpen ─────────────▸│
 │                       │◂── publishDiagnostics ──│
 │                       │                         │
 │── hover request ─────▸│                         │
 │                       │── textDocument/hover ──▸│
 │                       │◂── hover result ────────│
 │◂── response ──────────│                         │
 │                       │                         │
 │                       │   (5 min idle)          │
 │                       │── shutdown ────────────▸│
 │                       │                         ✕
 │                       │   (5 min idle)
 │                       ✕
```

## File Locations

| File | Purpose |
|------|---------|
| `~/.cache/lsp-query/daemon.sock` | Unix socket for CLI↔daemon |
| `~/.cache/lsp-query/daemon.sock.pid` | Daemon PID file |
| `~/.dotnet/tools/csharp-ls` | Language server binary |

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `LSP_WORKSPACE` | current dir | Root directory containing `.sln`/`.slnx`/`.csproj` |
| `LSP_TIMEOUT` | `300` | Idle timeout in seconds before server shutdown |
| `LSP_SERVER` | `csharp-ls` | Command to run as the language server, executed exactly as given |
| `LSP_DEBUG_LOG` | (unset) | File to append a debug log to |

All except `LSP_WORKSPACE` are read when the daemon starts.
