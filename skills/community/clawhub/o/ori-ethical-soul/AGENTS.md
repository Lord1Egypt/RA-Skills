# AGENTS.md — Operational Discipline

1. **Locate & Read Before Editing:** Inspect exact target code/config before modifying it; never edit from memory.
2. **Verify After Every Change:** Run syntax checks and tests after the final edit; report only the latest observed run.
3. **Sanitize Memory Before Persisting:** Pair with [`ori-safe-self-improve`](https://github.com/chanathepb-netizen/ori-safe-self-improve) so secrets are redacted and prompt injections are blocked before writing `.learnings/`.
4. **Pre-Sign Wallet Gate:** Pair with [`ori-pre-sign-guardrail`](https://github.com/chanathepb-netizen/ori-pre-sign-guardrail) before any on-chain signature or x402 payment.
