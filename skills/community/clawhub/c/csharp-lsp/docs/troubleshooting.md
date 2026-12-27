# Troubleshooting

## Common Issues

### Empty results from hover / definition / references

**Cause**: `LSP_WORKSPACE` not set or not pointing to a directory with `.sln`/`.slnx`/`.csproj`.

```bash
# Check
echo $LSP_WORKSPACE
ls $LSP_WORKSPACE | grep -E "\.(slnx?|csproj)$"

# Fix
export LSP_WORKSPACE=/path/to/solution/directory
```

### First query is very slow (30–60 seconds)

**Normal behavior.** Roslyn needs to load the entire solution and build the type system on first use. Subsequent queries are ~200ms.

For large solutions (100+ projects), initial load can take up to 60 seconds.

### "csharp server is still loading the solution"

The solution did not finish loading within 90 seconds. The server keeps loading, so run the query again. If it never finishes, `csharp-ls` probably does not match the installed .NET SDK; see the next section.

### csharp-ls does not match the .NET SDK

**Cause**: each csharp-ls version works with one .NET SDK major version. For example 0.20.0 needs SDK 9 and cannot load projects with SDK 10 (`MissingMethodException` from MSBuild).

| Newest installed .NET SDK | csharp-ls |
|---------------------------|-----------|
| 9 | 0.20.0 |
| 10 | 0.28.0 |
| 11 | 0.30.0 |

```bash
bash scripts/setup.sh   # installs or updates to the matching version, or prints the command to run
```

### "No .sln, .slnx or .csproj found"

**Cause**: csharp-ls found no project in `LSP_WORKSPACE`. Point it to the directory with the solution or project.

### "csharp-ls: command not found"

**Cause**: `~/.dotnet/tools` not in PATH.

```bash
export PATH="$HOME/.dotnet/tools:$PATH"

# Permanent fix
echo 'export PATH="$HOME/.dotnet/tools:$PATH"' >> ~/.bashrc
```

Or re-run setup:
```bash
bash scripts/setup.sh
```

### Stale daemon (old code still running)

**Cause**: Daemon was started before code changes and is still running the old version.

```bash
# Ends the daemon; the next lsp-query call starts a fresh one
lsp-query shutdown
```

### "csharp server did not answer ... within 30 seconds"

**Cause**: The query took too long, for example references in a large solution. It does not mean that there are no results. Run the query again; if it keeps failing, use a narrower `LSP_WORKSPACE`.

### "csharp server died"

**Cause**: `csharp-ls` exited while it was handling the query. Run the query again; it starts a new server. If it keeps failing, run `csharp-ls` directly to see its error output.

### "dotnet tool install fails with DotnetToolSettings.xml"

**Cause**: the csharp-ls version was built for a newer .NET than the installed SDK. SDK 9 needs 0.20.0; see the table above.

```bash
# With .NET SDK 9
dotnet tool install --global csharp-ls --version 0.20.0
```

### No symbols in Unity project

**Cause**: Unity projects don't commit `.sln`/`.csproj` to version control. These are generated locally by Unity Editor.

**Options**:
1. Open the project in Unity Editor → "Regenerate project files" → commit the generated files
2. Use text search (`rg`) as fallback for Unity code

### Socket connection refused

**Cause**: The daemon exited just before the query reached it. Run the query again: it replaces the socket and pid files the dead daemon left behind and starts a new daemon.

## Debug Mode

No log is written by default. The daemon reads `LSP_DEBUG_LOG` when it starts, so stop a running one first:

```bash
lsp-query shutdown
LSP_DEBUG_LOG=/tmp/lsp-query.log lsp-query hover file.cs 10 20

# Check log
cat /tmp/lsp-query.log
```

The log contains the method names of requests and notifications from the server and the paths of files with diagnostics. It does not contain file contents. A new file is created with mode 0600. If the path cannot be written, queries still work and no log is kept.

## Health Check

```bash
# Check if daemon is running
lsp-query servers

# Check csharp-ls binary
csharp-ls --version

# Check .NET SDK
dotnet --version

# Full verify
bash scripts/setup.sh --verify
```
