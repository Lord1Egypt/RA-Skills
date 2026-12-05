# Stacks

The default for the team app and agency mode is Next.js with Supabase, scaffolded from
`templates/nextjs-supabase/`. Offer the others when the user already runs one of them, or
asks. Whatever the stack, the rules in `data-model.md` and `gotchas.md` stay the same.

| Stack | When it fits | Notes |
| --- | --- | --- |
| Next.js and Supabase (default) | New app, or a team that wants login and a real database with little setup | Supabase gives Postgres, login and row level security on a free tier. Scheduled jobs run as a Supabase scheduled function, a host cron, or a GitHub Actions schedule |
| Existing repo | The user already has a dashboard | Read it first. Add the domains page and tables to it, in its framework, styling and data layer. Do not start a second app next to it |
| Next.js with another Postgres (Neon, RDS, a local Postgres) | The user has a database already | Same tables. Add login with the auth the repo uses |
| SvelteKit or Remix | The user's team works in it | Same page, same tables. Port the components, not the layout rules |
| Airtable as the database | Non technical editors who already live in Airtable | Tables `Domains`, `History`, `Health`, `Brands`. Status history needs an automation that writes a `History` record when Status changes. Health jobs write through the Airtable API from a server job, with the key in the server environment |
| Google Sheets as the database | The Sheet setup, or a small app on top of an existing sheet | See `setups.md`. One editor at a time is the comfortable limit |
| Plain HTML and a JSON file | A read only view, local only, no login | Start from `assets/template.html`. A scheduled script writes the JSON; editing happens in the CSV |

## Default stack details

- Tags and health are separate tables (see `data-model.md`). The page reads the latest
  health row per domain.
- Login is on by default. Agency mode adds a client role checked by row level security.
- Every key lives in server environment variables: the service key, sending tool keys,
  registrar keys, alert webhooks. The browser only gets the public anon key, and row level
  security decides what it can read.
- The scheduled job runs `scripts/dns_check.py` and the connectors in `connectors/`, writes
  one health row per domain per run, logs a failure per domain, and never stops the whole
  run because one domain failed.
