# Changelog

## 1.1.1 (2026-12-05)

- Reject redirects before urllib parses their `Location`, including malformed targets, and reject invalid initial URLs/userinfo before credential access or transport. CLI regression tests verify sanitized errors; a trusted local TLS fixture verifies that an HTTPS-to-HTTP redirect cannot forward a synthetic key or session.
- Declare the documentation-only tool/network scope without granting new runtime permissions. Add Python 3.8, 3.12 and 3.14 CI coverage for the documented minimum and current runtimes.

- Security: `scripts/mcp_call.py` no longer follows HTTP redirects. Python's urllib copied every request header, including `X-Goog-Api-Key` and `Mcp-Session-Id`, onto the redirected request, to any host. A redirect is now reported as an HTTP error. The Google key is sent only to the exact origin `https://developerknowledge.googleapis.com` (default port, no user info). Regression tests cover 301, 302, 303, 307 and 308 at every lifecycle step and to other origins, the same origin and relative targets: the destination is never contacted, no later step runs, and the CLI error names no location or session. An endpoint that redirects, even to itself, now fails; confirm its canonical URL in the vendor's documentation. Google fallback domains are now links.

## 1.1.0 (2026-12-04)

- Add `scripts/mcp_call.py`, a standard-library helper that performs initialization, session and JSON/SSE handling for one lookup, so the skill works without an MCP client again. It sends `GOOGLE_DEVELOPER_KNOWLEDGE_API_KEY`, when set, only to Google's HTTPS endpoint. Offline protocol tests cover sessions, SSE, errors and key scoping.
- Use connected tools or an available MCP client instead of assuming stateless HTTP. Document initialization/session recovery and complete JSON/SSE decoding before selecting evidence.
- Follow live tool schemas, broaden Google official-domain fallback and reconcile documentation by version, deployment, region and SKU. Report deprecated or unstated status and search gaps without inferring lack of support.
- Allow natural answers with citations and gaps; clarify selection beside Microsoft Learn MCP. Add developer-only offline checks and a manual public endpoint smoke recipe.

## 1.0.6 (2026-12-01)

- Documentation only: Add a direct README link to vendor-specific setup notes. Include the existing repository badge in the registry README. Agent instructions, code, operational references, tests, templates, dependencies and configuration are unchanged.

## 1.0.4 (2026-11-16)

- Documentation only: Add concise README navigation to the workflow, installation, server access, package contents and release history. Agent instructions, code, operational references, examples, templates, dependencies and configuration are unchanged.

## 1.0.2

- Point the skill homepage, README links and clone command at the renamed repository, `Ricardodpalmeida/multicloud-docs`. The skill identifier, install commands, lookup workflow, endpoints and limits are unchanged.

## 1.0.1

- Rename the public presentation to Multi-cloud Docs and clarify the description: an agent skill for official cloud and AI documentation via MCP.
- Update README branding and light/dark banners. Keep MCP as a discovery topic.
- Preserve the technical skill identifier, repository URLs, installation commands, lookup workflow, endpoints, usage criteria and limits.

## 1.0.0

- Initial release: one skill for the first-party documentation MCP servers of Microsoft, AWS, Google, Cloudflare, OpenAI and Anthropic, with a stateless single-request access path and a web fallback for vendors without a server.
- Checked 2026-11-15 with agent runs on OpenClaw 2026.11.2: correct, cited answers for AWS, Cloudflare, OpenAI, Anthropic, Azure, Google without a key and Oracle.
