---
name: csharp-lsp
slug: csharp-lsp
version: 1.2.4
description: "C# language server providing code intelligence, diagnostics, and navigation for .cs and .csx files. Uses csharp-ls (lightweight Roslyn-based). Requires .sln, .slnx or .csproj."
allowed-tools: ["exec"]
metadata:
  openclaw:
    emoji: "💜"
    requires:
      bins: ["dotnet"]
    os: ["linux", "darwin"]
    install:
      - id: dotnet
        kind: manual
        label: "Install .NET SDK (https://dot.net/download)"
---

# C# LSP

C# code intelligence via [csharp-ls](https://github.com/razzmatazz/csharp-language-server) — a lightweight Roslyn-based language server.

## Capabilities

- **Go-to-definition**: Jump to symbol definitions across solution
- **Find references**: Locate all usages of a symbol
- **Hover info**: Type signatures, XML docs, parameter info
- **Diagnostics**: Real-time compiler errors and warnings
- **Document symbols**: List classes, methods, properties in a file
- **Workspace symbol search**: Find symbols across the entire solution

Supported extensions: `.cs`, `.csx`

## Prerequisites

- **.NET SDK** 9, 10 or 11: https://dot.net/download
- **Python 3**: Required to run the lsp-query daemon
- **`.sln`, `.slnx` or `.csproj`**: Project file is required (loose .cs files are not supported)

## Setup

Run the one-time setup script (idempotent — safe to re-run):

```bash
bash {baseDir}/scripts/setup.sh           # setup only
bash {baseDir}/scripts/setup.sh --verify  # setup + verification test
```

What it does:
1. Checks for .NET SDK
2. Installs the `csharp-ls` version that fits the newest installed SDK via `dotnet tool install --global` (SDK 9: 0.20.0, SDK 10: 0.28.0, SDK 11: 0.30.0). Updates the 0.20.0 installed by earlier versions of this script if it cannot run; any other mismatched version is left alone and the command to fix it is printed
3. Registers `~/.dotnet/tools` in PATH
4. Links `lsp-query` into `/usr/local/bin` if writable, otherwise `~/.local/bin` (never uses sudo, never overwrites an existing file)
5. Creates cache directory

`--verify` runs a test query on its own temporary daemon, so a daemon that is already running is not affected. It exits non-zero if the test fails.

## Usage

```bash
# Set workspace to the directory containing .sln/.slnx/.csproj
export LSP_WORKSPACE=/path/to/project

# Go to definition
lsp-query definition src/Program.cs 15 8

# Find all references
lsp-query references src/Models/User.cs 42 10

# Type info / hover
lsp-query hover src/Services/AuthService.cs 30 22

# List symbols in a file
lsp-query symbols src/Program.cs

# Search symbols across workspace (C# by default)
lsp-query workspace-symbols "UserService"

# Compiler diagnostics
lsp-query diagnostics src/Program.cs

# Check running servers
lsp-query servers

# Stop only the servers, or the daemon too
lsp-query shutdown csharp
lsp-query shutdown
```

Line/column numbers are **1-indexed**.

Only `.cs` and `.csx` files are accepted.

`LSP_WORKSPACE` is read on every call, so switching it to another solution works without restarting the daemon. Files edited after a query are re-read automatically.

### Environment variables

| Variable | Description |
|----------|-------------|
| `LSP_WORKSPACE` | Directory with the `.sln`/`.slnx`/`.csproj` (default: git root or current directory) |
| `LSP_TIMEOUT` | Idle timeout in seconds (default: 300) |
| `LSP_SERVER` | Command to run instead of `csharp-ls`. **It is executed exactly as given**, so set it only to a command you trust |
| `LSP_DEBUG_LOG` | Append a debug log to this file. Off by default. The log contains file paths and LSP method names, not file contents |

All except `LSP_WORKSPACE` are read when the daemon starts; run `lsp-query shutdown` first to change them.

## Architecture

```
lsp-query CLI → Unix Socket → lsp-query daemon (Python)
                                   ↓
                              csharp-ls (subprocess, stdin/stdout JSON-RPC)
                                   ↓
                              Roslyn (.sln → full type system)
```

- **Daemon**: Auto-forks on first call. Shuts down after 5 min idle.
- **csharp-ls**: Starts on first C# query. Shuts down after 5 min idle. If it dies, the running query fails with an error and the next one starts a new server.
- **Cold start**: The first query waits until the solution is loaded: a few seconds for small projects, 30–60s for large ones. After 90s it fails with "still loading"; run it again to keep waiting. Subsequent queries ~200ms.

## Project Detection

1. **Solution file** (`.sln`, `.slnx`) — best: enables cross-project references
2. **Project file** (`.csproj`) — good: single project analysis
3. **Neither** — csharp-ls cannot answer; queries fail with "No .sln, .slnx or .csproj found"

## What's Included

```
{baseDir}/
├── SKILL.md              # This file
└── scripts/
    ├── setup.sh          # One-time setup (idempotent)
    └── lsp-query.py      # LSP daemon + CLI (self-contained)
```

## Troubleshooting

- **Install fails (`DotnetToolSettings.xml`)**: The csharp-ls version needs a newer .NET SDK. Run `setup.sh`, which picks the matching version
- **Empty results**: Check that `LSP_WORKSPACE` points to a directory with `.sln`, `.slnx` or `.csproj`
- **Slow first query**: Normal — Roslyn project loading takes 30–60s for large solutions
- **PATH issues**: Add `export PATH="$PATH:$HOME/.dotnet/tools"` to your shell profile
- **Stale daemon**: Run `lsp-query shutdown` and retry

## Links

- [csharp-ls on GitHub](https://github.com/razzmatazz/csharp-language-server)
- [.NET SDK Downloads](https://dot.net/download)
- [LSP Specification](https://microsoft.github.io/language-server-protocol/)
