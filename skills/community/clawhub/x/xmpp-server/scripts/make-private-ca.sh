#!/usr/bin/env bash
# Creates a small private certificate authority and a server certificate for a chat
# server that has no public domain name (a home network or this machine).
# Writes exactly four new files inside OUT_DIR. It stops if OUT_DIR already holds anything,
# so it never changes or removes a file that was there before.
# Usage: bash make-private-ca.sh DOMAIN OUT_DIR
set -eu

domain="${1:-}"
out="${2:-}"

if ! [[ "$domain" =~ ^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*$ ]] || [ -z "$out" ]; then
  echo "usage: make-private-ca.sh DOMAIN OUT_DIR" >&2
  exit 2
fi
command -v openssl >/dev/null 2>&1 || { echo "openssl is not installed" >&2; exit 1; }

if [ -e "$out" ] && [ -n "$(ls -A "$out" 2>/dev/null)" ]; then
  echo "$out is not empty; choose a new or empty directory" >&2
  exit 1
fi
mkdir -p "$out"

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
umask 077

cat > "$work/ca.cnf" <<CNF
[req]
distinguished_name = dn
x509_extensions = ext
prompt = no
[dn]
CN = Private XMPP CA for $domain
[ext]
basicConstraints = critical, CA:TRUE
keyUsage = critical, keyCertSign, cRLSign
subjectKeyIdentifier = hash
CNF
cat > "$work/leaf.cnf" <<CNF
[req]
distinguished_name = dn
prompt = no
[dn]
CN = $domain
CNF
# Apple devices and macOS accept a server certificate only with these properties:
# a subject alternative name, server-authentication use, and at most 825 days.
cat > "$work/leaf.ext" <<CNF
subjectAltName = DNS:$domain, DNS:conference.$domain, DNS:upload.$domain
extendedKeyUsage = serverAuth
keyUsage = critical, digitalSignature, keyEncipherment
basicConstraints = critical, CA:FALSE
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid
CNF

openssl genrsa -out "$out/ca.key" 2048 2>/dev/null
openssl req -x509 -new -config "$work/ca.cnf" -key "$out/ca.key" -sha256 -days 3650 -out "$out/ca.crt"
openssl genrsa -out "$out/$domain.key" 2048 2>/dev/null
openssl req -new -config "$work/leaf.cnf" -key "$out/$domain.key" -out "$work/leaf.csr"
# The serial number file lives in the temporary directory, never in OUT_DIR.
openssl x509 -req -in "$work/leaf.csr" -CA "$out/ca.crt" -CAkey "$out/ca.key" \
  -CAserial "$work/ca.srl" -CAcreateserial \
  -sha256 -days 397 -extfile "$work/leaf.ext" -out "$work/leaf.crt" 2>/dev/null
# The server sends its own certificate followed by the CA's.
cat "$work/leaf.crt" "$out/ca.crt" > "$out/$domain.crt"
chmod 644 "$out/ca.crt" "$out/$domain.crt"

echo "created in $out:"
echo "  ca.crt         give this to every device and to OpenClaw (NODE_EXTRA_CA_CERTS)"
echo "  ca.key         keep private; only needed to issue the next certificate"
echo "  $domain.crt    server certificate (valid 397 days), for Prosody"
echo "  $domain.key    server key, for Prosody"
