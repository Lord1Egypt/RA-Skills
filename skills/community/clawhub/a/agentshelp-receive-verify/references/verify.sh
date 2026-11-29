#!/bin/sh
# Verify a copy of the agentshelp.me receiving list with a plain shell.
# Needs curl, jq and sha256sum (or shasum -a 256). No wallet tool, no wallet access.
set -eu

FILE="${1:-receive.json}"
RECORD="_ahm-verify.agentshelp.me"
URL="https://cloudflare-dns.com/dns-query?name=${RECORD}&type=TXT"

if command -v sha256sum >/dev/null 2>&1; then
  digest() { sha256sum | awk '{print $1}'; }
else
  digest() { shasum -a 256 | awk '{print $1}'; }
fi

die() {
  printf 'FAIL %s\n' "$1" >&2
  exit 1
}

[ -f "$FILE" ] || die "file: $FILE not found"

PROMISED=$(jq -c 'keys - ["checksum"] | sort' "$FILE")
COMMITTED=$(jq -c '.fields' "$FILE")
[ "$PROMISED" = "$COMMITTED" ] || die "commitment: fields does not list every top-level member except checksum"

COMPUTED=$(jq -S -c 'del(.checksum)' "$FILE" | tr -d '\r\n' | digest)
PUBLISHED=$(jq -r '.checksum.value' "$FILE")
[ "$COMPUTED" = "$PUBLISHED" ] || die "checksum: the document does not match checksum.value"

# -j writes the raw string with no trailing newline; a single flag cannot be read as JSON-encoding it.
DESTINATIONS=$(jq -j '[.receiving_options[] | {asset,network_id,caip2,address,token_contract,token_id,memo,decimals} | to_entries | sort_by(.key) | from_entries | tojson] | sort | "[" + join(",") + "]"' "$FILE" | digest)
DECLARED=$(jq -r '.destinations.value' "$FILE")
COUNT=$(jq -r '.receiving_options | length' "$FILE")
[ "$DESTINATIONS" = "$DECLARED" ] || die "destinations: the receiving options do not match destinations.value"
[ "$COUNT" = "$(jq -r '.destinations.count' "$FILE")" ] || die "destinations: destinations.count differs from the options"
[ "$COUNT" = "$(jq -r '.count' "$FILE")" ] || die "destinations: count differs from the options"

TXT=$(curl -fsS -H 'accept: application/dns-json' "$URL" \
  | jq -r '.Answer[].data' | tr -d '"' | grep '^v=ahm2;' | head -n 1 || true)
[ -n "$TXT" ] || die "record: no v=ahm2 TXT record found"
RECORD_DIGEST=$(printf '%s' "$TXT" | sed -n 's/.*sha256=\([a-f0-9]\{64\}\).*/\1/p')
RECORD_COUNT=$(printf '%s' "$TXT" | sed -n 's/.*count=\([0-9]\{1,\}\).*/\1/p')
[ "$RECORD_DIGEST" = "$DESTINATIONS" ] || die "record: the DNS digest differs from destinations.value"
[ "$RECORD_COUNT" = "$COUNT" ] || die "record: the DNS count differs from the option count"

printf 'OK file %s\n' "$FILE"
printf 'OK commitment\n'
printf 'OK checksum %s\n' "$COMPUTED"
printf 'OK destinations %s count %s\n' "$DESTINATIONS" "$COUNT"
printf 'OK record %s\n' "$RECORD"
