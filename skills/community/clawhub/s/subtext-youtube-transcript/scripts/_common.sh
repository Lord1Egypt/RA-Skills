#!/usr/bin/env bash
# Shared helpers for Subtext Agent Skill scripts (pure bash + curl, no jq).
# Security: key is sent ONLY to https://subtextapi.com via a mode-600 curl config
# file (never in process argv / ps) and never printed.

set -euo pipefail

SUBTEXT_API_BASE="https://subtextapi.com/api/v1"
_SUBTEXT_TMP_FILES=()

_subtext_cleanup() {
  if [ "${#_SUBTEXT_TMP_FILES[@]}" -gt 0 ]; then
    rm -f "${_SUBTEXT_TMP_FILES[@]}" 2>/dev/null || true
  fi
}
trap _subtext_cleanup EXIT

subtext_load_key() {
  if [ -n "${SUBTEXT_API_KEY:-}" ]; then
    return 0
  fi
  local key_file="${HOME:-}/.config/subtext/key"
  if [ -f "$key_file" ] && [ -r "$key_file" ]; then
    SUBTEXT_API_KEY="$(tr -d '\r\n' < "$key_file")"
    export SUBTEXT_API_KEY
  fi
}

subtext_header_val() {
  local file="$1"
  local target="$2"
  awk -F': ' -v key="$target" '
    tolower($1) == key {
      sub(/\r$/, "", $2)
      val = $2
    }
    END { if (val != "") print val }
  ' "$file"
}

subtext_hash() {
  local input="$1"
  if command -v shasum >/dev/null 2>&1; then
    printf '%s' "$input" | shasum -a 256 | awk '{print substr($1, 1, 32)}'
  elif command -v sha256sum >/dev/null 2>&1; then
    printf '%s' "$input" | sha256sum | awk '{print substr($1, 1, 32)}'
  else
    printf '%s' "$input" | cksum | awk '{printf "%s-%s", $1, $2}'
  fi
}

# Run GET against $SUBTEXT_API_BASE/$1 with curl args in remaining params.
# Prints raw response body on stdout; logs 1-line status/credit telemetry on stderr.
subtext_get() {
  local endpoint="$1"
  shift
  local allow_trial="$1"
  shift

  subtext_load_key

  if [ -z "${SUBTEXT_API_KEY:-}" ] && [ "$allow_trial" != "1" ]; then
    echo "subtext: SUBTEXT_API_KEY is not set (checked env and ~/.config/subtext/key)." >&2
    echo "subtext: follow references/auth-setup.md to configure a key or sign up via email code." >&2
    return 3
  fi

  local old_umask hdr_file body_file cfg_file
  old_umask="$(umask)"
  umask 077
  hdr_file="$(mktemp "${TMPDIR:-/tmp}/subtext-hdr.XXXXXX")"
  body_file="$(mktemp "${TMPDIR:-/tmp}/subtext-body.XXXXXX")"
  cfg_file="$(mktemp "${TMPDIR:-/tmp}/subtext-cfg.XXXXXX")"
  umask "$old_umask"
  _SUBTEXT_TMP_FILES+=("$hdr_file" "$body_file" "$cfg_file")

  # -q must be first to ignore user ~/.curlrc. Pass Bearer token via mode-600 config, never argv.
  local curl_args=(-q -sS -G --max-time 60 -D "$hdr_file" -o "$body_file" -w "%{http_code}")
  if [ -n "${SUBTEXT_API_KEY:-}" ]; then
    printf 'header = "Authorization: Bearer %s"\n' "${SUBTEXT_API_KEY}" > "$cfg_file"
    curl_args+=(--config "$cfg_file")
  fi

  local status="" rc=0
  status="$(curl "${curl_args[@]}" "$@" "${SUBTEXT_API_BASE}/${endpoint}")" || rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "subtext: request failed (curl exit ${rc})" >&2
    return "$rc"
  fi

  local charged remaining trial_rem replayed
  charged="$(subtext_header_val "$hdr_file" "x-credits-charged")"
  remaining="$(subtext_header_val "$hdr_file" "x-credits-remaining")"
  trial_rem="$(subtext_header_val "$hdr_file" "x-subtext-trial-remaining")"
  replayed="$(subtext_header_val "$hdr_file" "x-idempotency-replayed")"

  local meta="subtext: HTTP ${status}"
  [ -n "$charged" ] && meta="${meta} charged=${charged}"
  [ -n "$remaining" ] && meta="${meta} remaining=${remaining}"
  [ -n "$trial_rem" ] && meta="${meta} trial_remaining=${trial_rem}"
  [ -n "$replayed" ] && meta="${meta} idempotency_replayed=${replayed}"
  echo "$meta" >&2

  if [ "$status" -ge 200 ] && [ "$status" -lt 300 ]; then
    cat "$body_file"
    return 0
  fi

  cat "$body_file" >&2
  printf '\n' >&2
  if [ "$status" = "401" ] || [ "$status" = "402" ]; then
    echo "subtext: set SUBTEXT_API_KEY (or follow references/auth-setup.md for 25 free credits)." >&2
  fi
  return 1
}
