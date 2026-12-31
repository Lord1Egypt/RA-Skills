#!/bin/sh
# SafeToCall check: one unpaid GET to https://safetocall.xyz (no other host).
# Usage: check.sh <chain_id> <address> [days]
# Optional env: SAFETOCALL_FREE_HEADER="<address>:<YYYY-MM-DD>:<signature>" (free tier).
# Prints the HTTP status, then the answer JSON or the decoded 402 payment requirements.
# A 200 answer whose verdict is not no_flags_found|caution|stop, or whose not_checked list is missing or
# empty, is malformed (schema safetocall/v0.2): a MALFORMED line is printed and the exit code is 3.
# Optional env: SAFETOCALL_API_KEY=stc_free_... (free key, 100 checks a day) or a pack key.
# This script does not check the signature: the last line says so, with the time the answer was signed.
# Paid per call: use any x402 client with a per-call ceiling instead.
set -eu

chain_id="${1:-}"
address="${2:-}"
days="${3:-}"

case "$chain_id" in
  1|8453|42161|10|137|56) ;;
  *) echo "chain_id must be one of 1 8453 42161 10 137 56" >&2; exit 2 ;;
esac
if ! printf '%s' "$address" | grep -Eq '^0x[0-9a-fA-F]{40}$'; then
  echo "address must be 0x followed by 40 hex characters" >&2; exit 2
fi
url="https://safetocall.xyz/v1/contract/${chain_id}/${address}"
if [ -n "$days" ]; then
  if ! printf '%s' "$days" | grep -Eq '^[0-9]{1,3}$' || [ "$days" -lt 1 ] || [ "$days" -gt 365 ]; then
    echo "days must be an integer from 1 to 365" >&2; exit 2
  fi
  url="${url}?days=${days}"
fi

tmp_headers="$(mktemp)"; tmp_body="$(mktemp)"
trap 'rm -f "$tmp_headers" "$tmp_body"' EXIT

if [ -n "${SAFETOCALL_API_KEY:-}" ]; then
  status="$(curl -sS --proto '=https' --max-redirs 0 --max-time 30 -o "$tmp_body" -D "$tmp_headers" -w '%{http_code}'     -H 'Accept: application/json' -H "Authorization: Bearer ${SAFETOCALL_API_KEY}" "$url")"
elif [ -n "${SAFETOCALL_FREE_HEADER:-}" ]; then
  status="$(curl -sS --proto '=https' --max-redirs 0 --max-time 30 -o "$tmp_body" -D "$tmp_headers" -w '%{http_code}' \
    -H 'Accept: application/json' -H "X-SafeToCall-Free: ${SAFETOCALL_FREE_HEADER}" "$url")"
else
  status="$(curl -sS --proto '=https' --max-redirs 0 --max-time 30 -o "$tmp_body" -D "$tmp_headers" -w '%{http_code}' \
    -H 'Accept: application/json' "$url")"
fi

echo "HTTP $status"
grep -i '^x-safetocall-free' "$tmp_headers" || true
if [ "$status" = "402" ]; then
  required="$(grep -i '^payment-required:' "$tmp_headers" | head -n 1 | cut -d' ' -f2- | tr -d '\r')"
  if [ -n "$required" ]; then
    echo "Payment required (nothing charged). Options:"
    printf '%s' "$required" | base64 -d 2>/dev/null || printf '%s\n' "$required"
    echo
  fi
fi
cat "$tmp_body"
echo
if [ "$status" = "200" ]; then
  flat="$(tr -d '\r\n' < "$tmp_body")"
  if ! printf '%s' "$flat" | grep -Eq '"verdict"[[:space:]]*:[[:space:]]*"(no_flags_found|caution|stop)"'; then
    echo "MALFORMED: verdict missing or not one of no_flags_found, caution, stop; treat as caution or worse"
    exit 3
  fi
  if ! printf '%s' "$flat" | grep -Eq '"not_checked"[[:space:]]*:[[:space:]]*\[[[:space:]]*"'; then
    echo "MALFORMED: not_checked missing or empty; treat as caution or worse"
    exit 3
  fi
  signed_at="$(printf '%s' "$flat" | sed -n 's/.*\\"signed_at\\"[[:space:]]*:[[:space:]]*\\"\([0-9TZ:.+-]*\)\\".*/\1/p')"
  if [ -n "$signed_at" ]; then
    echo "SIGNATURE NOT CHECKED: the answer says it was signed at $signed_at (now: $(date -u +%Y-%m-%dT%H:%M:%SZ)). Ask again if that is more than 10 minutes ago. To check it: POST the answer to https://safetocall.xyz/v1/verify"
  else
    echo "SIGNATURE NOT CHECKED: this answer carries no readable signature; do not treat it as signed"
  fi
fi
