---
name: authenticated-purchase
description: "Complete an authenticated purchase in a shopping app using workspace Vault secrets that never reach the model, pausing at a mandatory human approval gate before placing the order."
capabilities: [read, act, transact]
keywords: [purchase, checkout, vault, secrets, hitl, human-approval, transact]
platform: [android, ios]
---

# Authenticated purchase

Sign in and reach checkout in a shopping app using Lusor Vault secrets (`secrets: ["<slug>.<field>"]`) so credential values never enter the model context, pause in `awaiting_human` (`hitl_requested`) right before placing the order, and place the order only after explicit human confirmation through `session.answer()`.

## Capabilities and pause gates

- **Capabilities:** `read`, `act`, `transact`
- **Secret isolation:** Passes workspace Vault references in `phone.sessions.create({ secrets })`. Values are typed directly onto the phone and never sent in prompts or exposed to the model.
- **Pause gate:** Mandatory human approval before tapping Place your order. The runner reads the `hitl_requested` event from `session.events()`, verifies the reported order total against `MAX_TOTAL_USD`, displays the exact item, subtotal, tax, and total, and submits an order approval through `session.answer()` only after the human types `approve`.

## Inputs

| Environment variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `LUSOR_API_KEY` | Yes | | Lusor API key from the workspace sidebar |
| `LUSOR_DEVICE_ID` | No | First connected phone | Target phone id |
| `PURCHASE_ITEM` | No | `FNTCASE Magnetic Clear Case for iPhone 18 Pro` | Exact product to find and prepare for checkout |
| `MAX_TOTAL_USD` | No | `15` | Hard ceiling on order total including tax |
| `VAULT_SECRETS` | No | `amazon.email,amazon.password` | Comma-separated workspace Vault references (`<slug>.<field>`) |

Save the referenced credentials in the Lusor app under **Vault** before starting the run. Unknown references return `422 unknown_secret`.

## Run it

```bash
npm install
LUSOR_API_KEY="lusor_..." \
  VAULT_SECRETS="amazon.email,amazon.password" \
  PURCHASE_ITEM="FNTCASE Magnetic Clear Case for iPhone 18 Pro" \
  MAX_TOTAL_USD=15 \
  npm start
```

Typecheck the runner:

```bash
npm run typecheck
```

## Output

The runner validates and prints JSON matching [`output.schema.json`](output.schema.json). See [`sample-output.json`](sample-output.json) for a verified real-phone receipt (`FNTCASE Magnetic Clear Case for iPhone 18 Pro`, item `$7.98`, tax `$0.70`, total `$8.68`, `approvalGatePassed: true`, `secretExposedToModel: false`, `recording: "recording.mp4"`).

## Mandatory human approval before ordering

- Never place an order without pausing in `awaiting_human`, verifying the final item, tax, and order total against `MAX_TOTAL_USD`, and receiving an explicit `approve` answer.
- Never paste raw passwords, card numbers, or 2FA codes into prompts, logs, or source files. Always reference saved workspace Vault items via `secrets`.
- If the checkout total is missing, cannot be verified, or exceeds `MAX_TOTAL_USD`, the runner automatically declines the approval gate and cancels checkout.
