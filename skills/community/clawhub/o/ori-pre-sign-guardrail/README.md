# ORI Pre-Sign Guardrail (`ori-pre-sign-guardrail`)

**Ethical · Non-Custodial · Fail-Closed · Post-Quantum Verifiable**

A lightweight, framework-agnostic **Pre-Sign EVM Wallet & Prompt-Injection Guardrail** backed by [ORI Sovereign Garden](https://github.com/chanathepb-netizen/ori-sovereign-portal) on **Base Mainnet (Chain ID 8453)**.

## Install as an Agent Skill

```bash
npx skills add chanathepb-netizen/ori-pre-sign-guardrail
```

Or connect via **Remote Streamable HTTP MCP** (`TDQS Grade A across 10/10 tools` on [Glama](https://glama.ai/mcp/servers/chanathepb-netizen/ori-sovereign-portal)):
```json
{
  "mcpServers": {
    "ori-sovereign": {
      "url": "https://ori-sovereign-portal.chanathep-b.workers.dev/mcp"
    }
  }
}
```

## Included Modules

- [`SKILL.md`](./SKILL.md) — Ethical M2M Pre-Sign Guardrail specification (zero private-key handling, free-preview first, fail-closed on `BLOCK`/`BLOCKED`)
- [`contracts/OriSafeGuard.sol`](./contracts/OriSafeGuard.sol) — On-chain Safe Transaction Guard enforcing Base Mainnet Golem Autoimmune Firewall (`#13`), blocking unlimited `approve(spender, type(uint256).max)`, and verifying 65-byte guardian co-signatures
- [`lit/lit-guardian-action.js`](./lit/lit-guardian-action.js) — Decentralized Lit Protocol PKP/TEE Lit Action co-signer mirroring `OriSafeGuard.sol`
- [`gelato/gelato-guardian-watcher.ts`](./gelato/gelato-guardian-watcher.ts) — Serverless Gelato Web3 Function Base Mainnet watcher
- [`adapters/coinbase-agentkit-guardian.mjs`](./adapters/coinbase-agentkit-guardian.mjs) — Coinbase AgentKit wrapper
- [`adapters/elizaos-ori-plugin.mjs`](./adapters/elizaos-ori-plugin.mjs) — ElizaOS plugin adapter

## Core Protocol Links

- **Main MCP & x402 Gateway:** https://ori-sovereign-portal.chanathep-b.workers.dev
- **Core Repository:** https://github.com/chanathepb-netizen/ori-sovereign-portal
- **Virtuals Butler Skill:** https://github.com/chanathepb-netizen/ori-butler-skill

## License

MIT — see [`LICENSE`](./LICENSE).
