# What most teams find out too late

Build every item here in by default. Each one is a mistake that looks fine on day one and
costs a domain, a reply or a renewal later.

## Blocklist lookups

- **Spamhaus refuses public resolvers.** Lookups through 8.8.8.8, 1.1.1.1, 9.9.9.9 and
  many cloud hosts come back as 127.255.255.252, 127.255.255.254 or 127.255.255.255. Those
  codes are errors, not listings. Treat 127.255.255.x as unknown.
- **Test the list before you trust it.** Look up each list's test entry first (`dbltest.com`
  for Spamhaus DBL). If the test entry does not read as listed, every answer from that list
  in that run is unknown. `scripts/dns_check.py` does this for you.
- **SURBL and URIBL refuse too.** Both answer 127.0.0.1 to a blocked query. Same rule.
- **A cloud job needs a key or a private resolver.** A Spamhaus DQS key works from anywhere.

## Status

- **Keep status history.** Every change writes a row: from, to, reason, who, when. "Status
  since" comes from it. Without history nobody knows when a domain went resting, or why.
- **Resting needs an end date.** Set `rest_until` when a domain goes to resting, and list
  overdue ones as needing action. A resting domain without a date is forgotten.
- **Retiring is not deleting.** Keep the MX records so replies to old sends still arrive,
  and redirect the root domain to the main brand site. Turn auto renew off only when you are
  sure nothing still points at the domain.

## Tags and syncs

- **People set tags, jobs write health.** A sync that writes status, brand or purpose will
  undo a person's decision on its next run. Keep tags and health in separate tables.
- **One home for tags.** If a deliverability dashboard already exists, put the tags in its
  database. A tag sheet next to it drifts within a month.
- **No data is not zero.** A domain a source does not cover shows "no data".

## DNS

- **DKIM selector per provider.** Google uses `google`, Microsoft 365 uses `selector1` and
  `selector2`, and resellers pick their own. Ask the user. Checking the wrong selector reads
  as a missing DKIM record when the record is fine.
- **One SPF record only.** Two SPF records on one domain fail SPF entirely. Flag it.
- **DMARC `p=none` forever is a finding.** Flag it on active cold domains.
- **MX must exist** on every sending domain, retired ones included.

## Admin

- **Registration date matters.** A new domain needs 14 to 21 days of warmup before cold
  sends. Show `registered_on` and count warmup from it.
- **Know which registrar account holds each domain**, who holds its two step login, the
  renewal date, auto renew, and the yearly cost. Domains get lost when a person leaves.
- **Retired domains with auto renew on** cost money every year. List them.

## Secrets

- Every key lives in server environment variables: database service key, sending tool keys,
  registrar keys, alert webhooks. List the names in the README; never commit a value.
- The browser never calls a provider. Check the network tab: no key, no provider URL.
- The page needs a login by default. Domain lists and inbox counts are not public data.
