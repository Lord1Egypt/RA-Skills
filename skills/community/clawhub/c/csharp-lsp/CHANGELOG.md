# Changelog

## [1.2.4] - 2026-12-23

### Fixed
- A query that the language server did not answer within 30 seconds, or answered with an error, was reported as an empty result such as "Not found". It is now an error with a nonzero exit code
- `diagnostics` said "No diagnostics" when the server had not sent any yet; this is now an error too
- A query for a file that does not exist is now an error instead of an empty result
- The daemon wrote its pid file through an existing symlink. With `LSP_SOCK` in a directory shared with other users, one of them could have made it overwrite a file of yours. It now always creates a new file, readable only by you

### Changed
- CI runs the integration tests with .NET SDK 10 as well as 9

## [1.2.3] - 2026-12-23

### Fixed
- `setup.sh --verify` shut down the running daemon and deleted its socket and pid files, which broke queries in progress. It now uses its own daemon on a temporary socket, ignores the `LSP_*` variables of the caller, and removes the daemon and its files also on failure or Ctrl-C
- `setup.sh --verify` exited with 0 when the hover test returned a wrong result
- `SKILL.md` listed Windows as a supported platform, but the daemon cannot run there. WSL still works as Linux

### Changed
- `SKILL.md` declares `allowed-tools: ["exec"]`
- The troubleshooting guide no longer tells you to delete the socket and pid files by hand; the next query replaces those of a dead daemon

## [1.2.2] - 2026-12-23

### Fixed
- After the language server died, every later query failed with `BrokenPipeError`; the next query now starts a new server
- A server that dies during a query or during startup is reported as an error right away, instead of "Not found" or a wait for the full timeout
- A daemon that exits no longer deletes the socket and pid files of a newer daemon
- `SIGTERM` during server startup no longer hangs the daemon
- Paths with spaces, non-ASCII characters, `#` or `%` are percent-encoded in URIs and decoded in results. Diagnostics match even if the server encodes the URI differently
- The first query after a server start took about 32 seconds even for a small project; it now continues as soon as the solution is loaded
- Queries sent while the solution is loading no longer return "Not found", "No diagnostics" or other empty results. If loading takes longer than 90 seconds the query fails with "still loading" and can be repeated
- A workspace without `.sln`, `.slnx` or `.csproj` is reported as an error right away
- `setup.sh` installed csharp-ls 0.20.0 even with only .NET SDK 10, where it cannot load projects

### Changed
- `lsp-query shutdown` now ends the daemon process too, not only the language servers. `lsp-query shutdown csharp` still stops only the servers; any other name is an error
- The debug log is off by default. Set `LSP_DEBUG_LOG=<path>` to write one; it was always written to `/tmp/lsp-query-debug.log` before
- The ClawHub package no longer contains tests, CI files and the release guide
- `setup.sh` picks the csharp-ls version from the newest installed .NET SDK: 0.20.0 for 9, 0.28.0 for 10, 0.30.0 for 11. Running it again updates a 0.20.0 that cannot run; other mismatched versions are kept and the command to fix them is printed
- `setup.sh --verify` targets the installed SDK instead of always `net9.0`

### Removed
- Support for languages other than C#: Python, JavaScript/TypeScript, Rust, Go, C/C++, Bash, Java, CSS, HTML and JSON files are now refused
- The `LSP_LANG` environment variable
- The `lsp-query languages` command

### Upgrading
- Run `lsp-query shutdown` once after upgrading. A daemon started by an earlier version keeps running the old code until then or until it idles out

## [1.2.1] - 2026-12-23

### Fixed
- `workspace-symbols` without a file always failed with "Unsupported file type"; it now defaults to C#
- Files edited after the first query were answered from the old contents; changed files are now closed and reopened
- The daemon kept the workspace it was started with; `LSP_WORKSPACE` and `LSP_LANG` are now sent with every request and each workspace gets its own server

### Changed
- `setup.sh` no longer uses sudo or `SUDO_PASS`. It links into `/usr/local/bin` only if writable, otherwise `~/.local/bin`, and never overwrites an existing file
- `lsp-query servers` shows the workspace of each server

### Added
- `tests/unit_test.py` with a mock LSP server, runs without .NET or Docker

## [1.2.0] - 2026-03-05

### Changed
- SKILL.md rewritten in English (was Korean)
- Added ClawHub badge to README

### Added
- GitHub Actions workflow for automated ClawHub publish on tag push
- ClawHub install option in README

## [1.1.0] - 2026-03-05

### Changed
- Removed OmniSharp support — now csharp-ls only
- Self-contained: no longer depends on base `lsp` skill
- Rewrote SKILL.md for csharp-ls single-server focus

### Added
- `setup.sh` — idempotent one-time setup script with `--verify` option
- Docker-based clean environment testing
- `LSP_CSHARP_SERVER` env var removed (csharp-ls hardcoded)

### Fixed
- Server-to-client request handling (`client/registerCapability`, `workspace/configuration`, `window/workDoneProgress/create`)
- Solution loading wait logic (diagnostics-based, up to 30s)
- PATH detection for `~/.dotnet/tools`

## [1.0.0] - 2026-03-05

### Added
- Initial release
- csharp-ls integration via lsp-query daemon
- Hover, definition, references, symbols, diagnostics, workspace-symbols
- Daemon auto-fork on first call, 5-min idle shutdown
- Support for .sln and .csproj project detection
