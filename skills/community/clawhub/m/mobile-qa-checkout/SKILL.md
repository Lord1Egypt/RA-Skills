---
name: mobile-qa-checkout
description: "Run an end-to-end checkout QA check in Swag Labs using deterministic page.snapshot() and generational ref taps with StaleRefError recovery, falling back to the AI agent on unexpected screens."
capabilities: [read, act]
keywords: [qa, checkout, e2e, swag-labs, snapshot-refs, stale-ref, mobile-testing]
platform: [android, ios]
---

# Mobile QA checkout

Run a deterministic mobile checkout smoke test from sign-in to Checkout Overview. The Kit uses `lusor.interact()` with a `page.*` script (`page.snapshot()`, `page.tap({ ref, seq })`, and `StaleRefError` recovery) for speed and repeatability, and falls back to an AI agent prompt turn on the same session when an unexpected screen interrupts the flow.

## Capabilities and pause gates

- **Capabilities:** `read`, `act`
- **Pause gate:** Stops on the Checkout Overview screen after confirming `FINISH` is visible. Never taps `FINISH` unless `ALLOW_FINISH=true` is explicitly requested.

## Inputs

| Environment variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `LUSOR_API_KEY` | Yes | | Lusor API key from the workspace sidebar |
| `LUSOR_DEVICE_ID` | No | First connected phone | Target phone id |
| `SWAG_APP_URL` | No | `app://com.swaglabsmobileapp` | App address to open |
| `SWAG_USERNAME` | No | `standard_user` | Swag Labs demo account username |
| `SWAG_PASSWORD` | No | `secret_sauce` | Swag Labs demo account password |
| `ALLOW_FINISH` | No | `false` | Set to `true` only when you explicitly want the test to tap Finish |

## Run it

```bash
npm install
LUSOR_API_KEY="lusor_..." npm start
```

Typecheck the runner without calling the API:

```bash
npm run typecheck
```

## Output

The runner validates and prints JSON matching [`output.schema.json`](output.schema.json). See [`sample-output.json`](sample-output.json) for a verified real-phone run (Sauce Labs Backpack `$29.99` and Sauce Labs Bike Light `$9.99`, item total `$39.98`, tax `$3.20`, total `$43.18`, paused with `finishVisible: true` and `finishTapped: false`).

## Do not order or tap Finish unless explicitly asked

- By default this Kit stops at Checkout Overview, verifies the line items, subtotal, tax, and total, confirms `FINISH` is visible, and leaves `finishTapped: false`.
- Only tap `FINISH` when the user explicitly asks to complete the order or sets `ALLOW_FINISH=true`.
