# The three setups

Offer all three and let the user pick. Never choose one for the user from the number of
domains: a solo operator with 300 domains may want the Sheet, and a team with 15 domains
may want the app. Name what each one costs in effort, then let them decide. A user can
start with one and move later; the column names are the same in all three, so an export
from one imports into the next.

| | Google Sheet | Team app | Agency mode |
| --- | --- | --- | --- |
| What it is | One spreadsheet with tabs, plus Apps Script for the checks | A small web app on a database | The team app with clients above brands |
| Template | `templates/google-sheet/` | `templates/nextjs-supabase/` | `templates/nextjs-supabase/` with agency mode on |
| Who edits | Anyone with edit access to the sheet | Logged in team members | Your team; clients only read |
| Status history | An append only tab, written by an edit trigger | A history table written on every change | Same as the team app |
| Health checks | Apps Script calls the public DNS over HTTPS service on a time trigger | A scheduled server job runs `scripts/dns_check.py` and the connectors | Same, per client |
| Login | Google sharing | App login | App login, plus a read only login per client |
| Setup time | Under an hour | An afternoon | A day |

## Google Sheet with Apps Script

- Tabs: `Domains` (tags and the latest health), `History` (append only), `Health` (one row
  per check, written by the script), `Brands`, `Settings` (thresholds and selectors).
- The `Domains` tab holds the summary cards as formulas at the top, so the layout follows
  `assets/reference.png` as closely as a sheet allows.
- An `onEdit` trigger writes a `History` row whenever the status cell changes and stamps
  Status since. Ask the user to install it; Apps Script triggers need their consent.
- A time trigger runs the DNS and blocklist checks. Apps Script cannot use a local
  resolver, so blocklist answers come through a public DNS over HTTPS service and Spamhaus
  will often refuse them (see `gotchas.md`). Show refused results as unknown and offer a
  Spamhaus DQS key or the app setup if blocklist results matter.
- Keys for sending tools go in Script Properties, never in a cell.

## Team app

- The default stack is Next.js with Supabase (`stacks.md` lists the others).
- One page, laid out like `assets/reference.png`: title with the total count, three summary
  cards (by brand, by purpose, by status), a filter row, then the table.
- Health arrives from scheduled server jobs. The page reads stored rows only and never
  calls a provider on page load.

## Agency mode

Everything in the team app, plus:

- A `clients` table above `brands`. Each brand belongs to one client.
- A client switcher at the top, and a "By client" summary card in place of or beside "By
  brand". Agencies choose which.
- One view per client that shows only that client's brands and domains.
- A read only client login. Clients see their own domains, statuses and health, and never
  see another client, internal notes, registrar accounts, costs or two step login holders,
  unless the agency turns a column on for them.
- Row level rules in the database enforce the client boundary, not only the page. Test it
  by logging in as a client and requesting another client's domain directly.
- Per client alerts and a per client export.

Defaults inside agency mode the user can change: which columns clients see (default:
domain, brand, purpose, status, status since, inboxes, spam 7d, blocklists), whether
clients may add notes (default: no), and whether each client gets its own alert channel
(default: yes).
