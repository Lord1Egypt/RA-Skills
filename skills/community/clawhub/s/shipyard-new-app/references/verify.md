# Verify

Run: `node "${CLAUDE_PLUGIN_ROOT}/scripts/verify.mjs" <appDir>` (add `--url <address>` if the address is not saved yet, `--only routes,auth` to re-run some checks). It prints a tick or cross per check, plus what it could not check and why. A full run saves `<appDir>/.shipyard/verify.json` and writes the result to the profile; a run with `--only` does not change that status. Exit 0 = every check that ran passed; exit 1 = a check failed, or nothing could be verified (no check ran, or a check you picked with `--only` was skipped). A line that says NOT VERIFIED or NOT FULLY VERIFIED is not a pass: do not tell the student the app works. An app that shares its Supabase project with other apps (`--shared`) skips the `auth` and `isolation` checks and the sign-in part of `browser` unless you add `--allow-test-users`: a test user runs the other apps' sign-up triggers, so it only happens when the owner agrees. Say so; do not call those checks passed.

Re-run after every fix. "Vercel says ready" is not proof; only the real address passing is.

| Check | What it proves | If it fails |
|---|---|---|
| hygiene | Every link and button has a readable name (logo text hidden on phones counts as none); no tablist/menu roles without their items; warns on non-composited animations and a missing script-src CSP; CI can pass (local actions exist, lock file matches package.json, workspace packages built before tests); sign-in API routes do not crash without env vars; zoom is not locked; there is a meta description; an SPA catch-all rewrite has a real public/robots.txt; accent-coloured text is readable in dark mode. Warns when the app is marked private (noindex), when robots, sitemap or metadataBase/canonical are missing, when the root layout or home page hard-codes noindex outside the private switch,  and when public/ has images but no IMAGE-SOURCES.md licence log | Add `aria-label`; run `npm install` and commit the lock file; add the build step; guard the env vars. Private warning: ask the owner, delete the marker to go public |
| lighthouse (only with `--only lighthouse`) | Lighthouse on `/`, `/about`, `/sign-in`, phone and desktop: performance 90, accessibility 95, best practices 95, SEO 90 (SEO skipped for private apps) | Fix the audits it names (see `launch/references/seo-performance.md`), redeploy, re-run |
| routes | Home, about, help, privacy, terms, sign-in, manifest, icons, robots, sitemap and llms.txt answer 200; a made-up page gives a styled 404 with the app name; sign-up refuses a wrong address with a message; every `GET` API route is opened without a login and gives nothing away | A route 404 or 500: look at the page file. An API route that answers: check the login in it and take it off `PUBLIC_PREFIXES`. Public on purpose: see "Exceptions" below |
| database | The migration files: every table has row level security, is in `isolation.json`, and no rule is just "true" | Add a migration that fixes the rule |
| code | `npm run typecheck` and `npm test` pass (skipped until `npm install`) | Fix the first error it names |
| version | The site runs the commit in this folder, and nothing here is unsaved | Commit, push and run `deploy.mjs` again; read its output, the last deploy may have failed |
| protection | Visitors are not stopped by a Vercel login wall | Run `provision-vercel.mjs` again, or turn off Deployment Protection in the Vercel project settings (the script prints the click path) |
| auth | A throwaway user can be created, sign in, load their profile and sign out | Cookie name in `proxy.ts` must match `src/lib/supabase/cookies.ts`; check Supabase redirect URLs include the app address (`deploy.mjs` adds it) |
| isolation | Asks the live database directly: user B cannot see, change, delete or plant user A's rows; nobody can change `is_admin` (or a column listed as `"protected"`) on their own row; signed-out visitors see nothing; every live table is on the list; no live rule is just "true" (needs the Supabase access token). An error counts as not tested, never as safe | A table lacks row level security or has a too wide rule. Add a migration; never loosen the test |
| browser | At phone size, light and dark: the home page has a heading, text and the app's name, no console errors, no failed requests, no sideways scrolling; a throwaway user signs in through the form and opens every page in the menu; two screenshots saved | Fix the error shown. If skipped, run `npm install` in the app (Playwright) and `npx playwright install chromium` |
| proxy | `src/proxy.ts` exists, exports `proxy`, covers every `/api/auth/*` route, cookie name matches, no private page or API route is on the public list or left out by the matcher, `/api/health` is public and answered before any sign-in call, and sign-in calls time out (`auth-fetch.mjs`) | Add the missing prefix to `PUBLIC_PREFIXES`. Restore the health route and the timeouts; a stuck database otherwise leaves sign-in spinning |
| secrets | No key-shaped text and no value from `.env.local` in tracked files, in the built browser files or in what the live site sends; no private key under a `NEXT_PUBLIC_` name; .env and .env.local are not tracked; the secret server key (under any name) is used only in the files every Shipyard app has for it | For the server key: use the signed-in person's own client (`createSupabaseServer`) in routes and server actions, so the database privacy rules apply. A file that really needs it: see "Exceptions" below. For keys: remove the key from the file, rotate it at the provider (a leaked key counts as stolen), and if it was committed ask before rewriting history |

## Exceptions

One app's deliberate exceptions live in `.shipyard-verify.json` in that app's folder, committed, each with a reason. Never edit the plugin for them: the next update removes the edit, and it would count for every app. The report shows every exception it used.

```json
{
  "serverKeyFiles": { "src/lib/digest/store.ts": "the nightly digest reads every user's settings" },
  "publicApi": { "/api/opening-hours": "the same public list for everyone" },
  "sharedLogin": "one sign-in for every app on example.com"
}
```

In `supabase/isolation.json`: `"noOwner": "reason"` instead of `ownerColumn` for a table whose rows belong to nobody, `"sharedRead": true` when every signed-in person may read all rows, `"protected": ["plan"]` for columns people may not change on their own row.

## Reporting

- CI counts only if it ran: for each workflow, `gh run list --workflow <file> --limit 1` must show a completed run whose steps executed. A job that was skipped, never triggered, or failed at setup (wrong path, missing action) is NOT VERIFIED.

- After you fix anything verify or a review found, re-run the review on the fixed code (verify again, then read the diff of the fixes) before launch. Fixes bring new bugs, and a clean run from before the fix proves nothing about the fix.

- Say which checks passed and which were skipped, with the reason.
- Show the screenshot paths and say what you see. If you did not look, say so.
- Sign-in buttons: click each provider button twice quickly. One popup or redirect, spinner and "Signing in…" shown, every other sign-in control disabled, the button back after a closed popup or the Back button (`references/sign-in-pending.md`). Verify does not test this; check it by hand and say so.
- Things verify does not cover: forgot-password email (needs a verified domain), Google sign-in, payments, real devices, accessibility. Say "not verified" for what applies.
