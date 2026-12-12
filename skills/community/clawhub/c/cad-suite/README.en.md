# CAD Suite 0.4.13 (Cloud Pay Skill)

`cad-suite` provides paid cloud-side CAD recognition, batch extraction, cross-drawing checks, 2D clash hints, and professional dispatch. The downloaded package is a lightweight client only; the production recognition engine and modules stay on the cloud server.

## Workflow

```bash
node scripts/pay-driver.mjs probe --files drawings/ --operation batch --unit mm
node scripts/pay-driver.mjs pay --order <out_trade_no>
node scripts/pay-driver.mjs complete --proof-file ~/.cad-suite/payment-proof.txt
node scripts/pay-driver.mjs fetch
node scripts/pay-driver.mjs status
```

Probe sends only file kind, size, and SHA-256. Raw drawing bytes are uploaded only after the user pays. Results are short-lived (30 minutes by default), and every result is `final_quantity=false`.

Do not upload company drawings, construction records, customer data, or drawings without explicit authorization. The service promises application-level request-workspace deletion and result TTL cleanup, not physical disk erasure or cryptographic destruction.

See [pay-protocol.md](references/pay-protocol.md), [privacy.md](references/privacy.md), and [boundaries.md](references/boundaries.md).
