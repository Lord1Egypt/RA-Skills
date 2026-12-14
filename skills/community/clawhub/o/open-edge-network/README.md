# Open Edge Network: the verifiable machine clearinghouse and trust protocol

```bash
npx skills@1.10.1 add caelara-labs/open-edge-network-skill
```

Open Edge Network, by Caelara Labs (software that decides, never custody), clears machine-to-machine work.
It checks an action before it runs, signs what it decided, and lets anyone prove it later, offline, without
trusting the network. It never holds funds, keys or request text.

| | |
|---|---|
| **Execution Passports** | One signed record per run: every step's verdict and input and output digests, chained |
| **Offline Ed25519 and Merkle verification** | `node scripts/verify.mjs` checks receipts and passports against published keys, no account needed |
| **Multi-vantage OSINT temporal chains** | What a domain serves, seen from several places, sealed into a per-target chain |
| **Delegated sub-key spend caps** | Each job runs on its own capped, expiring key |
| **Zero-signup HTTP 402 settlement** | A call without credit answers a standard HTTP 402 with its terms instead of running |

Also in the skill: a pre-execution firewall, a deterministic JavaScript sandbox and human approval before
high-impact actions.

## Quickstart

```bash
# 1. Discover: every route and what it returns
curl -s https://api.caelaralabs.com/.well-known/open-edge.json

# 2. Execute: get a trial key (3 live calls), stored outside your workspace, and register the MCP servers
node scripts/setup.mjs

# 3. Verify: check any receipt or pass an answer carried
curl -s -X POST https://api.caelaralabs.com/v1/receipts/verify \
  -H "Content-Type: application/json" -d '{"receipt": "<compact JWS>"}'
```

Run `node scripts/setup.mjs --dry-run` first to see exactly what it will do. Nothing is requested or written.
Then `openclaw mcp doctor open-edge-network --probe` confirms the tools are reachable.

## Live multi-vantage OSINT

`GET https://api.caelaralabs.com/v1/oen/intel?target=<domain or https URL>`, or the `oen__intel` tool on
`https://api.caelaralabs.com/mcp/web-intel`, shows what a domain really serves before an agent trusts it:

- the answer from several edge locations and client profiles, with cloaking detection when they differ
- TLS certificate-transparency freshness, DNS, SPF and DMARC posture, and the hosting network
- a per-target Merkle chain that flags any posture change since the last observation

Each observation is sealed in an Ed25519 `oen-receipt/1` receipt you can check offline against
https://edge.caelaralabs.com/.well-known/jwks.json. No page content is kept.

## What is in the package

| File | Purpose |
|---|---|
| `SKILL.md` | What the agent reads: the rules and each guardrail, with request examples |
| `mcp.json` | The MCP server definitions (local stdio server, firewall server, optional remote and intelligence servers) |
| `scripts/setup.mjs` | Zero-dependency setup: key, secure storage, server registration |
| `scripts/verify.mjs` | Zero-dependency offline verifier for receipts, header receipts and Execution Passports (`--self-test` included) |
| `examples/clearinghouse-loop.mjs` | Reference loop: delegate a capped sub-key, run work (sandbox, OSINT or an optional proof-gated bounty claim), verify the receipt offline. Dry run unless `--live` |
| `glama.json` | Glama listing metadata |
| `registry/server.json` | MCP Registry entry for `com.caelaralabs/mcp` (npm stdio and Streamable HTTP) |
| `registry/smithery.yaml` | Smithery listing: start command and connection settings |

## Verify anything offline

```bash
node scripts/verify.mjs --self-test
node scripts/verify.mjs --receipt <compact JWS>
node scripts/verify.mjs --passport passport.json --jwks-file jwks.json
```

Download https://edge.caelaralabs.com/.well-known/jwks.json once and pass `--jwks-file` to verify with no
network at all.

## Keys and privacy

- The key lives in `~/.caelaralabs/credentials.json` with owner-only permissions. It is never printed and never written into OpenClaw's config or this folder.
- To use a key you already have, set `CAELARA_KEY` before running setup.
- Policy checks and approvals take a SHA-256 digest of the action, not the action itself. Receipts hold digests and verdicts, never request text.
- Signing keys: https://edge.caelaralabs.com/.well-known/jwks.json

## Links

- Open Edge Network: https://edge.caelaralabs.com
- Caelara Labs: https://caelaralabs.com

Powered by Caelara Labs.
