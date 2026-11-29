#!/usr/bin/env bash
# Read-only check of an XMPP server setup for OpenClaw. Changes nothing.
# Usage: bash check.sh [DOMAIN] [HOST]
#   DOMAIN  the chat domain, e.g. chat.home.lan (default: localhost)
#   HOST    where the server listens (default: 127.0.0.1)
# Set XMPP_CA_FILE to a private CA file to check the certificate against it.
set -u

domain="${1:-localhost}"
host="${2:-127.0.0.1}"
https_port="${XMPP_HTTPS_PORT:-5281}"
status=0

line() { printf '%-9s %s\n' "$1" "$2"; }

if ! [[ "$domain" =~ ^[A-Za-z0-9.-]+$ && "$host" =~ ^[A-Za-z0-9.:-]+$ && "$https_port" =~ ^[0-9]+$ ]]; then
  line "FAIL" "DOMAIN, HOST or XMPP_HTTPS_PORT has unexpected characters"
  exit 2
fi

if command -v prosodyctl >/dev/null 2>&1; then
  # Without root, prosodyctl may not be able to read its config; then no version is shown.
  version="$(prosodyctl about 2>/dev/null | grep -m1 -E '^Prosody [0-9]' || true)"
  line "ok" "prosody installed${version:+ ($version)}"
else
  line "missing" "prosody is not installed (prosodyctl not found)"
  status=1
fi

port_open() {
  if command -v nc >/dev/null 2>&1; then
    nc -z -w 3 "$host" "$1" >/dev/null 2>&1
  else
    (exec 3<>"/dev/tcp/$host/$1") >/dev/null 2>&1
  fi
}

if port_open 5222; then
  line "ok" "chat port 5222 answers on $host"
else
  line "missing" "nothing answers on $host:5222 (is the server running?)"
  status=1
fi

if port_open "$https_port"; then
  line "ok" "file upload port $https_port answers on $host"
else
  line "missing" "nothing answers on $host:$https_port (file upload is not set up)"
  status=1
fi

if command -v openssl >/dev/null 2>&1 && port_open "$https_port"; then
  ca_args=()
  if [ -n "${XMPP_CA_FILE:-}" ] && [ -f "${XMPP_CA_FILE}" ]; then
    ca_args=(-CAfile "$XMPP_CA_FILE")
  fi
  output="$(echo | openssl s_client -connect "$host:$https_port" -servername "$domain" \
    ${ca_args[@]+"${ca_args[@]}"} 2>/dev/null || true)"
  cert="$(printf '%s\n' "$output" | sed -n '/BEGIN CERTIFICATE/,/END CERTIFICATE/p')"
  if [ -z "$cert" ]; then
    line "unknown" "could not read the server certificate"
  else
    if printf '%s\n' "$output" | grep -q 'Verify return code: 0 (ok)'; then
      line "ok" "certificate is trusted here"
    else
      line "warn" "certificate is not trusted here (private CA? set XMPP_CA_FILE to its ca.crt)"
    fi
    # Read the names from the certificate text; older OpenSSL builds have no -checkhost.
    names="$(printf '%s\n' "$cert" | openssl x509 -noout -text 2>/dev/null | grep -A1 'Subject Alternative Name' | tail -1 | tr -d ' ')"
    if printf ',%s,' "$names" | grep -qiF ",DNS:$domain,"; then
      line "ok" "certificate names $domain"
    else
      line "warn" "certificate does not name $domain"
      status=1
    fi
    not_after="$(printf '%s\n' "$cert" | openssl x509 -noout -enddate 2>/dev/null | cut -d= -f2)"
    [ -n "$not_after" ] && line "info" "certificate expires: $not_after"
    if printf '%s\n' "$cert" | openssl x509 -noout -checkend 1209600 >/dev/null 2>&1; then :; else
      line "warn" "certificate expires within 14 days"
      status=1
    fi
    if printf '%s\n' "$cert" | openssl x509 -noout -text 2>/dev/null | grep -q 'TLS Web Server Authentication'; then
      line "ok" "certificate allows server authentication"
    else
      line "warn" "certificate has no server-authentication use; Apple devices and OpenClaw on macOS reject it"
      status=1
    fi
  fi
else
  line "unknown" "certificate not checked (openssl missing or port closed)"
fi

if command -v openclaw >/dev/null 2>&1; then
  line "info" "openclaw found; check the plugin with: openclaw plugins inspect xmpp"
else
  line "info" "openclaw is not on PATH here"
fi

exit "$status"
