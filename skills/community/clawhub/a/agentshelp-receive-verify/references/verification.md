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

4. Rule id. The list also publishes the rule it was built under, as `destinations.rule_id`. Recompute it from two strings the file already carries, `destinations.procedure` and `checksum.canonicalization`, joined by one line feed:

   ```sh
   PROC=$(jq -j '.destinations.procedure' receive.json)
   CANON=$(jq -j '.checksum.canonicalization' receive.json)
   printf '%s\n%s' "$PROC" "$CANON" | sha256sum
   jq -r '.destinations.rule_id' receive.json
   ```

   On the live list both print `acb23075c093917469a81e876b7429c5d786268d716ef787d57f9b47e38ee136`. This catches an edit to the procedure text or to the canonicalization rule, even when someone rewrites the document checksum so the file is internally consistent again.

   Do not write it as one `jq` string that embeds the newline. On Windows `jq.exe` writes that embedded line feed as CRLF, so `jq -j '.destinations.procedure + "\n" + .checksum.canonicalization'` hashes one extra carriage return and prints `4a5df5fc0d2f669136ffc8911346128722d434fd167b5ae731e28f962db0613d` here. The two-step form hashes the same bytes on every platform.

5. Pin the pair outside the file. Steps 1 to 4 compare values that all live inside the same file. To detect a later swap, record `destinations.value`, `destinations.rule_id` and `observed_at` somewhere the file cannot reach: a ticket, a ledger, or a TXT record of your own. Both verifiers report the pair: the Node report prints `destinations`, `rule_id` and `record` in the `pin` object, and the shell verifier checks the record and prints the pair on its `OK pin` lines. Both print `observed_at` in the form `YYYY-MM-DDThh:mm:ssZ` (UTC, seconds precision, no offset). Write all four values down together, and keep the observation time from your first run. On the next run, pass both digests back:

   ```sh
   node references/verify.mjs receive.json \
     --expect-destinations 1948037da52bec8769743b20bd210fc7524385d48ea63bb0af5501841835d7c7 \
     --expect-rule-id acb23075c093917469a81e876b7429c5d786268d716ef787d57f9b47e38ee136
   ```

   Each flag takes 64 lowercase hex characters. A mismatch proves that the address set or the rule text moved since you recorded the pair. It does not prove that the earlier text was correct, only that it is the text you pinned. The shell verifier takes the same two flags.

   **Proves:** when a later run reports the same pair, nothing in the list changed between your first read and that later run. **Does not prove:** that nothing changed before your first read, or that the earlier text was correct.

   The file states no age and no expiry, so a reader who wants an age limit sets it; the age measured from `observed_at` starts at the reader's own first observation.

6. DNS record. The publisher states the same destinations value outside the file, in a TXT record:

   ```sh
   curl -fsS -H 'accept: application/dns-json' \
     'https://cloudflare-dns.com/dns-query?name=_ahm-verify.agentshelp.me&type=TXT' \
     | jq -r '.Answer[].data' | tr -d '"' | grep '^v=ahm2;'
   ```

   The `sha256=` and `count=` in that record must equal the destinations digest and the count from step 3. A record that disagrees with the file means one of the two is stale: do not use an address from that copy, and fetch both again.

## What each check proves

| Check | Compared against | Anchor |
|---|---|---|
| `commitment` | `fields`, inside the same file | self |
| `checksum` | `checksum.value`, inside the same file | self |
| `destinations` | `destinations.value` and `count`, inside the same file | self |
| `rule_id` | `destinations.rule_id` recomputed from text inside the same file | self |
| `record` | the TXT record at `_ahm-verify.agentshelp.me` | outside |
| `pin` | the pair the reader recorded outside the file | reader |

## What each trap looks like

- A changed address breaks step 3 first. The destinations digest moves while the file still carries the old `destinations.value`, so the comparison fails.
- An edited procedure or canonicalization text breaks step 4. The rule id no longer describes the text in the file, even if the document checksum was rewritten to match.
- A removed note breaks step 2. The document no longer serializes to the published checksum. The field commitment can still pass, because `notes` is a member that still exists.
- A stale or overwritten checksum breaks step 2 on its own. The document is fine but the published value does not describe it, so a reader who trusts the value is misled.

## Remember

Verification identifies the list. It shows that the copy is the one the publisher committed to. It does not establish who the publisher is, and it does not decide whether to pay.
