# Intake: ask first, then propose a plan

Send these questions in one message. Offer the default in brackets for each, so the user
can answer "defaults" to any of them. Write no code before the answers come back.

## Questions

1. **Setup.** Which of the three fits how you work? Google Sheet with Apps Script, a team
   app, or agency mode with clients above brands. See `setups.md`. [no default: you pick]
2. **Where it lives.** An existing repo you want this added to, or a new app? If a repo,
   name it; it gets read first (framework, styling, data layer, auth) before any plan.
   [new app from `templates/nextjs-supabase/`]
3. **Where the tags live.** Supabase or another Postgres, Airtable, or a Google Sheet.
   [the same database the health data lands in]
4. **Brands.** Names, and a color for each if you have brand colors. For agency mode, the
   clients and which brands belong to each.
5. **Purposes.** [cold outbound, warmup only, newsletter, brand or redirect] Keep, rename,
   add or remove.
6. **Statuses.** [active, resting, set aside, retired] Keep, rename, add or remove.
7. **Starting list.** A CSV or sheet of current domains? Which columns does it have?
   [`sample-data/domains.csv` shows the expected columns; with no list, the sample data is
   loaded so the page works on day one]
8. **Integrations.** For each, which tool you use and whether you have API access:
   - Registrar: Namecheap, GoDaddy, Cloudflare, Porkbun, Squarespace Domains, other
   - DNS host, if it is not the registrar
   - Inbox provider: Google Workspace, Microsoft 365, an SMTP reseller, Mailgun or SES
   - Sequencer: Instantly, Smartlead, Apollo, Lemlist, Salesloft, Outreach, other
   - Warmup: built into the sequencer, or a separate tool
   - Google Postmaster Tools: are the domains verified there?
   - DKIM selector per inbox provider (see `gotchas.md`)
9. **Who uses the page, and does it need a login?** [login required: domain lists and
   inbox counts should not be public]
10. **Alerts.** Where, how often and on what. See scenario 8 in `scenarios.md`.
    [no alerts until the page is in use]

Then walk the scenario options in `scenarios.md`. Present them as a table of option,
default and the user's choice. Most users keep most defaults; ask only about the rest.

## The plan to propose

Reply with these parts, then stop and wait for an explicit yes:

1. The setup chosen
2. A table of every scenario option: the choice, the default, and whether it is on
3. The stack (see `stacks.md`), or the existing repo and what it already uses
4. The data model from `data-model.md`, adapted to the answers
5. Which integrations get wired now, which later, and which stay manual
6. Every secret as an environment variable name, never a value
7. The build order:
   1. Data model, seed brands, CSV import with preview and duplicate check
   2. The page with tags only: summary cards, filters, table, edit panel, status history
   3. Health pulls on a schedule: DNS and blocklists first, then the sending tool, then
      registrar and Postmaster
   4. Alerts, if asked for

Show the page to the user after step 2, before any sync is wired. A tags only page is
already useful, and it is the cheapest point to change a column.
