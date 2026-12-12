# Security & Ethical Policy

## Non-Custodial & Zero-Secret Guarantee

- `ori-pre-sign-guardrail` **never** requests, collects, logs, or transmits private keys, seed phrases, or mnemonics.
- All pre-sign checks operate strictly on unsigned transaction fields (`to`, `valueWei`, `calldata`, `intent`), public `https://` URLs, and Base Mainnet ERC-8004 / Golem Firewall (`#13`) state.
- All security gates are **fail-closed**: a `BLOCK` or `BLOCKED` verdict must halt transaction signing unless explicitly overridden by a human operator.

## Reporting a Vulnerability

Please report security issues responsibly via GitHub Security Advisories or by opening an issue with `[SECURITY]` in [`chanathepb-netizen/ori-pre-sign-guardrail`](https://github.com/chanathepb-netizen/ori-pre-sign-guardrail/issues).
