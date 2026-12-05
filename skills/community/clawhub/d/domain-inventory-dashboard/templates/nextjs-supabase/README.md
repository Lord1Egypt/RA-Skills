# Domain inventory starter app (Next.js and Supabase)

A small app that renders the Domains page from a Supabase database. Tags are edited by people; health comes in through `POST /api/sync` and lands in its own table, so a sync never overwrites a tag.

## Run it locally

1. Create a Supabase project. Open the SQL editor and run `supabase/schema.sql`. It is safe to run again after an update.
2. Copy `.env.example` to `.env.local` and fill in `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and a long random `ADMIN_TOKEN`.
3. Add the first login. In Supabase, open Authentication, invite your email, copy the new user id, and run `insert into team_members (user_id) values ('<user id>');` in the SQL editor. Under Authentication, URL Configuration, add `<your app address>/auth/callback` as a redirect URL.
4. Install and start:

   ```bash
   npm install
   npm run dev
   ```

   Set `APP_URL` to the address `npm run dev` prints, for example `export APP_URL=http://127.0.0.1:3000`.

5. Preview the sample list. Nothing is written yet; the reply lists how many rows would be written and every row error (a domain listed twice, a resting domain with no `rest_until`, a status or purpose that is not allowed):

   ```bash
   curl -X POST $APP_URL/api/import \
     -H "Authorization: Bearer $ADMIN_TOKEN" --data-binary @../../sample-data/domains.csv
   ```

   Then write the valid rows with the same call to `$APP_URL/api/import?commit=1`.

6. Send health rows:

   ```bash
   python3 ../../scripts/dns_check.py --csv ../../sample-data/domains.csv --json \
     | python3 -c 'import sys,json;print(json.dumps([json.loads(l) for l in sys.stdin]))' \
     | curl -X POST $APP_URL/api/sync -H "Authorization: Bearer $ADMIN_TOKEN" \
       -H "Content-Type: application/json" --data-binary @-
   ```

7. Open `$APP_URL` in your browser and sign in with the email link.

## What is where

| Path | Purpose |
| --- | --- |
| `middleware.ts` | Every page needs a signed in user. API calls with a bearer token are checked in the route |
| `app/login/page.tsx`, `app/auth/` | Email sign in link, callback, and sign out |
| `app/page.tsx` | Team view. Reads the `domain_inventory` view with the signed in user's session, so row level security applies |
| `app/client/page.tsx` | Agency mode, read only client view. Same view, limited to the client's own brands by the policies |
| `app/domains-table.tsx` | Client component: summary cards, filters, table |
| `app/api/import/route.ts` | CSV import. Preview by default; `?commit=1` writes the valid rows. Brands match on client plus name. Checks live in `lib/import-check.ts` |
| `app/api/sync/route.ts` | Health import. Writes `health_snapshots` only and rejects rows that carry tag fields |
| `lib/supabase.ts` | Server only service role client, used by import and sync only. The build fails if a client component imports it |
| `lib/session.ts` | Session client and role lookup (team, client, or none) |
| `supabase/schema.sql` | Tables, status history trigger, the view, row level security, and the agency client login |

## Rules this app keeps

- Login is on by default. Team logins (rows in `team_members`) see and edit everything; client logins (rows in `client_users`) see only their client and cannot write; any other signed in user sees nothing.
- Only the Supabase URL and anon key are public. The service role key, `ADMIN_TOKEN`, and sending tool keys are server only.
- Import and sync accept `ADMIN_TOKEN` (for scheduled jobs) or a signed in team member. Client logins are refused.
- A resting domain must have `rest_until`. The view shows "Rest overdue" once that date passes.
- Every status change writes a row to `domain_status_history`.
- Agency mode: invite each client user in Supabase Auth and add a row to `client_users`. They land on `/client`.

## Hosting

Any Node host works. Set the same environment variables in the host's settings. Schedule the sync (a cron job, a GitHub Action, or your host's scheduled functions) to run the DNS script and connectors and post to `/api/sync`.
