#!/usr/bin/env bash
set -euo pipefail

# Lightweight preflight for Amber Voice Assistant deployments.
# Safe: prints missing values only (never prints secret contents).

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
skill_dir="$(cd "$script_dir/.." && pwd)"
runtime_dir="$skill_dir/runtime"
crm_dir="$skill_dir/amber-skills/crm"

missing=0
node "$runtime_dir/validate-config.cjs" || missing=1
# Only the non-secret CRM switch is needed by this shell check.
AMBER_CRM_ENABLED="$(node -e 'try { const s=require(process.argv[1]); process.stdout.write(s.settings(process.argv[2]).config.AMBER_CRM_ENABLED || "false"); } catch { process.exit(1); }' "$runtime_dir/secrets.cjs" "$runtime_dir")" || missing=1

echo "[amber-voice-assistant] Tool checks..."
if command -v node >/dev/null 2>&1; then
  echo "  ✓ node $(node -v)"
else
  echo "  ✗ node missing"
  missing=1
fi

if command -v openclaw >/dev/null 2>&1; then
  echo "  ✓ openclaw $(env -i PATH="$PATH" HOME="${HOME:-}" LANG="${LANG:-C}" TMPDIR="${TMPDIR:-/tmp}" openclaw --version | head -n1)"
else
  echo "  - openclaw CLI not found in PATH"
fi

if [[ "${AMBER_CRM_ENABLED:-false}" == "true" ]]; then
  echo "[amber-voice-assistant] CRM dependency check..."
  if (cd "$crm_dir" && node -e "require('better-sqlite3')" >/dev/null 2>&1); then
    echo "  ✓ CRM SQLite dependency loads"
  else
    echo "  ✗ CRM SQLite dependency failed to load"
    echo "    Run: cd amber-skills/crm && npm install"
    echo "    If Node was upgraded, run: cd amber-skills/crm && npm rebuild better-sqlite3"
    missing=1
  fi
fi

if [[ "$missing" -eq 1 ]]; then
  echo "[amber-voice-assistant] Preflight failed. Set missing required env vars."
  exit 1
fi

echo "[amber-voice-assistant] Preflight passed."
