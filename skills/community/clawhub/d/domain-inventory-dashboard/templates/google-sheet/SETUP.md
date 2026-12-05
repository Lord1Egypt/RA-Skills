# Google Sheet setup

Use this path when you want the inventory in a Sheet with no app and no database.

## Steps

1. Create a new Google Sheet.
2. Open **Extensions > Apps Script**, delete the sample code, paste `Code.gs`, and save.
3. Reload the Sheet. A **Domain inventory** menu appears.
4. Run **Domain inventory > Set up tabs**. Approve the permission prompt. It creates three tabs: Domains, Status history, and Health.
5. Import `sample-data/domains.csv` into the Domains tab (**File > Import > Replace current sheet** while on Domains) to see it working, then replace the rows with your own.
6. Run **Run DNS checks** whenever you want fresh MX, SPF, DMARC, and DKIM results. To run it daily, add a time driven trigger for `runDnsChecks` under **Triggers** in Apps Script.

## How it behaves

- **Tags stay yours.** Brand, purpose, and status live on the Domains tab. Only people edit it. The DNS check writes to the Health tab only.
- **Status history.** Every change to the status column adds a row to Status history (when, from, to, who) and stamps `status_since`. Fill the reason column by hand.
- **Due flags.** **Flag overdue rests and renewals** colors resting rows with no `rest_until` or a past one, and rows that renew within 30 days.
- **DKIM selectors.** DKIM keys live at a provider specific name. Google uses `google`; Microsoft uses `selector1` and `selector2`; SMTP resellers vary. Add yours to `DKIM_SELECTORS` at the top of the script.

## Blocklists are not checked in the Sheet

Spamhaus, SURBL, and URIBL refuse lookups that come through public DNS servers such as dns.google, which is the only resolver Apps Script can reach. A refused lookup returns an answer that looks like a listing. To check blocklists, pick one:

- Run `python3 scripts/dns_check.py --csv your-export.csv` on your own computer, which uses your own resolver and tests each list first.
- Use the optional MCP health source described in the skill.

Paste or import the results into the Health tab.
