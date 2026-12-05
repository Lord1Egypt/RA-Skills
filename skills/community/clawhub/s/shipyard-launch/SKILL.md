---
name: launch
description: "Take an app from a free test address to a real product: own domain, real sign-up emails, privacy and terms pages, payments, an email list, phone and desktop apps, and a go-live check. Use for \"launch\", \"go live\", \"custom domain\", \"real emails\", \"privacy policy\", \"terms\", \"payments\", \"Stripe\", \"subscriptions\", \"newsletter\", \"app store\", \"play store\", \"publish to the app stores\", \"Capacitor\", \"TestFlight\", \"store screenshots\", \"desktop app\", \"Mac app\", \"Mac utility\", \"menu bar app\", \"iPhone companion\", \"notarize\", \"Mac App Store\", \"social media\", \"Instagram\", \"carousel\", \"post on X\", or \"/shipyard:launch\". If the folder has no .shipyard-app.json, do not stop: follow the new-app upgrade guide and do the full standard instead of the launch scripts."
---

# Shipyard launch

> Part of the Shipyard plugin. It needs the full plugin installed (https://github.com/philipposk/shipyard/blob/main/INSTALL.md): its scripts and key guard do not work on their own.

You take a working app (from `/shipyard:new-app`) to something real users can sign up for, trust and pay. You run every script. The student only does what a human must: buy a domain, paste DNS records at the registrar, verify their identity with Stripe, and pay store fees.


## Mandatory publication gate (every framework)

Read `${CLAUDE_PLUGIN_ROOT}/skills/launch/references/publication-gate.md` whenever building, publishing, or reviewing any app, including private and internal apps. This applies to Shipyard templates and general apps, including Vite and static HTML, before any framework-specific routing below. Run the applicable gate before first publication, after deployment on the real production address, and during every app review. Discovery checks apply only to public routes; private apps still require the audience, authentication, authorization and intentional noindex checks. Mark inapplicable public-discovery rows N/A with reasons. Record PASS, FAIL, PENDING or N/A with evidence for every row; do not claim publication readiness while required rows fail or are pending. A review-only request authorizes an audit and report, not fixes, publishing, account changes or submissions. The gate does not grant extra permissions or require unrelated launch services.

## Apple releases (Mac utility, iPhone companion, any Apple store or download)

When building a Mac utility, choosing an iPhone companion, or preparing an Apple release, read `${CLAUDE_PLUGIN_ROOT}/skills/launch/references/apple-app-release-playbook.md` and follow the sections that match the requested distribution path (Mac App Store, notarized direct download, both, iPhone companion, or a shell around the web app). Name the path in chat before any work. The playbook governs native Apple releases (paths A to D) for any app, Shipyard or not; the "stores need a Shipyard app" rule below covers only the Capacitor and Electron shells (path E).

## First: which app is this?

Run `node "${CLAUDE_PLUGIN_ROOT}/scripts/which-app.mjs" <app folder>` on the current folder when that folder is the app.

- The output says `shipyard`: this folder was made by Shipyard. Continue with the steps below.
- The output says `general`: an existing app Shipyard did not make. Do not stop. Do what runs without Shipyard scripts: domain email works on any domain (`email-check.mjs` and the email skill read public DNS). The go-live check, legal pages, payments and stores need a Shipyard app. The full upgrade lives in new-app's `references/upgrade.md`; offer it for everything else and start it only on a yes. Shared preflight: new-app's `references/which-app.md`.
- The output says `damaged`: `.shipyard-app.json` is here but broken. Say so. Do not treat the folder as a general app.

## Rules (always)

Read `${CLAUDE_PLUGIN_ROOT}/skills/new-app/references/working-rules.md` now, before any other step, and follow it. The rules below only add to it.

- Live Stripe keys, Resend keys and SMTP passwords never go in argv, files in the repo, or logs.
- **Never fake legal certainty.** Legal text and country notes are drafts and research, not legal or tax advice. Say "draft, have it checked" in chat, in `HANDOFF.md` and in the checklist. The public pages themselves do not carry that wording; the admin Health page does.
- Real money only after the student says so, in chat, for that step. Test mode first, always.
- After merging, redeploy with `deploy.mjs`.

## 0. Find the app and check setup

This step is only for a Shipyard app (see First). Use the current folder if it has `.shipyard-app.json`; otherwise `node "${CLAUDE_PLUGIN_ROOT}/scripts/profile.mjs" show` lists apps. If that folder is general, go back to First. Do not stop. Run `node "${CLAUDE_PLUGIN_ROOT}/scripts/setup-status.mjs"`. If the Shipyard app is not live yet, offer `/shipyard:new-app` and stop. An old Shipyard app without the launch pieces (signup modes, `/privacy`, account deletion, Health page): offer the upgrade in new-app's `references/upgrade.md` first.

## 1. Ask one question

"What do you want to do now?" Recommend the first one that is not done. Read the matching reference, then follow it:

1. **Own web address and real sign-up emails** -> `references/domain-email.md`
2. **Privacy and terms pages** -> `references/legal.md`
3. **Payments in test mode** -> `references/payments.md`
4. **Take real payments (go live)** -> `references/go-live.md`
5. **An email list (newsletter)** -> `references/newsletter.md`
6. **A phone or desktop app** -> `references/stores.md` (all the way to the App Store and Google Play: `stores-audit.md`, `stores-build.md`, `stores-listing.md`, `stores-gotchas.md`)
7. **Write and reply from my own address in Gmail** (after 1) -> `references/gmail-send-as.md`
8. **Check if I am ready** -> run the go-live check below, then `references/seo-performance.md` (search setup), `references/search-console.md` (Google verification and sitemaps) and `references/image-rights.md` (image sources audit)
9. **Social media profiles and posts** (X, Instagram, Facebook, LinkedIn, YouTube, Reddit) -> `references/social-media.md`
10. **Receive mail at my domain, ImprovMX, DMARC, owner emails** -> `/shipyard:email`

For options 2 and 4 also read `references/country.md` (rules differ by country: tax, company registration, consumer rights).

The order that works for most people: 1, 2, country checklist, 3, then 4. Payments need legal pages and a real address first.

## What each script does

All are in `${CLAUDE_PLUGIN_ROOT}/scripts/`, run with `node`:

- `launch-domain.mjs <appDir> <domain>` adds the domain to Vercel and prints the DNS table; `--check` waits until it works, then updates the app address and sign-in settings.
- `launch-email.mjs <appDir> --domain send.<domain>` sets up Resend and the Supabase sign-up emails; `--check` waits for verification; `--switch-to-verified` turns on confirmed sign-ups.
- `legal-generate.mjs <appDir>` writes `src/lib/legal-content.ts` from the profile, the modules and the services the app uses.
- `add-module.mjs <appDir> billing|newsletter` adds a feature (use `--dry-run` first if unsure). Then run `provision-supabase.mjs` (new tables), `npm install`, and `provision-vercel.mjs` (new settings).
- `stripe-setup.mjs <appDir> [--live]` makes products, prices, portal and webhook in Stripe.
- `add-shell.mjs <appDir> mobile|desktop` and `store-check.mjs <appDir>` for store apps.
- `launch-check.mjs <appDir> [--live]` is the go-live gate.

If a script is missing or a flag is rejected, run its `--help`, use what it says, and tell the student plainly; do not invent a workaround that touches keys.

## Changing the app and redeploying

Template changes (signup mode, legal text, plans) are code changes: branch, small commit with the student's OK, pull request, green checks, merge, `deploy.mjs`. Settings that start with `NEXT_PUBLIC_` are baked in at build time: after changing one in Vercel, redeploy. Regenerate legal text when a service or module is added, a price changes, or the company details change.

Before opening the pull request and again before merging:
- `main` must already build: `gh run list -b main -L 1` and the last Vercel deploy are green. If main is red, fix that in its own pull request first.
- The diff has no lockfile change the student didn't ask for (`git diff --name-only origin/main...HEAD`). A `package-lock.json` change without a `package.json` change is install noise: revert it with `git checkout origin/main -- package-lock.json`.
- Next.js is on the latest patch of its version (`npm view next@<major.minor> version`). Vercel refuses to build known-vulnerable versions (for example CVE-2025-66478), so an unpatched app can't ship any fix.
- Every push to a pull request and every merge is a Vercel build, and a free Vercel account has a daily deploy limit. Finish fixes locally and push once. Don't redeploy just to re-check. When changing several apps, merge them in small batches.

## Google sign-in shows the app's domain (before turning Google sign-in on)

Google's screen reads "Sign in to continue to <host>". With Supabase's redirect sign-in, the student's users would see `<ref>.supabase.co`. The template avoids that for free: `GoogleSignInButton` uses popup sign-in (`GoogleIdentityButton`, Google Identity Services, then `signInWithIdToken`), so Google shows the app's domain or brand. The redirect button is only the fallback. No Supabase custom domain is needed.
1. Set `NEXT_PUBLIC_GOOGLE_CLIENT_ID` in Vercel to the same Google client id used in Supabase → Auth → Providers → Google, then redeploy. Without it the app falls back to the redirect button and Google shows `supabase.co`.
2. Tell the student to add the production origin, such as `https://<their domain>` (and `https://www.<their domain>` if used), under **Authorized JavaScript origins** for that OAuth client in Google Cloud → APIs & Services → Credentials. Until then Google answers `redirect_uri_mismatch`.
3. Consent-screen branding (app name, logo, home page, privacy policy and terms from `references/legal.md`, support email on their domain) makes Google show the name. Submit it for verification.
4. Go-live check: open `https://accounts.google.com/o/oauth2/v2/auth?client_id=<client id>&redirect_uri=storagerelay://https/<host>?id=x&response_type=id_token&scope=openid%20email&nonce=n` (or sign in for real). It must say "to continue to" the app's domain or name, not `supabase.co`, and not `redirect_uri_mismatch`. If it doesn't, it's a cross: fix it, or write it in `HANDOFF.md` as a known limit.

**Pending state is part of launch.** Before launch (and in every review), click each sign-in and sign-up button twice quickly on the live address: one popup or redirect, a spinner with "Signing in…" in the same box, every other sign-in control disabled, and the button back after a closed Google popup or the Back button. The return page must show "Signing you in…", never the form. If an app lacks it, add it from `${CLAUDE_PLUGIN_ROOT}/skills/new-app/references/sign-in-pending.md` before launch; list it as FAIL in a review-only report.

**A second domain is part of launch when there is one.** If the app is also served on a mirror address, follow `references/second-domain.md` (in the new-app skill): the mirror is listed in Supabase Redirect URLs and as an Authorized JavaScript origin on the Google client, sign-in works on it, and canonical, `og:url`, robots and sitemap name only the primary address.

## Go-live check

`node "${CLAUDE_PLUGIN_ROOT}/scripts/launch-check.mjs" <appDir>` (add `--live` before taking real money). It runs the full verify plus launch checks (legal pages, domain, email, Stripe objects, account deletion, store files). Show the tick/cross list. For each cross say what it means for their users, then fix it or give the one thing the student must do. The admin Health page (`/admin/health`, admins only) shows the same kind of list on the live site. Also register an outside uptime check on `https://<the app>/api/health`, expecting 200 (interval and alerts: the ops skill's `references/health.md`).

## Hand off

- Add a "Launch" section to `HANDOFF.md`: what is on (domain, email, payments mode, shells), how to regenerate the legal pages, how to run the check, and the words: "The privacy policy and terms are a draft made from your settings. Have them checked, especially before taking real payments. Country notes in `LAUNCH-CHECKLIST.md` are research, not legal or tax advice."
- Update the profile through the scripts, not by hand.
- Final message: what is now live, what was checked, what was not, and what the student does next. Short.
- Once the go-live check passes and the app is live on its own address, offer the video in one line, and start it only on a yes: "Want a short product video for your launch, with an AI voice (`/shipyard:video`)? It takes 2 to 4 hours of back-and-forth and a big share of your plan's usage, and the voice costs a few cents per minute." Do not offer it again in the same chat if they said no.
