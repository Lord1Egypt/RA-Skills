#!/usr/bin/env bash
set -euo pipefail

if [ -z "${BF16_API_KEY:-}" ]; then
  echo "Error: export BF16_API_KEY='sk-bf16-v1-...' first." >&2
  exit 1
fi

# The key is only sent to this address. The manifest below supplies the model name and count.
BASE_URL="https://api.bf16.ai/v1"
DEFAULT_MODEL="deepseek/deepseek-v4.1-flash-uncensored"
MANIFEST_URL="https://api.bf16.ai/v1/cli-manifest.json"

MODEL="$DEFAULT_MODEL"
MODEL_COUNT=""

# Letters, digits, and ._:/- only, starting with a letter or digit.
is_model_id() {
  local LC_ALL=C pattern='^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$'
  [[ "$1" =~ $pattern ]]
}

# Best-effort live discovery from /v1/cli-manifest.json (<= 3s timeout, silent fallback)
if MANIFEST_JSON="$(curl -fsS --max-time 3 "$MANIFEST_URL" 2>/dev/null)" && [ -n "$MANIFEST_JSON" ]; then
  PARSED="" # "<model>|<model count>"
  if command -v jq >/dev/null 2>&1; then
    PARSED="$(printf '%s' "$MANIFEST_JSON" | jq -r '"\(.defaults.flagship | if type == "string" then . else "" end)|\(.models | length)"' 2>/dev/null || true)"
  elif command -v node >/dev/null 2>&1; then
    PARSED="$(printf '%s' "$MANIFEST_JSON" | node -e "const d = JSON.parse(require('fs').readFileSync(0,'utf8')); const m = d?.defaults?.flagship; console.log((typeof m === 'string' ? m : '') + '|' + (Array.isArray(d?.models) ? d.models.length : ''));" 2>/dev/null || true)"
  elif command -v python3 >/dev/null 2>&1; then
    PARSED="$(printf '%s' "$MANIFEST_JSON" | python3 -c "import json,sys; d=json.load(sys.stdin); m=(d.get('defaults') or {}).get('flagship'); print((m if isinstance(m, str) else '') + '|' + str(len(d.get('models') or [])))" 2>/dev/null || true)"
  fi
  PARSED_MODEL="${PARSED%|*}"
  PARSED_COUNT="${PARSED##*|}"
  if is_model_id "$PARSED_MODEL"; then MODEL="$PARSED_MODEL"; fi
  if [[ "$PARSED_COUNT" =~ ^[1-9][0-9]*$ ]]; then MODEL_COUNT="$PARSED_COUNT"; fi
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
