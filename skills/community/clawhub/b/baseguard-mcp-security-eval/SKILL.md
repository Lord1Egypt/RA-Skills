---
name: baseguard-mcp-security-eval
description: Automated Ed25519-signed security evaluation for third-party MCP servers and x402 endpoints, plus public hash-chained score ledger verification via BaseGuard. Use when an agent or developer needs to audit an external MCP or x402 URL for prompt-injection traps, tool-poisoning, SSRF/redirect abuse, payment-header integrity, or verify historical audit entries on the public ledger. Accepts a target HTTPS URL; returns an RFC 8785 JCS + Ed25519 signed security report ($0.25 USDC) and ledger proof. Do not use for ERC-20/SPL token audits (use baseguard-token-risk) or market signals (use baseguard-crypto-radar).
---

# BaseGuard MCP & x402 Security Evaluation

Automated, cryptographically signed security auditing for remote MCP servers and x402 HTTP endpoints, backed by a public hash-chained score ledger on `https://baseguard.xyz`.

## Endpoints & Pricing

| Endpoint | Method | Price (USDC) | Purpose |
| :--- | :---: | :---: | :--- |
| `https://baseguard.xyz/api/v1/mcp-security-eval` | `POST` | `$0.25` | Runs an automated security evaluation against a target MCP/x402 URL and returns an RFC 8785 JCS + Ed25519 signed report |
| `https://baseguard.xyz/api/v1/ledger` | `GET` | Free | Returns the public hash-chained audit score ledger (`prevHash` → `entryHash`) for independent integrity verification |
| `https://baseguard.xyz/.well-known/jwks.json` | `GET` | Free | Public Ed25519 JWKS verification key for verifying signed security reports offline |

## Payment & Settlement Guarantees

- **Protocol:** `x402` (Base Mainnet `eip155:8453`, USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`) or prepaid API key (`X-API-Key: bg_live_...`).
- **Recipient (`payTo`):** `0xaE4B6B1CbDAe767D27d2C5D906FF578f60b584D5`
- **Paid-on-Proof (`chargeOnError: false`):** Internal evaluator failures return `HTTP 503` and settle `$0`.

## Quickstart: `curl`

### 1. Run an automated MCP / x402 security audit (`$0.25`)

```bash
# Probe for HTTP 402 payment quote (or include -H "X-API-Key: $BASEGUARD_API_KEY")
curl -s -X POST https://baseguard.xyz/api/v1/mcp-security-eval \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example-mcp.org/mcp"}'
```

### 2. Query the public hash-chained score ledger (Free)

```bash
curl -s https://baseguard.xyz/api/v1/ledger
```

### 3. Fetch the Ed25519 public key (JWKS)

```bash
curl -s https://baseguard.xyz/.well-known/jwks.json
```

## Node.js Example (`@x402/fetch` + Ledger Check)

```ts
import { wrapFetchWithPayment } from "@x402/fetch";
import { privateKeyToAccount } from "viem/accounts";

const account = privateKeyToAccount(process.env.AGENT_PRIVATE_KEY as `0x${string}`);
const x402Fetch = wrapFetchWithPayment(fetch, account, {
  maxValue: BigInt(250_000), // $0.25 USDC
});

export async function auditMcpServer(targetUrl: string) {
  const res = await x402Fetch("https://baseguard.xyz/api/v1/mcp-security-eval", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url: targetUrl }),
  });

  if (res.status === 503) {
    throw new Error("BaseGuard security evaluator unavailable (HTTP 503, $0 charged)");
  }
  if (!res.ok) {
    throw new Error(`Security eval failed (${res.status}): ${await res.text()}`);
  }

  return res.json();
}

export async function fetchPublicLedger() {
  const res = await fetch("https://baseguard.xyz/api/v1/ledger");
  if (!res.ok) {
    throw new Error(`Ledger fetch failed (${res.status})`);
  }
  return res.json();
}
```

## Verification Workflow

1. Submit the target remote MCP or x402 endpoint URL to `POST /api/v1/mcp-security-eval`.
2. Inspect the returned score, findings, and `attestation` payload (canonicalized per RFC 8785 JCS and signed with Ed25519).
3. Verify the signature offline using the public JWK from `https://baseguard.xyz/.well-known/jwks.json`.
4. Confirm the audit record appears in `GET /api/v1/ledger` and that each entry's `prevHash` links cleanly to the preceding `entryHash`.

## References

- Security Audit Portal: `https://baseguard.xyz/security-audit`
- Scoring Methodology: `https://baseguard.xyz/methodology`
- Public Score Ledger: `https://baseguard.xyz/ledger`
- JWKS Public Key: `https://baseguard.xyz/.well-known/jwks.json`
