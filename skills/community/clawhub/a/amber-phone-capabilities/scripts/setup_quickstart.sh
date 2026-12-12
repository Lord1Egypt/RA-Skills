#!/usr/bin/env bash
set -euo pipefail
skill_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
echo "[amber] Vault-backed setup"
echo "Read SECRETS.md for 1Password/Keychain prerequisites and unattended limitations."
echo "New install: cd runtime && npm ci && npm run setup && npm run build"
echo "Existing install: stop Amber and bundled clients; use npm run secrets:migrate -- keychain"
echo "Or: npm run secrets:migrate -- 1password VAULT_NAME_OR_ID"
echo "Never put secret values in chat, exported client configs or command arguments."
echo "After vault setup/migration, run npm run validate from runtime/."
echo "Restart bridge/dashboard/MCP together; only make a live test call with operator approval."
