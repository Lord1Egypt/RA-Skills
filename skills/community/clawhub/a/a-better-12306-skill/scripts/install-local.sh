#!/usr/bin/env bash
# Install the committed revision as a real skill directory (never a symlink into
# the dev checkout, so runtime state cannot land in the repository).
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${1:-$HOME/.agents/skills/a-better-12306-skill}"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

git -C "$REPO" archive --format=tar HEAD | tar -x -C "$TMP"

rm -rf "$DEST"
mkdir -p "$(dirname "$DEST")"
cp -a "$TMP"/. "$DEST"/
rm -rf "$TMP"

printf 'installed %s from %s HEAD\n' "$DEST" "$REPO"
