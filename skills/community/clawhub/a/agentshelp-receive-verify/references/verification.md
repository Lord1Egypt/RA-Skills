# Verification by hand

The verifier in `verify.mjs` runs these checks. This page is the same procedure for a plain shell with `curl`, `jq` and `sha256sum`, and it explains what each check catches.

## Canonical form

The list publishes its own rule in `checksum.canonicalization`. In short: UTF-8 JSON, no insignificant whitespace, no trailing newline, object keys sorted ascending at every level, arrays in their published order, numbers as shortest round-tripping integers.

`jq -S -c` produces exactly that shape for this document, because every number in it is a small whole integer.

## The checks

Fetch a fresh copy first; a cached copy is not freshness.

```sh
curl -fsS https://agentshelp.me/receive.json -o receive.json
```

1. Field commitment. The sorted top-level member names, minus `checksum`, must equal `fields`:

   ```sh
   jq -c 'keys - ["checksum"] | sort' receive.json
   jq -c '.fields' receive.json
   ```

2. Document checksum. Serialize the document without `checksum` and hash it:

   ```sh
   jq -S -c 'del(.checksum)' receive.json | tr -d '\r\n' | sha256sum
   jq -r '.checksum.value' receive.json
   ```

   The two values must be equal. This catches any edit anywhere in the document, including a removed note.

3. Destinations digest. Project each receiving option to `asset`, `network_id`, `caip2`, `address`, `token_contract`, `token_id`, `memo` and `decimals`, keeping nulls, serialize each entry, sort the serialized entries, join them with commas inside square brackets, and hash:

   ```sh
   jq -j '[.receiving_options[] | {asset,network_id,caip2,address,token_contract,token_id,memo,decimals} | to_entries | sort_by(.key) | from_entries | tojson] | sort | "[" + join(",") + "]"' receive.json | sha256sum
   jq -r '.destinations.value' receive.json
   jq -r '.destinations.count, .count, (.receiving_options | length)' receive.json
   ```

   The digest must be equal and all three counts must agree. This catches a changed, added or removed address even when someone rewrites the top-level checksum to match.
- The shell path and the Node path produce the same digest: run `sh references/verify.sh receive.json` and `node references/verify.mjs receive.json`, and compare the destinations value each reports.

4. DNS record. The publisher states the same destinations value outside the file, in a TXT record:

   ```sh
   curl -fsS -H 'accept: application/dns-json' \
     'https://cloudflare-dns.com/dns-query?name=_ahm-verify.agentshelp.me&type=TXT' \
     | jq -r '.Answer[].data' | tr -d '"' | grep '^v=ahm2;'
   ```

   The `sha256=` and `count=` in that record must equal the destinations digest and the count from step 3. A record that disagrees with the file means one of the two is stale: do not use an address from that copy, and fetch both again.

## What each trap looks like

- A changed address breaks step 3 first. The destinations digest moves while the file still carries the old `destinations.value`, so the comparison fails.
- A removed note breaks step 2. The document no longer serializes to the published checksum. The field commitment can still pass, because `notes` is a member that still exists.
- A stale or overwritten checksum breaks step 2 on its own. The document is fine but the published value does not describe it, so a reader who trusts the value is misled.

## Remember

Verification identifies the list. It shows that the copy is the one the publisher committed to. It does not establish who the publisher is, and it does not decide whether to pay.
