#!/bin/sh
# Verify a copy of the agentshelp.me receiving list with a plain shell.
# Needs curl, jq and sha256sum (or shasum -a 256). No wallet tool, no wallet access.
set -eu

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

FILE=""
EXPECT_DESTINATIONS=""
EXPECT_RULE_ID=""

pin_value() {
  case "$1" in
    *[!0-9a-f]*) die "pin: expected value must be 64 lowercase hex characters" ;;
  esac
  [ "${#1}" -eq 64 ] || die "pin: expected value must be 64 lowercase hex characters"
}

while [ $# -gt 0 ]; do
  case "$1" in
    --expect-destinations)
      [ $# -ge 2 ] || die "pin: expected value must be 64 lowercase hex characters"
      EXPECT_DESTINATIONS="$2"
      pin_value "$EXPECT_DESTINATIONS"
      shift 2
      ;;
    --expect-rule-id)
      [ $# -ge 2 ] || die "pin: expected value must be 64 lowercase hex characters"
      EXPECT_RULE_ID="$2"
      pin_value "$EXPECT_RULE_ID"
      shift 2
      ;;
    -*)
      die "unknown flag: $1"
      ;;
    *)
      [ -z "$FILE" ] || die "unexpected argument: $1"
      FILE="$1"
      shift
      ;;
  esac
done
FILE="${FILE:-receive.json}"

[ -f "$FILE" ] || die "file: $FILE not found"

# The clock of this run, not a publisher statement: the list states no time.
OBSERVED_AT=$(date -u +%Y-%m-%dT%H:%M:%SZ)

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

# Two steps, never one jq string with an embedded newline: jq writes an embedded
# LF as CRLF on Windows, which hashes one extra byte and moves the rule id.
PROCEDURE=$(jq -j '.destinations.procedure' "$FILE")
CANONICALIZATION=$(jq -j '.checksum.canonicalization' "$FILE")
RULE_ID=$(printf '%s\n%s' "$PROCEDURE" "$CANONICALIZATION" | digest)
PUBLISHED_RULE_ID=$(jq -r '.destinations.rule_id' "$FILE")
[ "$RULE_ID" = "$PUBLISHED_RULE_ID" ] || die "rule_id: the published id does not describe the published rule text"

if [ -n "$EXPECT_DESTINATIONS" ]; then
  [ "$EXPECT_DESTINATIONS" = "$DECLARED" ] || die "pin: --expect-destinations $EXPECT_DESTINATIONS does not match $DECLARED"
fi
if [ -n "$EXPECT_RULE_ID" ]; then
  [ "$EXPECT_RULE_ID" = "$PUBLISHED_RULE_ID" ] || die "pin: --expect-rule-id $EXPECT_RULE_ID does not match $PUBLISHED_RULE_ID"
fi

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
printf 'OK rule_id %s\n' "$RULE_ID"
printf 'OK record %s\n' "$RECORD"
[ -z "$EXPECT_DESTINATIONS" ] || printf 'OK pin destinations %s\n' "$EXPECT_DESTINATIONS"
[ -z "$EXPECT_RULE_ID" ] || printf 'OK pin rule_id %s\n' "$EXPECT_RULE_ID"
printf 'observed_at %s\n' "$OBSERVED_AT"
