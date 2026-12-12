# ChatGPT Ads Landing Page

<p>
  <img src="https://img.shields.io/badge/OAI--AdsBot-Ready-10B981?style=flat-square&labelColor=1E293B" alt="OAI-AdsBot Ready" height="22" />
  <img src="https://img.shields.io/badge/Pre--Launch_Gate-26_Checks-0EA5E9?style=flat-square&labelColor=1E293B" alt="26 Pre-Launch Checks" height="22" />
  <img src="https://img.shields.io/badge/OpenAI_Pixel-oaiq_%C2%B7_HTTP_202-6366F1?style=flat-square&labelColor=1E293B" alt="OpenAI Pixel oaiq HTTP 202" height="22" />
  <img src="https://img.shields.io/badge/License-MIT--0-0F766E?style=flat-square&labelColor=1E293B" alt="MIT-0 License" height="22" />
</p>

A static-first AI agent skill (Markdown playbook + static page engine + Node verification scripts) for building, checking, deploying, and live-verifying **static landing pages for ChatGPT / OpenAI Ads** campaigns.

Not affiliated with OpenAI. OpenAI's official documentation is always the source of truth; this skill turns those technical rules into repeatable pre-launch checks.

- **ClawHub**: [clawhub.ai/xt-studio/skills/chatgpt-ads-landing](https://clawhub.ai/xt-studio/skills/chatgpt-ads-landing) (`clawhub install chatgpt-ads-landing`)
- **Free Online Pre-Check & Browser Suite**: [chatgpt-ads-checker.pages.dev](https://chatgpt-ads-checker.pages.dev/?ref=clawhub)
- **Open-Source CLI Companion**: [github.com/xt-felix/chatgpt-ads-toolbox](https://github.com/xt-felix/chatgpt-ads-toolbox)

## What It Does

- **Static-first HTML for `OAI-AdsBot`**: Builds self-contained static pages from `page.json` + `index.html` so copy, headings, JSON-LD, privacy links, and fallback CTAs remain readable with JavaScript off and zero auto-redirects.
- **26 automated pre-launch checks** (`scripts/check.js`): `robots.txt` (`OAI-AdsBot` / `OAI-SearchBot`), `sitemap.xml`, single `<h1>`, JSON-LD `FAQPage` alignment with visible copy, placeholder guard (`TODO[...]` / `REPLACE_WITH_*`), OpenAI Pixel (`oaiq`), UK/EU `consent` ordering before Pixel init (automatically omits `<noscript>` pixel fallback when `consent.countries` is configured), local asset integrity, and size limits.
- **OpenAI Measurement Pixel (`oaiq`) + UTM / `oppref` forwarding + Geo routing**: Progressive enhancement via `shared/lp.js` and `shared/geo.js` (optional client-side IP country fallback uses `cloudflare.com/cdn-cgi/trace` or `api.country.is`).
- **Deploy anywhere**: Ships cleanly to **Cloudflare Pages**, **Vercel**, **Netlify**, or any static ZIP host.
- **Cloud + Live Chrome verification**: Instant cloud egress check (`scripts/cloud-check.mjs`) plus full local Chrome verification (`scripts/verify.mjs`) for byte-exact `live == build`, `bzr.openai.com` HTTP `202`, per-country routing, and UK/EU consent behavior.

## Quick Start

Prerequisites: Node 22+, `pnpm`, Google Chrome (only for local `verify.mjs`), your preferred static host CLI (`wrangler`, `vercel`, or `netlify`), and an overseas egress only if testing live OpenAI Pixel `202` delivery from restricted networks.

```bash
node scripts/init-repo.mjs ./my-landing        # scaffold the engine into an empty folder
node scripts/new-page.mjs ./my-landing my-page # create pages/my-page from the starter
cd my-landing && pnpm install
# Fill pages/my-page/page.json and pages/my-page/index.html
pnpm build && pnpm check my-page               # run all 26 offline checks

# Deploy to Cloudflare Pages (or Vercel / Netlify / static ZIP via `pnpm package my-page`)
wrangler pages deploy dist/my-page --project-name my-campaign

# Verify live:
# 1) Cloud OAI-AdsBot & WAF check — sends ONLY the public URL you pass to
#    https://chatgpt-ads-checker.pages.dev/api/skill-check (do not pass confidential URLs or tokens)
node ../scripts/cloud-check.mjs https://my-campaign.pages.dev/
# 2) Full local Chrome check (live == build, Pixel 202, Geo, Consent)
node ../scripts/verify.mjs https://my-campaign.pages.dev/ --dist dist/my-page
```

With OpenClaw, Claude Code, or any Agent Skills client (using the installed `clawhub` CLI):

```bash
clawhub install chatgpt-ads-landing
```

Then ask in plain language: *"Build a ChatGPT Ads landing page for `<brand>` targeting US and UK, verify `OAI-AdsBot` and Pixel events, and deploy to Cloudflare Pages."*

## Online Companion & Support

- [10-second Online Readiness Checker](https://chatgpt-ads-checker.pages.dev/?ref=clawhub) — no Chrome or proxy setup required
- [ChatGPT Ads Browser Suite](https://chatgpt-ads-checker.pages.dev/tools?ref=clawhub) — Ad Preview, Pixel/CAPI Builder, UTM Builder, Feed Validator
- [Done-For-You Compliance Audit ($149) & Turnkey Build ($499)](https://chatgpt-ads-checker.pages.dev/contact?ref=clawhub-dfy)

## Limits

- Heuristics such as the 300-word static-copy threshold and `FAQPage` schema are pre-launch recommendations, not hard OpenAI approval guarantees.
- Default geo routing covers ~40 IANA time zones plus optional IP lookup; add entries to `assets/engine/shared/geo.js` for additional markets.

## License

MIT-0 — see `LICENSE`.
