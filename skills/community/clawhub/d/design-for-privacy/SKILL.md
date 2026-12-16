---
name: design-for-privacy
description: Applies privacy by default when an app, site, service, bot or dataset collects, stores, logs, sends or shows data about people - maps where their data passes, keeps only named fields, avoids plain IP addresses, previews what leaves the machine, limits retention, keeps secrets out. Use when building or changing reports, logs, counters, support intake, update checks, accounts, bots, datasets or any network feature, or when privacy is raised.
---

# Design for privacy

Engineering guidance, not legal advice: obligations depend on where your users are. The strict defaults in
[references/defaults-to-edit.md](references/defaults-to-edit.md) apply unless the project chose differently. Look
first in its instructions (Project facts), its decision record and its existing privacy page; with none, use the
defaults and write down which ones you keep. The page that describes the result is
[write-privacy-notices](../write-privacy-notices/SKILL.md).

## Decide who counts

"People" are app users, site visitors, anyone who writes or opens an issue, people in your datasets, and chat users of a
bot. Yours to protect: what you write, send, keep or copy from reports. Servers, mailboxes, backups and third parties
belong to whoever runs them; adding a third party needs a reason.

## Map the data before it ships

For each place a person's data passes, record what is written, where it goes, how it is transformed and when it
expires: what the app writes locally, what it sends, what a bug report holds, what the site loads from elsewhere,
what the host or relay logs, what you keep from support requests, what a bot reads and stores, datasets and saved
notebook outputs. Table: [references/data-map.md](references/data-map.md).

## Rules

Collect less (no analytics, tracking cookies or access logs unless needed); no plain IP addresses in records (a keyed
hash or a masked prefix if a counter needs one); people see what they share before it leaves, with free text, paths and
names opt-in; expire everything you keep, copies included; copy only what you need from what people post to be seen;
keep secrets out of logs, crash notes, commits, builds, packages and chats. The limit for each area, with the
reason to change it: [references/defaults-to-edit.md](references/defaults-to-edit.md).

## Traps

- Every fallback path: an error handler or crash hook can record more than the normal path.
- Allowlist named fields. Keep referrers, query strings, cookies, authorization headers, client hints, language and
  form text out of logs; use fixed error codes where a diagnostic would copy a request or someone's text.
- Trimming the home folder to `~` leaves project and file names behind: treat those as personal.
- Security blocklists may keep an address of observed abuse, for as long as the block is needed.

## Done when

You triggered a normal run and an error path with a fake address, user name and project path, and found no fake value
in any output (logs, stored records, reports). Anything found is a leak, even if only local. Worst-case content for
the preview screen: [stress-test-ui](../stress-test-ui/SKILL.md); a leak found: [fix-bugs](../fix-bugs/SKILL.md).

## Read more

- [references/defaults-to-edit.md](references/defaults-to-edit.md): the default for each area, and when to change it.
- [references/data-map.md](references/data-map.md): the table to fill in, with questions per row.
