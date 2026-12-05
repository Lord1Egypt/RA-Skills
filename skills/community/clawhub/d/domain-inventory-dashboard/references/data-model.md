# Data model

The column names match `sample-data/domains.csv`, the connectors' shared format in
`connectors/schema.json`, and the starter app in `templates/nextjs-supabase/`. Keep them
the same in every setup, so an export from one setup imports into another.

## Tables

| Table | Written by | Holds |
| --- | --- | --- |
| `clients` | People | Agency mode only. Name, and which brands belong to the client |
| `brands` | People | Name (unique within its client, so two clients can each have a "Brand A"), color, main site, and the compliance fields: physical address, unsubscribe method, send regions |
| `domains` | People | One row per domain: the tags and the admin fields below |
| `domain_status_history` | The app, on every status change | From status, to status, reason, who changed it, when |
| `domain_health` | Scheduled jobs only | One row per domain per check run, per source |

## Tag fields on `domains` (set by people)

| Field | Values or format |
| --- | --- |
| `domain` | Lowercase, no `www`, no scheme, no trailing dot. Unique |
| `client` | Agency mode only |
| `brand` | One of `brands` |
| `purpose` | `cold_outbound`, `warmup_only`, `newsletter`, `brand_redirect`, or the user's own list |
| `status` | `active`, `resting`, `set_aside`, `retired`, or the user's own list |
| `status_since` | Date. Written from the history table, never typed |
| `rest_until` | Date. Required when status is `resting` |
| `next_action` | Short text, for example "Delist, rest 21d" or "Ready Dec 7" |
| `notes` | Free text |

## Admin fields on `domains` (set by people, or by a registrar sync if one exists)

`provider`, `registrar`, `registrar_account`, `registered_on`, `renews_on`, `auto_renew`,
`yearly_cost`, plus the ownership fields from scenario 9 (two step login holder) and the
sending setup fields from scenario 2 (reseller contract end, sending IP) when switched on.

A registrar sync may write `renews_on` and `auto_renew`, because those are facts the
registrar owns. It never writes a tag field.

## Health fields on `domain_health` (written by jobs only)

From `connectors/schema.json`: `domain`, `source`, `checked_at`, `inboxes`, `sent_7d`,
`bounce_rate_7d`, `spam_rate_7d`, `warmup_score`, `blocklists`, `dns` (MX, SPF, DKIM,
DMARC), and `errors`. A failed read goes into `errors`; it never becomes a zero.

## Rules

1. People set tags. Jobs write health. A job never writes a tag field, and the page never
   writes a health field. Keep them in separate tables so the rule holds by construction.
2. Every status change writes one `domain_status_history` row and updates `status_since`
   from it. A bulk change writes one row per domain with the same reason.
3. Moving a domain to `resting` requires `rest_until`. The page lists resting domains past
   `rest_until` as needing action.
4. The table on the page reads the latest health row per domain and source (a view, or
   `distinct on (domain)` ordered by `checked_at`).
5. Show "no data" when a source has no row for a domain. Never show a zero for missing data.
6. CSV import: preview first, flag duplicates, invalid domains and unknown brands, then
   insert. Status history starts with one row per imported domain, using the CSV's
   `status_since` when present.
