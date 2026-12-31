# Publishing the sending domain's DNS records

Live mail needs a verified sending domain, and verification needs a handful of DNS records at the
user's DNS provider. This file covers checking the record names, printing the records for the user
to add, and then confirming that Mailfully sees them.

Read [api-essentials.md](api-essentials.md) first for test and live keys. Every CLI call below runs
`npx -y mailfully@1.4.2`, which needs Node 24 or later on the machine and a key the user has already
given to `npx -y mailfully@1.4.2 login` through its hidden prompt. Without the CLI, the user adds the
domain in the dashboard instead (see "Without the CLI" in api-essentials.md).

## Print, never write

DNS is the user's production infrastructure. A wrong record can take down their website or their
existing mail. The agent never writes DNS. It prints the record table for the user to add at
their DNS provider, or points them to one-click setup on the domain's page in the Mailfully dashboard.

Never tell the user to delete, overwrite or edit an existing record. Only missing records get added.
Every one passes the conflict check below first.

## The records

FIRST check that the MAIL FROM name is free (see "SPF lives on the MAIL FROM subdomain" below): its
label can be set only when the domain is added, never changed afterwards. Then add the domain, with
`--mail-from-prefix <label>` if that check picked a label, and keep the JSON output:

```bash
npx -y mailfully@1.4.2 domains add <domain> --json
```

The response carries the domain's `id` (`dom_…`, needed for every later step), its `status`
(`pending` at first) and `records[]`. Each record is `{ type, name, host?, value, priority? }`:

- `type` is `CNAME`, `MX` or `TXT`.
- `name` is the fully-qualified record name.
- `host` is the zone-relative form a DNS dashboard's Host field wants. It may be absent. In the
  copy-paste table, use `host` when present, else `name`. When the sending domain
  is a subdomain (`mail.example.com`), `host` equals `name`, because the zone is unknown.
- `value` is the record's content, and `priority` is present for MX only.

A new domain's list is three DKIM CNAMEs (`<token>._domainkey.<domain>`), an MX and an SPF TXT on the
MAIL FROM subdomain (`send.<domain>` by default), and a DMARC TXT on `_dmarc.<domain>`. Never hardcode
any of them and never type a value from memory: always copy `name`, `value` and `priority` from the
API's output. If the domain was added earlier, read the same list again:

```bash
npx -y mailfully@1.4.2 domains list --json
npx -y mailfully@1.4.2 domains get <domain_id> --json
```

An MX whose `name` is the bare domain appears only once receiving is turned on for the domain. It
routes ALL of the domain's incoming mail, so this flow never writes it: print it and leave it to the
user.

### Reading TXT records back

Providers and `dig` return TXT content QUOTED (`"v=spf1 … ~all"`), and a long value can come back as
several quoted strings. Before comparing or classifying any TXT you read, from `dig` or a DNS
dashboard, normalise it once: remove the surrounding double quotes, then join several quoted strings
into one with nothing between them (`"v=spf1 a" " ~all"` becomes `v=spf1 a ~all`). Then test the
normalised text, ignoring letter case: it is SPF when it starts with `v=spf1`, and DMARC when it starts
with `v=DMARC1`. If you cannot tell, treat it as SPF or DMARC and STOP. For CNAME and MX values,
ignore letter case and a trailing dot (`host.example.net.` is `host.example.net`).

### DMARC for a subdomain sending domain

The DMARC TXT (`v=DMARC1; p=none;` on `_dmarc.<domain>`) is advice, not a requirement: verification
reads only the DKIM and MAIL FROM records, so skipping the DMARC TXT never stops the domain verifying.

When the sending domain is a subdomain (`mail.example.com`), also read the DMARC record of every
name between it and its registrable domain. The registrable domain is the label just above the public
suffix: `example.com` for `mail.example.com`, `example.co.uk` for `mail.example.co.uk`, never `co.uk`.
If you are not sure where the public suffix ends, ask the user rather than guess. For
`a.mail.example.com`, check both:

```bash
dig +short TXT _dmarc.mail.example.com
dig +short TXT _dmarc.example.com
```

If any of these returns a DMARC record (after normalising), do NOT create Mailfully's DMARC TXT, not even in
the printed table. Receivers use `_dmarc.mail.example.com` first and fall back to the parent's policy
only when it is absent, so a `p=none` there would turn the parent's protection for that subdomain
(`p=quarantine`, `p=reject` or `sp=`) into monitoring only. Tell the user the parent's policy already
covers the subdomain.

### SPF lives on the MAIL FROM subdomain, not the apex

The SPF TXT goes on `send.<domain>` (or the chosen MAIL FROM subdomain), never on the bare domain. SPF
is not inherited by subdomains, so the apex's own SPF record (for the user's office mail) is
untouched and needs no change. Never merge Mailfully's SPF into the apex record.

A name may hold exactly ONE TXT record that starts `v=spf1`. A second one is a permerror, and SPF then
fails completely for that name. So BEFORE adding the domain, check that the MAIL FROM name is free:

```bash
dig +short CNAME send.<domain>
dig +short MX send.<domain>
dig +short TXT send.<domain>
```

Without `dig` (`command -v dig` prints nothing), ask the user to look those three names up in their
DNS provider's dashboard and tell you what is there. The same goes for every other lookup in this
file (the conflict check, the DMARC reads, the nameserver walk).

A wildcard record (`*.<domain>`) answers every name under it, so `send.<domain>` can look taken when
nothing was ever put there. First probe a label nobody uses, such as `mf-probe-7d3k9.<domain>`, with
the same three lookups. If the probe answers too, do not STOP: tell the user the zone has a wildcard,
show what it returns, and ask whether `send.<domain>` has a record of its own (their DNS dashboard
lists it) before picking a label.

Normalise the TXT answers first (see Reading TXT records back). If `send.<domain>` already has a
CNAME, an MX or a `v=spf1` TXT, it is in use: pick another label, check that one the same way, and
add the domain with
`npx -y mailfully@1.4.2 domains add <domain> --mail-from-prefix <label> --json` (a single DNS label,
such as `mail` or `bounce`). In the dashboard, the label goes in the add form under Advanced
settings (Mail From subdomain). Never modify, replace or delete an existing `send.` record to make
room, even with the user's yes.

If the domain was already added with a label that is taken, the label cannot be changed. The CLI has
no delete command, so the user deletes the domain in the dashboard (the domain's page, then Delete
domain), and you add it again with a free label and publish the new records. Records already
published for the deleted domain are no longer used: list them for the user to remove, and never
remove them yourself.

## Detect the DNS provider

Find the zone first. Ask for the sending domain's own nameservers, then its parent's:

```bash
dig +short NS <sending domain>
dig +short NS <parent of the sending domain>
```

The zone is the FIRST name that answers with nameservers, walking up from the sending domain to the
registrable domain (`example.com` for `mail.example.com`). Usually that is the registrable domain. If
the sending domain answers itself, it is delegated to its own zone: use it as `<zone>` below. Records
written to the parent zone would never be seen. If no name answers, or the answers are unclear, stop
and ask the user where their DNS is hosted.

Name the DNS host from the zone's nameservers, to tell the user where the records go.
Cloudflare's end in `ns.cloudflare.com`, and Route 53's look like `ns-123.awsdns-45.com`. If the
answer is unclear, ask the user where their DNS is hosted.

## Conflict check

Before printing the final table, look up what already exists at every record name you need (`dig`,
one query per type, or the user's DNS dashboard). Normalise every TXT and CNAME/MX
value as described in Reading TXT records back, then compare each existing record with the one from
`records[]`:

| Found at the name | Do this |
| --- | --- |
| Nothing | Print the record. |
| The same type and the same value (and the same priority for MX) | Already published. Skip it. |
| A TXT starting `v=spf1` with a different value | STOP. Show it to the user. Never add a second `v=spf1` TXT. |
| A CNAME or MX with a different value | STOP. Show it to the user. |
| A CNAME at a name that needs an MX or TXT, or any record at a name that needs a CNAME | STOP. A CNAME cannot share its name with any other record. |
| A TXT starting `v=DMARC1` at `_dmarc.<domain>` | Keep the user's. Skip Mailfully's DMARC TXT: a second DMARC record breaks DMARC for the whole domain. Verification does not depend on it. |
| A subdomain sending domain whose registrable domain has a DMARC record | Skip Mailfully's DMARC TXT (see DMARC for a subdomain sending domain). Tell the user why. |
| Another TXT at the name (not SPF, not DMARC after normalising) | Print the record and say it goes beside the existing TXT. On Route 53 every TXT value at one name lives in one record set, so the user adds the value to that set. |

STOP means: leave that record out of the table, show the user the existing record beside the one
Mailfully needs, and let them decide. Never suggest deleting or overwriting a record to make room.
Before a STOP that rests on a `dig` answer rather than the user's own record list, run the wildcard
probe from the MAIL FROM check: an answer that comes only from a wildcard is not a record at
that name, so say the zone has a wildcard and ask the user instead of stopping.

## Print the records

Print one row per record from `records[]`, in a table the user can copy from. The Host column holds
`host` when present, else `name`:

| Type | Host | Value | Priority |
| --- | --- | --- | --- |
| CNAME | `<host or name>` | `<value from records[]>` | |
| CNAME | `<host or name>` | `<value from records[]>` | |
| CNAME | `<host or name>` | `<value from records[]>` | |
| MX | `<host or name>` | `<value from records[]>` | `<priority from records[]>` |
| TXT | `<host or name>` | `<value from records[]>` | |
| TXT | `<host or name>` | `<value from records[]>` | |

Tell the user, with the table:

- Paste each value exactly as shown. Most DNS dashboards add the domain to the Host for you, so
  paste the Host column. Use the full `name` instead if the dashboard asks for the complete name.
- When `host` equals `name` (a subdomain sending domain), these are complete record names. Paste them
  exactly as shown, and do not shorten them.
- Set every CNAME to DNS only (no proxy), and keep the conflict check above in mind: one `v=spf1`
  TXT per name, and never replace an existing record. Leave the DMARC row out when the conflict
  check skips it (an existing DMARC record, or a parent domain's policy for a subdomain sending
  domain), and say why.
- Your domain's page in the dashboard (dashboard.mailfully.com → Domains) offers one-click setup for
  supported DNS providers. Its "Set up with" button writes the records at the provider for them.

## Verify

Once the user says the records are in, ask Mailfully to check:

```bash
npx -y mailfully@1.4.2 domains verify <domain_id> --json
```

Read `status` from its JSON and report it to the user. Check again about every 30 seconds, for up to
10 minutes in all. Stop early on `verified`, on `failed`, or on an error. The command exits 0 for
every status. An API error (a revoked key, or 409 `domain_parent_taken`) prints a message to stderr
and returns no status: stop and show it.

- `verified`: done. Live mail from this domain can start.
- `pending`: still checking. DNS changes can take longer than 10 minutes.
- `partially_verified`: one part (DKIM or MAIL FROM) is verified and the other is not yet. For a new
  domain it is still checking. Once the check window has run out, it is final for the missing part.
- `failed`: the check window for a record ran out before it was found.

After the last check, report where each record stands from:

```bash
npx -y mailfully@1.4.2 domains get <domain_id> --json
```

The JSON reports per part, not per record: `dkim_status` covers the three DKIM CNAMEs and
`mail_from_status` covers the MX and the SPF TXT. Each is `not_started`, `pending`, `verified` or
`failed`. Verification does not depend on the DMARC TXT, and `dmarc_status` is not a live signal:
ignore it. To show what the internet answers right now, query each record's `name`:

```bash
dig +short CNAME <name>
dig +short MX <name>
dig +short TXT <name>
```

If the domain is not `verified` after 10 minutes, stop checking and hand off. Tell the user that DNS
can take longer, and that the domain's page in the dashboard (dashboard.mailfully.com → Domains)
keeps checking on its own while it is open. That page shows one status per record: Pending, Not
found, Failed (with the reason) or Could not check. On `failed`, the page restarts the check by
itself once every record matches, at most once an hour. The user can also rerun `domains verify` at
any time. Keep using the test key until the domain is verified.
