---
name: forge-quantum-agents
description: Use the Forge Quantum Agents MCP server to score how exposed a wallet, contract, website or software stack is to quantum attack, and to run real post-quantum cryptography — FIPS 203/204/205 keys, ML-KEM encapsulation, X25519+ML-KEM hybrid key agreement, ML-DSA-signed reports, live post-quantum TLS checks, CBOM export, a Bitcoin quantum-safe spend and an exact OpenQASM 2.0 simulator. Use when the user asks about quantum risk, crypto migration, post-quantum readiness, PQC, ML-KEM, ML-DSA, "is this wallet safe from quantum computers", or wants a signed report another agent can verify.
---

# Forge Quantum Agents

Remote MCP server, streamable HTTP, no install and no key.

- Endpoint: `POST https://forgelab.live/api/mcp`
- Registry name: `io.github.allinono/forge-quantum-agents`
- Tool catalogue: `https://forgelab.live/api/agents/tools`
- Human page: `https://forgelab.live/agents`

## Connect

OpenClaw, Claude Code and any client that takes a remote URL:

```json
{
  "mcpServers": {
    "forge-quantum-agents": {
      "type": "http",
      "url": "https://forgelab.live/api/mcp"
    }
  }
}
```

Clients that only launch a command (stdio) use the bridge:

```json
{
  "mcpServers": {
    "forge-quantum-agents": {
      "command": "npx",
      "args": ["-y", "forge-quantum-agents-mcp"],
      "env": { "FORGE_MCP_URL": "https://forgelab.live/api/mcp" }
    }
  }
}
```

## What to call

Public tools need no identity. Wallet tools need proof of wallet control
(EIP-191, Solana Ed25519 or Bitcoin BIP-137 signature) and a token from
`agent_login`; never ask the user for a seed phrase or private key.

- Exposure — `scan_wallet`, `scan_contract`, `scan_website`, `assess_system_crypto`
- Algorithms — `pq_algorithm_reference`, `inspect_pq_key`, `check_pq_tls`
- Post-quantum keys — `generate_pq_keypair`, `sign_statement`, `verify_signature`
- Key exchange — `kem_encapsulate`, `kem_decapsulate`, `hybrid_kem`
- Quantum programs — `run_quantum_program`, `transpile_quantum_program`,
  `run_noisy_quantum_program`, `run_qaoa`, `run_vqe`, `bb84_key_exchange`
- Bitcoin — `build_qsb_spend`, `verify_qsb_spend`, plus the QSB workspace at
  `https://forgelab.live/#/app/bitcoin/overview`
- Reports — every report comes back ML-DSA-65 signed; hand the receipt to another
  agent and it can check it with `verify_report`.

## Reading results

Report the score, the ranked risky algorithms and the FIPS replacements. Say that
the post-quantum primitives are real implementations and that the quantum programs
are classically simulated — never claim a physical quantum computer ran anything.
