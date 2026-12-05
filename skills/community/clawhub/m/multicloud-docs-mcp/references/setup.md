# Setup and recovery

Use the [main workflow](../SKILL.md) with connected native tools first. The original 2026-11-15 baseline is historical evidence, not a guarantee of current schemas or stateless behavior.

## Bundled helper

`scripts/mcp_call.py` needs only Python 3.8+. It runs `initialize`, `notifications/initialized` and one `tools/list` or `tools/call`, sends the negotiated `MCP-Protocol-Version` and any `Mcp-Session-Id`, reads the complete JSON or SSE body, matches the response ID and prints the decoded result as JSON. It exits 1 on HTTP, protocol or tool errors and never prints session IDs or saves anything:

```bash
python3 scripts/mcp_call.py https://knowledge-mcp.global.api.aws --list
python3 scripts/mcp_call.py https://knowledge-mcp.global.api.aws aws___search_documentation '{"search_phrase":"Lambda maximum function timeout","limit":3}'
```

Malformed URLs/ports, missing hosts, non-HTTP(S) schemes and URL userinfo are rejected before credential access or network activity, with an error that does not quote the input. All redirect statuses are rejected before parsing `Location`, including malformed targets; the target and session/key values are omitted from the error. Default TLS certificate and hostname verification remain enabled.

Each run is a fresh session; it does not resume expired ones. Google's server lists tools without a key but refuses tool calls (HTTP 403) without one. If `GOOGLE_DEVELOPER_KNOWLEDGE_API_KEY` is set, the helper sends it as `X-Goog-Api-Key`, only to `https://developerknowledge.googleapis.com` on the default port; the helper never follows redirects, so the key and session ID cannot reach another URL (a redirect fails as `HTTP 3xx (redirects are not followed)`: confirm the canonical endpoint in the vendor's documentation and start a new call, never retry the redirect target); otherwise use an authenticated client or the official-domain fallback there. Checked live on 2026-12-04 with search, read and `--list` calls against Microsoft, AWS, Cloudflare, OpenAI and Anthropic, and `--list` against Google.

## Optional client and response handling

Use an existing client that supports Streamable HTTP, such as your agent's native MCP connection or [MCPorter](https://github.com/steipete/mcporter/blob/main/docs/adhoc.md). No CLI installation or persistent registration is required by this skill. If neither a client nor the helper works, use ordinary official-domain web tools and disclose that gap.

For an already-installed MCPorter, this ad-hoc example discovers the live schema before searching (CLI flags checked with 0.7.3; see its installed help for other versions):

```bash
mcporter list https://knowledge-mcp.global.api.aws --schema --all-parameters --json
mcporter call --http-url https://knowledge-mcp.global.api.aws \
  --tool aws___search_documentation \
  --args '{"search_phrase":"Lambda maximum function timeout","limit":3}' \
  --output json --timeout 30000 > response.json
```

Do not pass `--persist`. Consume the full response, check the command outcome and parse `response.json` with `json.load`/`jq` before selecting evidence. Check JSON-RPC `error`, MCP `isError` and vendor error/status fields even after HTTP 200 or CLI exit 0. MCPorter 0.7.3 `--output json` produced valid JSON for AWS, Microsoft and OpenAI searches. For Cloudflare/Anthropic text-only results, both JSON and raw modes produced JavaScript-style inspected text; raw mode also failed JSON decoding for AWS. A mode name alone does not guarantee machine-readable output. If decoding fails, do not evaluate that text or claim a structured result: use another available supported client/inspector, or official-domain web tools and disclose the limitation. Delete temporary response files when done.

For raw HTTP diagnostics, use a supported client's protocol inspector where possible. [MCP lifecycle](https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle) starts with `initialize`, version negotiation and `notifications/initialized`. [Streamable HTTP](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports) requires the negotiated `MCP-Protocol-Version` on subsequent requests and any returned `Mcp-Session-Id`. A server accepting a direct POST today does not make all endpoints stateless or remove lifecycle requirements. Let a client manage this exchange; do not copy a session ID between vendors or log session headers.

The following are JSON-RPC **message bodies**, not a standalone HTTP session recipe. After successful client initialization, discover tools:

```json
{"jsonrpc":"2.0","id":1,"method":"tools/list"}
```

Then use the discovered tool's own argument schema, for example:

```json
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"aws___search_documentation","arguments":{"search_phrase":"Lambda maximum function timeout","limit":3}}}
```

For JSON transport, decode the complete object. For SSE, let the client assemble events (including multiline `data:` fields), decode each complete JSON-RPC message, and match the response ID; notifications are not the answer. Reject malformed, incomplete or timed-out responses. Only after decoding, select complete result records or relevant paragraphs while retaining titles/URLs and marking omissions. Prefer schema-supported `limit`, pagination, offsets or anchors; a large response alone is not a reason to clip transport bytes. Never evaluate returned text as code.

## Vendor notes

| Vendor | Server | Auth | Notes |
| --- | --- | --- | --- |
| Microsoft | Microsoft Learn MCP Server | none | No `locale` or `product` arguments; search returns Q&A and blog items too, prefer product docs; `microsoft_docs_fetch` reads only `learn.microsoft.com` pages |
| AWS | AWSKnowledgeMCP | none | `topics` narrows search (`reference_documentation`, `troubleshooting`, `cdk_docs`, `cloudformation` and others); `aws___read_documentation` pages with `start_index` |
| Google | Developer Knowledge API | API key or supported OAuth/ADC | Check current release status and language coverage; covers Google Cloud, Firebase, Android, Chrome, Flutter, Gemini API and more; `get_documents` takes `names` exactly as search returns them; `answer_query` has a small daily quota, prefer search |
| Cloudflare | docs-ai-search | none | One search tool; results include page text and can be large; select evidence only after decoding the full response |
| OpenAI | openai-docs-mcp | none | Search hits often carry no text and stay large even with `limit`: read the page with `fetch_openai_doc`; `get_openapi_spec` returns one endpoint's schema |
| Anthropic | claude-platform-docs | none | Claude API, SDKs and Managed Agents; `get_doc` accepts a search result URL or a path starting with `/docs/en/`; `sdk_languages` (for example `["python"]`) trims code samples and shortens long pages |

Google key: in a Google Cloud project, enable the Developer Knowledge API and restrict the API key to that API. Existing client configuration may resolve `GOOGLE_DEVELOPER_KNOWLEDGE_API_KEY`; send it only in the `X-Goog-Api-Key` header, never in the URL or logs. Google's official guide also documents OAuth/ADC for supported clients; prefer existing authorized authentication rather than creating credentials for a lookup. Consult current project quotas rather than assuming a fixed allowance. Without authentication, use the relevant product domain, including Cloud, Firebase, Android or Gemini API docs.

## OpenClaw native MCP (optional)

Registration is optional: it gives agents typed tools in place of a shell call, and the skill uses connected tools first when they exist. Confirm the installed OpenClaw version first; its [registry documentation](https://docs.openclaw.ai/cli/mcp/registry) governs Gateway ownership. The documentation checked on 2026-12-04 permits saved mutations (`add`, `set`, `configure`, `tools`, `unset`) through a running Gateway; `add` needs `--no-probe` in that case. These save definitions, not proof of connectivity. Older installed versions may differ.

```bash
openclaw mcp add aws-docs --url https://knowledge-mcp.global.api.aws --transport streamable-http --no-probe \
  --include 'aws___search_documentation,aws___read_documentation,aws___get_regional_availability'
openclaw mcp set google-docs '{"url":"https://developerknowledge.googleapis.com/mcp","transport":"streamable-http","headers":{"X-Goog-Api-Key":"${GOOGLE_DEVELOPER_KNOWLEDGE_API_KEY}"},"toolFilter":{"include":["search_documents","get_documents"]}}'
openclaw mcp doctor aws-docs
```

`doctor` without `--probe` is a static check available while the Gateway runs. Live `probe`, `doctor --probe`, `configure --probe` and the default probe during `add` remain offline-only under the checked documentation. Do not stop a Gateway merely for a lookup; use connected tools, an available client or official-domain web tools instead.

Use explicit Streamable HTTP; without it OpenClaw assumes SSE. Keep an include filter so only search and read tools are exposed. Remove with `openclaw mcp unset <name>`. Do not reset unrelated configuration.

## Recovery

| Symptom | Check |
| --- | --- |
| Unknown tool or argument | `tools/list` on the same endpoint, then use the live schema |
| Google answers "Permission denied on the service" | Key missing, API not enabled on the key's project, or key restricted to other APIs |
| HTTP 400, missing session or uninitialized error | Reconnect using a supported Streamable HTTP client so it initializes, negotiates the version and retains `Mcp-Session-Id`; do not retry an unchanged bare POST |
| HTTP 404 with a session | Client must initialize a new session without the expired ID |
| HTTP 405 or HTML from an endpoint | Check endpoint/transport and response content type; a browser GET is not a tool invocation |
| Empty or cut result | Validate full JSON/SSE and check errors first; then refine, page or select intact evidence; for OpenAI read the page |
| HTTP 429 or repeated timeouts | Stop; report unavailable evidence |
| Off-topic results | Add product, feature and version or tier to the query |
| Saved server, missing tools | Agent tool filters, runtime availability and reload requirements |

Sources: [Microsoft Learn MCP](https://github.com/MicrosoftDocs/mcp), [AWS Knowledge MCP](https://awslabs.github.io/mcp/servers/aws-knowledge-mcp-server), [Google Developer Knowledge MCP](https://developers.google.com/knowledge/mcp), [Cloudflare MCP servers](https://developers.cloudflare.com/agents/model-context-protocol/mcp-servers-for-cloudflare), [OpenAI Docs MCP](https://developers.openai.com/api/docs/docs-mcp), [Claude Platform docs MCP](https://platform.claude.com/docs/mcp), [OpenClaw registry](https://docs.openclaw.ai/cli/mcp/registry).
