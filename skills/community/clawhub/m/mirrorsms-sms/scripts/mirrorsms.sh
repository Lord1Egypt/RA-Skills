#!/usr/bin/env bash
# MirrorSMS command-line helper: read the SMS and one-time codes that arrive on your own phone.
# Read-only. Talks only to https://mirrorsms.com (override with MIRRORSMS_BASE_URL for testing).
#
# API key (starts with sfk_), create one at https://mirrorsms.com/app#/api:
#   - environment variable MIRRORSMS_API_KEY, or
#   - a file at ${XDG_CONFIG_HOME:-~/.config}/mirrorsms/api_key (first line)
#
# Usage:
#   mirrorsms.sh latest-code [--sender TEXT] [--within MINUTES]
#   mirrorsms.sh wait        [--after MESSAGE_ID] [--sender TEXT] [--contains TEXT] [--code-only] [--timeout SECONDS]
#   mirrorsms.sh list        [--sender TEXT] [--contains TEXT] [--within MINUTES] [--after MESSAGE_ID] [--limit N]
#   mirrorsms.sh devices
#
# Prints the JSON response. Exit code: 0 ok, 2 usage error, 3 no API key, 4 HTTP error (JSON still printed).

set -euo pipefail

BASE_URL="${MIRRORSMS_BASE_URL:-https://mirrorsms.com}"
BASE_URL="${BASE_URL%/}"

usage() { sed -n '9,13p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }

load_key() {
  local key="${MIRRORSMS_API_KEY:-}"
  local file="${XDG_CONFIG_HOME:-$HOME/.config}/mirrorsms/api_key"
  if [[ -z "$key" && -r "$file" ]]; then
    IFS= read -r key < "$file" || true
  fi
  key="$(printf '%s' "$key" | tr -d '[:space:]')"
  if [[ "$key" != sfk_* ]]; then
    cat >&2 <<EOF
No MirrorSMS API key found. To set one up:
1. Open https://mirrorsms.com/app#/api and sign in with your email (a 6-digit code, no password).
   New here? The dashboard first helps you connect your phone (Android app or iPhone Shortcut).
2. On the "API Key" page, click "Create API Key", give it a name, and copy the key
   (starts with sfk_, read-only, shown only once).
3. Save it as the first line of $file (chmod 600),
   or add  export MIRRORSMS_API_KEY=sfk_...  to your shell profile.
Please don't paste the key into the chat.
EOF
    exit 3
  fi
  API_KEY="$key"
}

# GET $1 with the remaining args as --data-urlencode pairs. The key goes through a curl config on
# stdin, so it never shows up in the process list.
get() {
  local path="$1"; shift
  local args=() max_time=30
  for kv in "$@"; do args+=(--data-urlencode "$kv"); done
  [[ "$path" == */wait ]] && max_time=70
  local out status
  out="$(mktemp)"
  trap 'rm -f "$out"' RETURN
  status="$(
    printf 'header = "Authorization: Bearer %s"\n' "$API_KEY" |
      curl -sS -K - --get --max-time "$max_time" -o "$out" -w '%{http_code}' \
        -H 'Accept: application/json' -A 'mirrorsms-skill/1.0' \
        ${args[@]+"${args[@]}"} "$BASE_URL$path"
  )" || { echo "Request to $BASE_URL failed (network error)." >&2; exit 4; }
  cat "$out"; echo
  [[ "$status" == 2* ]] || exit 4
}

need() { [[ $# -ge 2 && -n "$2" ]] || { echo "$1 needs a value" >&2; exit 2; }; }

cmd="${1:-}"; [[ -n "$cmd" ]] || usage; shift
params=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --sender)    need "$@"; params+=("sender=$2"); shift 2 ;;
    --contains)  need "$@"; params+=("contains=$2"); shift 2 ;;
    --within)    need "$@"; params+=("within_minutes=$2"); shift 2 ;;
    --after)     need "$@"; params+=("after_id=$2"); shift 2 ;;
    --limit)     need "$@"; params+=("limit=$2"); shift 2 ;;
    --timeout)   need "$@"; params+=("timeout=$2"); shift 2 ;;
    --code-only) params+=("only_with_code=true"); shift ;;
    -h|--help)   usage ;;
    *) echo "Unknown option: $1" >&2; usage ;;
  esac
done

case "$cmd" in
  latest-code) load_key; get /api/v1/messages/latest-code ${params[@]+"${params[@]}"} ;;
  wait)        load_key; get /api/v1/messages/wait ${params[@]+"${params[@]}"} ;;
  list)        load_key; get /api/v1/messages ${params[@]+"${params[@]}"} ;;
  devices)     load_key; get /api/v1/devices ;;
  -h|--help|help) usage ;;
  *) echo "Unknown command: $cmd" >&2; usage ;;
esac
