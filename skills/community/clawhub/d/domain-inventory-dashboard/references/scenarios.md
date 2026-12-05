# Scenario options

Every option below has a default. For each one the user can keep the default, change it,
customize it, or switch it off. Present them as one table (option, default, choice) in the
plan, and record the final choices in one settings file or `Settings` tab so they can be
changed later without a rebuild.

| # | Option | Default | Off means |
| --- | --- | --- | --- |
| 1 | Setup | None. The user picks Sheet, team app or agency mode | Not optional |
| 2 | Sending setup | Google or Microsoft inboxes | Not optional; pick one or more |
| 3 | Status rules | Suggest only | Statuses change by hand only, no suggestions |
| 4 | Capacity planning | On, weekly sends per brand | No capacity card |
| 5 | Cost | On, cost per domain and per inbox each month | No cost columns |
| 6 | Placement testing | Off | No placement column |
| 7 | Migration mode | Off | No checklist |
| 8 | Alerts | Off until the page is in use | No alerts |
| 9 | Ownership | On | No ownership fields |
| 10 | Compliance per brand | On | No compliance fields |
| 11 | Hosting | Follows the setup | Not optional |

## 1. Setup

See `setups.md`. The user picks; the skill never assigns a setup from the domain count.

## 2. Sending setup

Pick every one that applies. Each adds its own fields.

- **Google or Microsoft inboxes** (default): health is tracked per domain and per inbox.
  Inbox count, and per inbox connection status where the sequencer reports it.
- **SMTP resellers**: adds the reseller name and the end date of the trial or contract,
  with a flag 14 days before it ends.
- **Dedicated IP (Mailgun, SES and similar)**: adds the sending IP, IP reputation, IP
  blocklists (Spamhaus ZEN, Barracuda, SpamCop) and IP warmup stage.
- Customize: add any other provider type as a value in the provider list.

## 3. Status rules

- **Suggest only** (default): the page flags "move to resting" when a domain crosses a
  limit, and a person decides. The flag shows in Next action.
- **Automatic**: a scheduled job moves a domain to resting above the spam limit, returns it
  to active after the rest period, and retires it after a set number of rest cycles. Every
  automatic change writes a history row with `changed_by` set to the job, and asks for
  approval the first time it runs.
- Defaults the user can change: spam limit over 7 days 5 percent for amber and 15 percent
  for red; bounce limit 2 percent amber and 3 percent red; any blocklist hit is red; rest
  period 21 days; retire after 3 rest cycles.
- Off: statuses change by hand only.

## 4. Capacity planning

- **Weekly sends per brand** (default on): inboxes x daily cap per inbox x send days per
  week, counting active domains only. Defaults: 30 sends per inbox per day, 5 send days.
- **Domains to buy ahead** (option): for a target weekly volume, how many domains and
  inboxes to buy now, counting a warmup of 14 to 21 days (default 21) before a new domain
  counts as capacity.
- Customize: daily cap per provider, send days, warmup length, inboxes per domain
  (default 3 for Google or Microsoft, as reported for resellers).

## 5. Cost

- **Cost per domain and per inbox each month** (default on), from the yearly domain cost
  and the inbox price per provider.
- **Cost per 1,000 sends** (option), using the sends the sequencer reports.
- **Retired with auto renew on** (default on): a list of retired domains that will still
  renew, so they can be canceled before the renewal date.
- Customize: currency (default USD), inbox price per provider.

## 6. Placement testing

- **Off** (default).
- **Seed list**: the user sends to seed inboxes they own at Gmail, Microsoft and Yahoo, and
  enters the result per domain with a date.
- **Paid tester**: GlockApps, MailReach, or the sequencer's own test. Results land in a
  placement column through a connector if the tool has an API, or by hand if not.
- Customize: how often a domain is retested (default every 30 days).

## 7. Migration mode

- **Off** (default). Turn it on when moving domains to a new sequencer.
- When on, each domain gets a checklist with a date per step: reconnect inboxes in the new
  tool, carry over or restart warmup, check DNS (SPF include for the new tool, DKIM,
  tracking domain), move active sequences, pause the old tool, and remove the old tool's
  SPF include once nothing sends from it.
- Customize: add, remove or reorder steps; set the old and new tool names.

## 8. Alerts

- **Off** (default) until the page is in use.
- Where: Slack (default when on), email, or Microsoft Teams. Webhook URLs and keys live in
  server environment variables.
- When: instant for blocklist hits and missing DNS records, and one daily digest for the
  rest (default). Or everything instant, or everything in the digest.
- On what (each on by default once alerts are on): a new blocklist listing, spam rate over
  the red limit, a missing SPF, DKIM, DMARC or MX record, a renewal within 30 days with auto
  renew off, a resting domain past its rest end date, and a failed sync.
- Customize: add or drop events, change limits, route per brand or per client.

## 9. Ownership

- **On** (default): per domain, the registrar account that holds it and the person who
  holds that account's two step login.
- **Handover report** (default on): one export per person listing every registrar account,
  domain and two step login they hold, for when someone leaves.
- Customize: add the DNS host account and the inbox provider admin.

## 10. Compliance per brand

- **On** (default): per brand, the physical mailing address, the unsubscribe method (one
  click header, reply to stop, or link), and the regions the brand sends to.
- The page flags an active cold domain whose brand has no address or no unsubscribe method.
- Customize: add a lawful basis note per region, or switch the whole section off.

## 11. Hosting

- Follows the setup: the Sheet lives in Google Drive; the app runs on Vercel, Netlify, or
  locally only.
- Default for the app: Vercel or Netlify, whichever the user already has; local only if they
  have neither.
- Local only means no login is needed and nothing is public, and the scheduled checks run
  from the user's own machine with cron or a task scheduler.
- Customize: any host that runs Node.js and a scheduled job works.
