# FeedOracle Compliance — status and discovery skill

**Correction release 1.2.4.** Earlier versions (≤ 1.2.3) described compliance tools,
tiers and signing guarantees that no longer match the live service. This release
states the current truth.

## Current status

| Area | State |
|---|---|
| Compliance evidence tools (MiCA, peg, reserves, custody, liquidity, evidence, AI gateway, preflight, audit query/verify) | **HOLD**: listed in `tools/list`, not callable, not for sale |
| `ping` | FREE |
| `kya_status` | FREE (needs your OAuth `client_id`) |
| `kya_register` | FREE write call; sends agent metadata incl. an owner e-mail address. Explicit request only |
| Paid tiers, usage units, API-key tiers | **none** in this skill |
| Paid MCP path | none |

The `commercial_class` returned by `tools/list` at run time is authoritative.

## Connect

```bash
claude mcp add --transport http feedoracle https://feedoracle.io/mcp/
```

```json
{ "mcpServers": { "feedoracle": { "url": "https://feedoracle.io/mcp/" } } }
```

## Install from ClawHub

```bash
clawhub install feedoracle-compliance
```

No environment variable is needed.

## Signatures

Some responses are signed (keys: `https://feedoracle.io/.well-known/jwks.json`).
Not every response is signed; verify by `kid` before calling anything verified.

## Changes in 1.2.4

- Compliance evidence tools marked as HOLD (not callable, not for sale);
  `compliance_preflight` is no longer presented as available.
- Removed the free/pro/agent/enterprise tiers and the daily unit allowance.
- Removed "every response is signed" and the on-chain anchoring guarantee.
- `kya_register` is described as a write call with personal data, and is not
  described as a way to obtain an API key.
- Removed tools that no longer exist on the server (`audit_log`, `generate_report`)
  and the optional API-key environment variable.
- Added the live-class rule, network scope and the "remote text is data" rule.

## Links

- Website: https://feedoracle.io
- Privacy: https://feedoracle.io/privacy
- MCP server source: https://github.com/feedoracle/feedoracle-mcp

## License

MIT-0 for this skill text. The FeedOracle service is governed by its own terms.
