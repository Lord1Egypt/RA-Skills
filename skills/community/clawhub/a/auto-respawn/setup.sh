#!/usr/bin/env bash
# Setup auto-respawn: install the locked Node.js dependencies (including tsx)
# Usage: bash setup.sh
# Run this after `clawhub install` (the CLI doesn't execute install steps automatically)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║  Auto-Respawn — Setup                    ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# Check for Node.js
if ! command -v node &>/dev/null; then
  echo "Error: Node.js is not installed." >&2
  echo "  Install: https://nodejs.org/ or via your package manager" >&2
  exit 1
fi

NODE_VERSION=$(node --version)
echo "✓ Node.js $NODE_VERSION"

# Determine package manager (respect openclaw.json preference if set)
PKG_MANAGER="npm"
OPENCLAW_CONFIG="${HOME}/.openclaw/openclaw.json"
if [[ -f "$OPENCLAW_CONFIG" ]] && command -v jq &>/dev/null; then
  PREFERRED=$(jq -r '.skills.install.nodeManager // empty' "$OPENCLAW_CONFIG" 2>/dev/null || true)
  if [[ -n "$PREFERRED" ]] && command -v "$PREFERRED" &>/dev/null; then
    PKG_MANAGER="$PREFERRED"
  fi
fi

echo "✓ Using $PKG_MANAGER"
echo ""

# Install runtime dependencies. With npm, install exactly what the committed
# lockfile pins: resolving the tree afresh breaks whenever an upstream release
# trips npm's resolver.
echo "Installing dependencies..."
if [[ "$PKG_MANAGER" == "npm" && -f "$SCRIPT_DIR/package-lock.json" ]]; then
  (cd "$SCRIPT_DIR" && npm ci --omit=dev)
else
  (cd "$SCRIPT_DIR" && "$PKG_MANAGER" install)
fi
echo ""

# Generate a passphrase only before any wallet exists: a new one could not
# decrypt wallets encrypted with another.
RESPAWN_DIR="${HOME}/.openclaw/auto-respawn"
PASSPHRASE_FILE="${RESPAWN_DIR}/.passphrase"
if [[ -f "$PASSPHRASE_FILE" ]]; then
  echo "✓ Passphrase file exists ($PASSPHRASE_FILE)"
elif [[ -n "${AUTO_RESPAWN_PASSPHRASE:-}" ]]; then
  echo "✓ Passphrase set via AUTO_RESPAWN_PASSPHRASE env var"
elif compgen -G "${RESPAWN_DIR}/wallets/*.json" >/dev/null; then
  echo "Warning: wallets exist but no passphrase is set, so setup.sh generated none: a new one could not decrypt them." >&2
  echo "  Set AUTO_RESPAWN_PASSPHRASE to their passphrase, or save it in $PASSPHRASE_FILE with mode 0600." >&2
else
  mkdir -p "$RESPAWN_DIR"
  chmod 700 "$RESPAWN_DIR"
  (umask 077 && node -e "console.log(require('crypto').randomBytes(32).toString('base64'))" > "$PASSPHRASE_FILE")
  if [[ ! -s "$PASSPHRASE_FILE" ]]; then
    rm -f "$PASSPHRASE_FILE"
    echo "Error: Failed to generate passphrase" >&2
    exit 1
  fi
  echo "✓ Generated passphrase at $PASSPHRASE_FILE"
fi
echo ""

# tsx is a locked dependency, so the install above provides it. Nothing is
# installed globally or fetched at run time.
if [[ -f "$SCRIPT_DIR/node_modules/tsx/package.json" ]]; then
  echo "✓ tsx $(node -p "require(process.argv[1]).version" "$SCRIPT_DIR/node_modules/tsx/package.json") installed from the lockfile"
else
  echo "Error: tsx is missing from $SCRIPT_DIR/node_modules after installing dependencies" >&2
  exit 1
fi

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║  Setup complete!                         ║"
echo "╚══════════════════════════════════════════╝"
echo ""
echo "Next steps (run from $SCRIPT_DIR):"
echo "  1. Create a wallet:  node --import tsx auto-respawn.ts wallet create --name my-agent"
echo "  2. Fund it:          send tAI3 to its EVM address (0x...). The testnet faucet at"
echo "                       https://autonomysfaucet.xyz/ pays out on Auto-EVM, so no bridging is needed"
echo "  3. Verify:           node --import tsx auto-respawn.ts balances my-agent"
echo ""
