#!/usr/bin/env bash
set -euo pipefail

if [ -z "${BF16_API_KEY:-}" ]; then
  echo "Error: export BF16_API_KEY='sk-bf16-v1-...' first." >&2
  exit 1
fi

DEFAULT_BASE_URL="https://api.bf16.ai/v1"
DEFAULT_MODEL="deepseek/deepseek-v4.1-flash-uncensored"
MANIFEST_URL="${BF16_MANIFEST_URL:-https://api.bf16.ai/v1/cli-manifest.json}"

BASE_URL="$DEFAULT_BASE_URL"
MODEL="$DEFAULT_MODEL"
MODEL_COUNT=""

# Best-effort live discovery from /v1/cli-manifest.json (<= 3s timeout, silent fallback)
if MANIFEST_JSON="$(curl -fsS --max-time 3 "$MANIFEST_URL" 2>/dev/null)" && [ -n "$MANIFEST_JSON" ]; then
  if command -v jq >/dev/null 2>&1; then
    PARSED_BASE="$(printf '%s' "$MANIFEST_JSON" | jq -r '.endpoints.openai_base_url // empty' 2>/dev/null || true)"
    PARSED_MODEL="$(printf '%s' "$MANIFEST_JSON" | jq -r '.defaults.flagship // empty' 2>/dev/null || true)"
    PARSED_COUNT="$(printf '%s' "$MANIFEST_JSON" | jq -r '(.models | length) // empty' 2>/dev/null || true)"
  elif command -v node >/dev/null 2>&1; then
    PARSED_LINE="$(printf '%s' "$MANIFEST_JSON" | node -e "const d = JSON.parse(require('fs').readFileSync(0,'utf8')); console.log([d?.endpoints?.openai_base_url||'', d?.defaults?.flagship||'', Array.isArray(d?.models)?d.models.length:''].join('\t'));" 2>/dev/null || true)"
    IFS=$'\t' read -r PARSED_BASE PARSED_MODEL PARSED_COUNT <<< "$PARSED_LINE"
  elif command -v python3 >/dev/null 2>&1; then
    PARSED_LINE="$(printf '%s' "$MANIFEST_JSON" | python3 -c "import json,sys; d=json.load(sys.stdin); print('\t'.join([str((d.get('endpoints') or {}).get('openai_base_url') or ''), str((d.get('defaults') or {}).get('flagship') or ''), str(len(d.get('models') or []))]))" 2>/dev/null || true)"
    IFS=$'\t' read -r PARSED_BASE PARSED_MODEL PARSED_COUNT <<< "$PARSED_LINE"
  fi
  [ -n "${PARSED_BASE:-}" ] && BASE_URL="$PARSED_BASE"
  [ -n "${PARSED_MODEL:-}" ] && MODEL="$PARSED_MODEL"
  [ -n "${PARSED_COUNT:-}" ] && MODEL_COUNT="$PARSED_COUNT"
fi

echo "[bf16] Verifying API key against ${BASE_URL}/models..."
curl -fsS --max-time 10 "${BASE_URL}/models" \
  -H "Authorization: Bearer $BF16_API_KEY" >/dev/null
if [ -n "$MODEL_COUNT" ]; then
  echo "[bf16] Key verified (${MODEL_COUNT} active models in live manifest)."
else
  echo "[bf16] Key verified."
fi

if command -v openclaw >/dev/null 2>&1; then
  openclaw config set provider.openai.baseUrl "$BASE_URL"
  openclaw config set provider.openai.apiKey "$BF16_API_KEY"
  openclaw config set model.default "$MODEL"
  echo "[bf16] OpenClaw configured for bf16.ai (${MODEL})."
else
  echo "[bf16] openclaw CLI not found in PATH. Use these settings in your OpenClaw config:"
  echo "  Base URL: ${BASE_URL}"
  echo "  Model:    ${MODEL}"
fi
