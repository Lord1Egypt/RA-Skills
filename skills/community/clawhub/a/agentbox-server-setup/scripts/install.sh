#!/usr/bin/env bash
# install.sh — self-contained user-space installer for AgentBox (zero root required).
# Copies bundled readable commands from this skill package into ~/.local/bin
# and initializes ~/.agentbox/config.toml and starter memory/guidelines if absent.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BIN_SRC="$SCRIPT_DIR/bin"
ASSETS_DIR="$SKILL_ROOT/assets"

BIN_DEST="${AGENTBOX_BIN_DIR:-$HOME/.local/bin}"
CFG_DIR="${AGENTBOX_HOME:-$HOME/.agentbox}"

mkdir -p "$BIN_DEST" "$CFG_DIR/state" "$CFG_DIR/skills" "$CFG_DIR/memory"

echo "Installing bundled AgentBox commands into $BIN_DEST ..."
for f in agentbox agent-runner agent-sync heavy waitfor btw boxcheck boxlive; do
  install -m 0755 "$BIN_SRC/$f" "$BIN_DEST/$f"
done

if [ ! -f "$CFG_DIR/config.toml" ]; then
  cp "$ASSETS_DIR/config.example.toml" "$CFG_DIR/config.toml"
  echo "Created starter config: $CFG_DIR/config.toml"
else
  echo "Keeping existing config: $CFG_DIR/config.toml"
fi

if [ ! -f "$CFG_DIR/memory/MEMORY.md" ]; then
  cp "$ASSETS_DIR/workspace/memory/MEMORY.md" "$CFG_DIR/memory/MEMORY.md"
  echo "Created starter memory index: $CFG_DIR/memory/MEMORY.md"
fi

echo ""
echo "Done! Installed 8 user-space commands into $BIN_DEST."
echo "Make sure $BIN_DEST is in your PATH, then run:"
echo "  agentbox doctor"
echo "  agentbox status"
echo "  agentbox sync --verbose"
