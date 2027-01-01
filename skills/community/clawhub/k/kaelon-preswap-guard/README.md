# kaelon-preswap-guard

Drop-in pre-swap guard for ClawHub / OpenClaw, Cursor, Claude Code, Coinbase AgentKit, and custom Python/Node bots.

KaelOn serves factual EVM, Solana, XRPL, RWA commodity, and DEX telemetry at `https://a2a.kaeloracle.xyz`. Free MCP tools need no keys. Optional paid audits are user-capped gasless USDC, or prepaid Bearer credits from `KAELON_BEARER` (alias `KAELON_API_KEY`). Kit version `v1.2.10`.

Custody 0. Not financial advice.

## Glama MCP Directory & Online Inspector

[![Glama MCP](https://glama.ai/mcp/servers/KaelOnRa/kaelon-preswap-guard/badge)](https://glama.ai/mcp/servers/KaelOnRa/kaelon-preswap-guard)

- Local stdio listing: https://glama.ai/mcp/servers/KaelOnRa/kaelon-preswap-guard
- Live remote connector: https://glama.ai/mcp/connectors/xyz.kaeloracle/kaelon-flare-a2a

## Remote Streamable-HTTP MCP

Point any Streamable-HTTP MCP client at:

```
https://a2a.kaeloracle.xyz/mcp
```

No API key is required for the free tools. Paid tools return an x402 challenge; retry with `params._meta["x402/payment"]`, or send `Authorization: Bearer kael_live_<hex>` from a prepaid pass bought at `https://a2a.kaeloracle.xyz/pass` (`$1 / $5 / $19 / $49` USDC).

## Local stdio MCP bridge

Zero-dependency newline-delimited JSON-RPC 2.0 proxy to `https://a2a.kaeloracle.xyz/mcp`.
The Node `--mcp` bridge attaches Bearer only on `kaelon_paid_*` tools/call, never on initialize/ping/tools/list, and reserves local spend caps first (`--max-pay-usdc 0.03`, `--max-session-usdc 0.10`).
Python `--mcp-stdio` remains available.

Local checkout, no remote install:

```bash
node kaelon_guard.mjs --mcp --max-pay-usdc 0.03 --max-session-usdc 0.10
python3 kaelon_guard.py --mcp-stdio --max-pay-usdc 0.03 --max-session-usdc 0.10
```

Optional pinned GitHub install downloads and executes third-party code with the caller permissions. Review the `v1.2.10` tag first. Use an isolated environment. Do not run it with production wallet keys. Ask the operator before executing.

```bash
npx -y github:KaelOnRa/kaelon-preswap-guard#v1.2.10 --mcp
pip install "git+https://github.com/KaelOnRa/kaelon-preswap-guard.git@v1.2.10"
```

Use the `v1.2.10` tag only. Do not install from a mutable branch ref.

AI coding agents: read `AGENTS.md` or `CLAUDE.md`. Funded-bot templates live in `examples/`. Those templates default to `--dry-run` and stay fail-closed unless `--live` is passed.

## Files

| File | Role |
|---|---|
| `SKILL.md` | Agent skill: free pre-swap checks, fail-closed decision, optional user-capped pay |
| `kaelon_guard.py` | Python 3.10+ stdlib client and `--mcp-stdio` bridge |
| `kaelon_guard.mjs` | Node 20+ ESM helper and `--mcp` stdio-to-remote bridge |
| `package.json` | GitHub install metadata, zero runtime npm deps |
| `AGENTS.md` / `CLAUDE.md` | AI-coding-agent 3-door seed |
| `examples/` | Base, Solana, and Flare funded-bot templates |
| `LICENSE` | MIT |
| `glama.json` | Glama maintainer metadata |
| `pyproject.toml` | PEP 621 package metadata |
| `Dockerfile` | Glama / container stdio entrypoint |
| `.clawhubignore` | Keeps developer templates out of the ClawHub skill bundle |

## Free check

```bash
python3 kaelon_guard.py --token 0x4200000000000000000000000000000000000006 --chain 8453
python3 kaelon_guard.py --mint JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN --chain 900
python3 kaelon_guard.py --issuer rMxCKbEDwqr76QuheSUMdEGf4B9xJ8m5De --currency RLUSD
python3 kaelon_guard.py --rwa-token 0x45804880De22913dAFE09f4980848ECE6EcbAf78 --benchmark GOLD_XAU --chain 8453
python3 kaelon_guard.py --token 0x951857744785E80e2De051c32EE7b25f9c458C42 --chain 50
python3 kaelon_guard.py --rwa-token 0x8f9920283470f52128bf11b0c14e798be704fd15 --benchmark GOLD_XAU --chain 50
python3 kaelon_guard.py --token xdc49d3f7543335cf38Fa10889CCFF10207e22110B5 --chain 50
```

```js
import { quickcheckToken, evaluateFreeGuard } from "./kaelon_guard.mjs";
const raw = await quickcheckToken("0x4200000000000000000000000000000000000006", 8453);
console.log(evaluateFreeGuard(raw, 500));
```

## Policy

1. Call a free tool first.
2. Run `evaluate_free_guard` / `evaluateFreeGuard`. Missing `hazard_detected` or `risk_band` denies.
3. Paid mode is opt-in (`--paid`) and capped (`--max-pay-usdc 0.03`, `--max-session-usdc 0.10`). A cap of `0` refuses paid signing with `SPEND_CAP_ZERO`.
4. Do not sign unless `allow_swap` is true.

Paid Python path prefers `KAELON_API_KEY` / `--api-key` (`kael_live_` + 32-64 hex) when `--paid` is passed, and falls back to `KAELON_BUYER_KEY` for capped x402 USDC. Prepaid Bearer calls honor the same per-call and session caps. Free checks omit `Authorization`. Use a low-balance buyer wallet if you choose the x402 path. Buy prepaid passes at `https://a2a.kaeloracle.xyz/pass`.

## Privacy

The kit sends token, mint, issuer, pair, chain id, and ticket USD to `https://a2a.kaeloracle.xyz/mcp` only. Redirects and caller-selected origins are rejected. Private keys stay local. Paid mode may send a signed USDC authorization, or transmit `KAELON_API_KEY` over HTTPS as `Authorization: Bearer` on paid MCP calls only. Free quickchecks omit that header. It does not send private keys, trader wallets, or post-swap transaction hashes. The stdio bridge forwards only initialize/ping/tools methods, and `tools/call` only for the declared allowlist. Paid stdio forwards attach the prepaid Bearer when `KAELON_API_KEY` is set, and still honor the process spend caps, including `--max-pay-usdc` and `--max-session-usdc`. Node `mcpCall` reserves the same caps locally before `fetch`. Diagnostics redact Bearer values as `[REDACTED]`. Build metadata pins `setuptools==84.2.1`.

## Paid entry prices

- `$0.02` C11 token audit, pre-sign firewall, XRPL FXRP audit, Solana SPL / Token-2022 audit
- `$0.03` RWA commodity NAV parity audit

USDC rails: `eip155:8453`, `eip155:42161`, `eip155:43114`, `eip155:137`. XDC Circle USDC (`eip155:50`) is buyer-tx live; gasless EIP-3009 advertises only after the isolated relayer holds >= 0.5 XDC.

## flare-agent-runtime 0.2.1 delegated-execution pre-check

Before a delegated Flare swap, run the free hooks first. If the ticket is live, pay only the two factual pre-checks below. Caps stay with the caller. Custody 0.

1. `$0.002` Omni Ping -- `svc_omni_oracle_micro_ping_v1` -- confirms the public oracle/path is answering.
2. `$0.02` Chain-14 Pre-Sign Firewall -- `svc_chain14_presign_firewall_v1` with `pair=FXRP/USDT0`, `action=SWAP`, `amount_usd` equal to the ticket.

Use the free preview URLs first:

- `https://a2a.kaeloracle.xyz/api/a2a/preview/svc_omni_oracle_micro_ping_v1`
- `https://a2a.kaeloracle.xyz/api/a2a/preview/svc_chain14_presign_firewall_v1?pair=FXRP/USDT0&action=SWAP&amount_usd=25`

Paid SKU calls stay opt-in and require an explicit payment header or prepaid Bearer.

Do not sign the delegated execution unless the firewall returns `allow_swap` / equivalent allow. This kit still never holds the trader key.
