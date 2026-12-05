# Learn MCP setup and recovery

Baseline checked 2026-10-30: Learn CLI 1.0.0 discovery, search, fetch and code search. Confirm the installed OpenClaw version before changing configuration; its [registry documentation](https://docs.openclaw.ai/cli/mcp/registry) governs Gateway ownership.

## OpenClaw native MCP

`openclaw mcp list`, `show`, `status` and `doctor` without `--probe` inspect saved configuration while the Gateway runs. A saved definition does not prove tool reachability or visibility to the intended agent.

The registry documentation checked 2026-12-04 allows saved-server mutations (`add`, `set`, `configure`, `tools`, `unset`) through the running Gateway, which owns config writes. With it stopped, these commands acquire exclusive local state ownership. Confirm installed-version support rather than assuming older builds behave the same. For an authorized addition while the Gateway runs, skip the default live probe:

```bash
openclaw mcp add mslearn --url https://learn.microsoft.com/api/mcp --transport streamable-http --no-probe
openclaw mcp status --verbose
```

Native `probe`, `doctor --probe`, `configure --probe` and the default `add` probe remain offline-only (Gateway stopped, not network-disconnected). Only during authorized stopped-Gateway maintenance:

```bash
openclaw mcp doctor mslearn --probe
```

Do not stop the Gateway merely for a lookup. Use connected tools or an existing standalone client while it runs; a saved definition or static check alone is not live validation.

Use explicit Streamable HTTP; older builds can default to SSE. Verify tools in the intended agent after the applicable reload/restart. `openclaw mcp reload` affects only its CLI process, not another Gateway. Agent/runtime filters still apply.

Within an authorized configuration change, `openclaw mcp tools mslearn --include 'microsoft_docs_search,microsoft_docs_fetch'` restricts saved tools; `openclaw mcp unset mslearn` removes the definition. Do not reset unrelated configuration.

## Standalone clients

Use connected tools or an existing compatible client first. The official Learn CLI is an optional supported client requiring **Node.js 22+** and npm. These pinned examples retain the 2026-10-30 tested baseline (1.0.0), not a claim about later versions. `npx` can download and execute package code; it is not a zero-install HTTP request. Use it only within authorized dependency use, not automatically when a tool is missing.

```bash
npx -y @microsoft/learn-cli@1.0.0 search "Azure Functions Flex Consumption timeout" --json
npx -y @microsoft/learn-cli@1.0.0 fetch "<learn URL>" --section "<heading>" --max-chars 6000
npx -y @microsoft/learn-cli@1.0.0 code-search "upload blob with managed identity" --language python --json
npx -y @microsoft/learn-cli@1.0.0 doctor --format json
```

`doctor` checks runtime, endpoint, handshake and tools. `mslearn setup` installs Microsoft's own discovery skill and is unnecessary here. Review release notes before changing the pin.

For an **existing mcporter host**, discover schemas and call without saving configuration:

```bash
mcporter list https://learn.microsoft.com/api/mcp --schema --json
mcporter call https://learn.microsoft.com/api/mcp.microsoft_docs_search query="Azure Functions triggers" --output json
```

Ad-hoc discovery, search, fetch and code search were exercised with installed mcporter 0.7.3 on 2026-12-04; persistent setup below retains its separate 0.16.0 syntax baseline. Output modes vary by version: 0.7.3 rendered fetch `--output json` as JavaScript inspection text, not valid JSON. Do not feed it to a JSON parser or treat byte-truncated output as complete evidence.

For requested persistent setup (syntax baseline 0.16.0):

```bash
mcporter config add mslearn https://learn.microsoft.com/api/mcp --scope home
mcporter list mslearn --schema
mcporter call mslearn.microsoft_code_sample_search query="Python blob upload" language=python --output json
```

Removal: `mcporter config remove mslearn`. Its `./config/mcporter.json` and `~/.mcporter/mcporter.json` use `mcpServers`; OpenClaw's registry is separate. The older `config add --name ... --url ... --type http` form is invalid.

## Protocol and direct HTTP

Microsoft [documents MCP as a dynamic protocol](https://github.com/MicrosoftDocs/mcp#%EF%B8%8F-building-a-custom-client), with live discovery and schema refresh. Prefer a supported client to a hand-built `curl` fallback. Follow the [MCP lifecycle](https://modelcontextprotocol.io/specification/2025-03-26/basic/lifecycle) and [Streamable HTTP transport](https://modelcontextprotocol.io/specification/2025-03-26/basic/transports): initialize, negotiate the protocol version, send `notifications/initialized`, then discover and call tools. If initialization returns `Mcp-Session-Id`, preserve it on subsequent requests; a session-expiry 404 requires reinitialization. Support both `application/json` and `text/event-stream`, match response IDs, and check protocol/tool errors before selecting evidence.

A 2026-12-04 public read-only probe negotiated 2025-03-26 and returned SSE with a session header (server 1.0.0). A separate sessionless `tools/list` returned 200, but that does not establish a stateless contract. No one-shot direct HTTP fallback is provided. If direct integration becomes necessary, verify current official requirements and live behavior rather than omitting lifecycle/session steps.

## Recovery

| Symptom | Check |
| --- | --- |
| Saved server, missing tools | Agent filters, runtime availability and reload requirements |
| Probe refuses during operation | Native live probes require stopped-Gateway maintenance; use an existing client for lookup, not an unrequested stop |
| `add` refuses while Gateway runs | For authorized setup, use `--no-probe` on a supported build; verify in the intended agent |
| Connection failure | CLI `doctor`, host DNS/proxy |
| Unknown tool/parameter | Refresh live schemas through the existing client; do not assume every tool takes `query` |
| Missing/expired session | Let the compatible client initialize or reinitialize; preserve negotiated session/version headers |
| HTTP 429/repeated timeouts | Stop; report unavailable evidence |
| HTTP 405 from endpoint in browser | Use an MCP client; browser GET is not discovery |
| Off-topic results | Add product, feature and version/SKU |

Experimental [Microsoft profiles](https://github.com/MicrosoftDocs/mcp) can change: `?maxTokenBudget=2000` approximately limits search tokens; `/openai-compatible` targets Deep Research clients and is unnecessary for this workflow.

Sources: [Microsoft MCP](https://github.com/MicrosoftDocs/mcp), [release notes](https://learn.microsoft.com/en-us/training/support/mcp-release-notes), [CLI](https://www.npmjs.com/package/@microsoft/learn-cli), [OpenClaw registry](https://docs.openclaw.ai/cli/mcp/registry).
