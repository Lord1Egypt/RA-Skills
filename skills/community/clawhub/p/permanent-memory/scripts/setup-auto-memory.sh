#!/usr/bin/env bash
# Setup Autonomys Auto-Memory — interactive API key configuration
# Usage: bash scripts/setup-auto-memory.sh
# Opens explorer.ai3.storage in your browser, prompts for the API key,
# writes it to OpenClaw's openclaw.json (skills.entries.auto-memory.apiKey)
# and .env, found where OpenClaw looks for them (see _lib.sh), then verifies
# the connection.

set -euo pipefail

# shellcheck source=SCRIPTDIR/_lib.sh
source "$(dirname "$0")/_lib.sh"

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║  Autonomys Auto-Memory — Setup            ║"
echo "╚══════════════════════════════════════════╝"
echo ""

am_warn_git_bash
am_require_tools curl jq
echo -e "${GREEN}✓ Prerequisites OK (curl, jq)${NC}"
echo ""

# Open browser to API key creation page
DASHBOARD_URL="https://explorer.ai3.storage/mainnet/drive/developers"
echo "Opening $DASHBOARD_URL in your browser..."
echo ""
echo "  → If prompted, sign in with Google, GitHub, or Discord"
echo "     (AI agents: you cannot complete OAuth yourself —"
echo "      ask the user to sign in, then take over)"
echo "  → Click 'Create API Key' and paste the key below"
echo ""
if command -v xdg-open &>/dev/null; then
  xdg-open "$DASHBOARD_URL" 2>/dev/null &
elif command -v open &>/dev/null; then
  open "$DASHBOARD_URL" 2>/dev/null &
elif [[ -n "${WSL_DISTRO_NAME:-}" ]] || grep -qi microsoft /proc/version 2>/dev/null; then
  cmd.exe /c start "" "$DASHBOARD_URL" 2>/dev/null &
else
  echo -e "${YELLOW}Could not open browser automatically — visit: $DASHBOARD_URL${NC}"
fi

read -rp "Paste your API key here: " API_KEY
API_KEY="${API_KEY//[[:space:]]/}"

if [[ -z "$API_KEY" ]]; then
  echo -e "${RED}Error: No API key provided.${NC}" >&2
  exit 1
fi

echo ""
automemory_verify_key "$API_KEY"
automemory_save_key "$API_KEY"

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║  Setup complete!                         ║"
echo "╚══════════════════════════════════════════╝"
echo ""
echo "Next steps:"
echo "  1. Check it: bash scripts/verify-setup.sh (the scripts read the key from $AM_ENV_FILE)"
echo "  2. Restart the OpenClaw gateway so it also injects the key into agent runs"
echo "  3. Try: bash scripts/automemory-upload.sh /path/to/any/file"
echo ""
echo "Or ask your agent: 'Save a memory that Auto-Memory is now configured'"
echo ""
