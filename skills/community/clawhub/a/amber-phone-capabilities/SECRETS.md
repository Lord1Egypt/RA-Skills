# Vault-backed credentials

New interactive setup defaults to vault storage. Existing installations continue using their current environment/token-file configuration until explicitly migrated. No live installation is changed by installing this code.

## Backends

- **macOS Keychain**: encrypted system credential store; reads use `/usr/bin/security`. Initial writes use bundled `runtime/keychain-write.swift` and Apple's Security framework, with JSON on stdin (not secret command arguments). Requires macOS, unlocked login Keychain, and Swift/Xcode Command Line Tools during setup/migration. Keychain access controls may prompt on first use. Startup still needs Keychain access under the same logged-in account; unattended/reboot access must be verified on your machine.
- **1Password**: requires separately installed `op` CLI with access to the target vault. Uses `op item create` with JSON stdin, then `op read` reference resolution. Existing desktop CLI integration or externally provisioned service-account authentication is required. Amber never writes a service-account bootstrap token to disk. Desktop approval/unlock is not guaranteed unattended; arrange service credentials outside Amber for headless use. `OP_*` authentication variables are passed only to the trusted `op` subprocess, not API keys to arbitrary helpers.

Claude's own login storage is not a general Amber vault. OpenClaw protected egress substitution is not used here: webhook verification needs actual secrets in trusted runtime memory, and Amber remains standalone/MCP compatible. OpenClaw's built-in protected store is not an encrypted-at-rest replacement for Keychain or 1Password.

## Existing installation migration

Stop the bridge, dashboard, MCP client and other Amber processes together first. Run the migration locally through a trusted terminal or authorized local operator tooling. Never put credential values into agent chat or command arguments. From the installation's `runtime/`:

```
npm run secrets:migrate -- keychain
# or, after authenticating op CLI:
npm run secrets:migrate -- 1password YOUR_VAULT_NAME_OR_ID
npm run validate
npm run build
```

No paid APIs/calls are made by migration. It reads this installation's existing `.env`, preserves the current bridge credential, creates a fresh uniquely named vault item/service, and verifies every value by reading it back. It then replaces `.env` with parsed non-secret assignments plus `AMBER_SECRETS_FILE=secrets-<id>.json`, saves references only, and deletes the validated legacy bridge-token file. Non-secret configuration (phone numbers, IDs and identity fields) still needs normal privacy protection. Exported Amber secret variables must first be unset; migration cannot erase them from their original source.

Before vault readback succeeds, the original `.env` remains unchanged. A failed write can leave a newly created unused vault item/service; inspect/remove that unused item after resolving the error. Config activation writes an owner-only non-secret reference file before atomically replacing `.env`. An interruption before activation leaves the original configuration active and the reference file available for recovery; an interruption after activation leaves the complete vault references active. If recovering a pre-activation interruption, inspect the `secrets-*.json` reference file and matching `.vault-config-*` temporary configuration locally before completing activation; do not blindly create another vault item. Make a private non-secret reference/config recovery copy after migration. Previous plaintext backups, filesystem snapshots, shell environments and memory are not securely erased; rotate any previously exposed credentials.

Restart all components together, check bridge health, dashboard/MCP authentication and signed webhook checks, then perform an explicitly approved test call. No live paid call is part of automated tests.

## References and failure behavior

Reference file format (no values):

```
{
  "version": 1,
  "items": {
    "OPENAI_API_KEY": {"provider":"1password","reference":"op://VAULT_ID/ITEM_ID/OPENAI_API_KEY"},
    "BRIDGE_API_TOKEN": {"provider":"keychain","service":"Amber.INSTALLATION_ID","account":"BRIDGE_API_TOKEN"}
  }
}
```

Supported secret names: `OPENAI_API_KEY`, `OPENAI_WEBHOOK_SECRET`, `TWILIO_AUTH_TOKEN`, `VOICE_WEBHOOK_SECRET`, `TELNYX_API_KEY`, `OPENCLAW_GATEWAY_TOKEN`, `BRIDGE_API_TOKEN`. Account/project/connection IDs are configuration rather than authentication keys.

An explicit missing/invalid reference file, unavailable vault, empty credential, or plaintext secret override fails closed. There is no fallback to `.env` credentials or newly generated bridge-token files in vault mode. `BRIDGE_API_TOKEN` must exist in references for all clients. Provider values are fetched lazily into private module memory, not added to `process.env`; dashboard/MCP bridge-only clients do not fetch telephony/OpenAI provider keys. Secrets still exist in authorized runtime/SDK memory and cannot be protected from an attacker controlling that process or account. Vault subprocess stderr/stdout errors are redacted. Reference destinations and executables/PATH remain trusted local configuration.

Legacy mode is retained for compatibility, not represented as vault-backed protection. It can still read exported secrets and create an owner-only bridge-token file. The quickstart and older platform guides describing plaintext `.env` are legacy instructions; use this document and `npm run setup` for vault-backed setup.

Tests use synthetic fixture values and fake vault executables. Real 1Password and encrypted Keychain writes/unattended operation must be verified on the deployment machine; no access to live credentials is required to run tests. Scanner ratings are not guaranteed to change.
