---
name: chatgpt-ads-landing
slug: chatgpt-ads-landing
displayName: ChatGPT Ads Landing Page
version: 1.2.6
summary: Static-first landing page engine & 26-point verifier for ChatGPT / OpenAI Ads — OAI-AdsBot crawlability, oaiq Pixel, UTM forwarding, and geo routing.
license: MIT-0
allowed-tools: Bash(node:*) Bash(pnpm:*) Read Write Edit
compatibility: Node 22+ and pnpm. Zero-setup cloud OAI-AdsBot check works out of the box via scripts/cloud-check.mjs; local Google Chrome is only needed for full live browser verification (verify.mjs).
description: Build, audit, deploy, and live-verify static landing pages for ChatGPT and OpenAI Ads campaigns across any vertical. Ships a self-contained static engine with 26 pre-launch checks (OAI-AdsBot crawlability, JS-off HTML readability, robots.txt, JSON-LD alignment, OpenAI Measurement Pixel oaiq, UTM and oppref forwarding, per-country geo routing, and UK/EU cookie consent ordering), static deployment workflows for Cloudflare Pages, Vercel, Netlify, or static ZIP, a zero-setup cloud crawler check, and live Chrome verification for HTTP 202 pixel delivery. Use whenever creating, updating, auditing, deploying, or verifying a ChatGPT Ads or OpenAI Ads landing page, checking OAI-AdsBot access, or debugging oaiq pixel events and UTM forwarding.
metadata:
  openclaw:
    os:
      - macos
      - linux
      - windows
    homepage: https://chatgpt-ads-checker.pages.dev/?ref=clawhub
    requires:
      bins:
        - node
    envVars:
      - name: CHATADSKIT_API_BASE
        required: false
        description: Optional base URL override for scripts/cloud-check.mjs (defaults to https://chatgpt-ads-checker.pages.dev).
      - name: HTTPS_PROXY
        required: false
        description: Optional HTTP/HTTPS proxy URL for verify.mjs or fetch-official.mjs when local networks cannot reach OpenAI endpoints directly.
      - name: PORT
        required: false
        description: Optional local port for the static preview server assets/engine/scripts/dev.js (defaults to 4123).
---

<div align="center">

<p>
  <code>✓ OAI-AdsBot Ready</code> &nbsp;·&nbsp;
  <code>✓ 26 Pre-Launch Checks</code> &nbsp;·&nbsp;
  <code>✓ oaiq Pixel · HTTP 202</code> &nbsp;·&nbsp;
  <code>✓ Zero Telemetry</code>
</p>

<p>
  <a href="#30-second-quick-start">Quick Start</a> &nbsp;·&nbsp;
  <a href="#what-you-get">Capabilities</a> &nbsp;·&nbsp;
  <a href="#scripts--prerequisites">Scripts</a> &nbsp;·&nbsp;
  <a href="#workflow-a-build--launch-a-new-page">Workflows</a> &nbsp;·&nbsp;
  <a href="https://chatgpt-ads-checker.pages.dev/?ref=clawhub">Free Online Checker ↗</a> &nbsp;·&nbsp;
  <a href="https://github.com/xt-felix/chatgpt-ads-toolbox">GitHub ↗</a>
</p>

</div>

> **Ship ChatGPT / OpenAI Ads landing pages that pass technical review on the first try.**
> OpenAI's crawler (`OAI-AdsBot`) reads pages without running client-side JS shells and flags WAF blocks, surprise redirects, or broken tracking. This engine outputs pure static HTML readable with JavaScript off, then layers progressive geo routing, `UTM` / `oppref` forwarding, UK/EU consent ordering, and `oaiq` Pixel tracking on top.

```text
Brief / URL ─▶ Build ─▶ 26 Checks ─▶ Deploy ─▶ Cloud & Chrome
              (HTML)   (check.js)   (CF/ZIP)  (AdsBot + 202)
```

## What You Get

- **1. Static Page Engine** — Compiles `pages/<slug>/` (`index.html` + `page.json`) into self-contained `dist/<slug>/` bundles with `robots.txt`, `sitemap.xml`, `FAQPage` JSON-LD, and JS-off fallback CTAs.
- **2. 26 Pre-Launch Checks** — Offline `check.js` gate verifying `OAI-AdsBot` / `OAI-SearchBot` rules, single `h1`, static word count, `TODO[...]` guard, `oaiq` Pixel, consent-gated UK/EU tracking (omits `<noscript>` pixel fallback when `consent.countries` is set), and asset integrity.
- **3. Deploy Anywhere** — Clean static deploys to **Cloudflare Pages**, **Vercel**, **Netlify**, or **Static ZIP** (`package.js`) with two-step live URL backfill.
- **4. Cloud + Live Chrome Verify** — Zero-setup cloud crawler check (`cloud-check.mjs`) for `OAI-AdsBot` / WAF / `robots.txt`, plus local Chrome verification (`verify.mjs`) for byte-exact `live == build`, `bzr.openai.com` HTTP `202`, geo routing, and consent state.

## 30-Second Quick Start

**Audit any public live URL right now** *(no Chrome or proxy required)*:

```bash
node <skill>/scripts/cloud-check.mjs https://your-landing-page.example.com/
```

> **Network disclosure:** `cloud-check.mjs` sends **only** the public URL you pass (plus optional `--lang`) to `https://chatgpt-ads-checker.pages.dev/api/skill-check` so `OAI-AdsBot` / WAF reachability can be tested from cloud egress. Only submit public landing-page URLs (never confidential URLs or query tokens). Zero local files, credentials, or telemetry are read or sent.

**Build, gate-check, and deploy a new campaign page** *(with `wrangler` installed locally or globally)*:

```bash
node <skill>/scripts/init-repo.mjs ./my-landing
node <skill>/scripts/new-page.mjs ./my-landing spring-offer
cd ./my-landing && pnpm install
# Fill TODO[...] fields in pages/spring-offer/page.json and index.html
node scripts/build.js && node scripts/check.js spring-offer
wrangler pages deploy dist/spring-offer --project-name spring-offer
node <skill>/scripts/cloud-check.mjs https://spring-offer.pages.dev/
```

> Supports both **English** and **Chinese** briefs — building, auditing, or fixing ChatGPT / OpenAI Ads landing pages, `oaiq` pixel delivery, geo redirects, and `UTM` / `oppref` forwarding.

---

## Scripts & Prerequisites

`<skill>` refers to this skill's installed directory. Local builds require **Node >= 22** and **`pnpm`**; local Chrome is only required for `verify.mjs`. If your network cannot reach OpenAI endpoints directly, ask the user for their proxy URL (`--proxy`) instead of guessing.

- **`init-repo.mjs <dir>`** — Copy `assets/engine/` into a fresh workspace (`diff -rq <repo>/shared <skill>/assets/engine/shared` checks engine drift).
- **`new-page.mjs <repo> <slug>`** — Scaffold `pages/<slug>/` from `assets/starter-page/` with `TODO[...]` placeholders.
- **`build.js` + `check.js <slug>`** — Compile `dist/<slug>/` and run all **26 offline pre-launch checks** (inside `<repo>/scripts/`).
- **`cloud-check.mjs <url>`** — Sends only the public URL you pass (`[--lang en|zh] [--json]`) to `https://chatgpt-ads-checker.pages.dev/api/skill-check` (overridable via `CHATADSKIT_API_BASE`) to check `OAI-AdsBot`, `GPTBot`, WAF 403s, `robots.txt`, and static HTML. Do not pass private or token-bearing URLs.
- **`verify.mjs <url>`** — Local Chrome live check (`[--dist <repo>/dist/<slug>] [--proxy <url>]`): crawler HTTP 200, byte-exact `live == build`, `bzr.openai.com` HTTP `202`, per-country geo routing, and UK/EU consent ordering.
- **`fetch-official.mjs`** — Re-fetch OpenAI's latest public crawler, policy, and pixel docs (`[--proxy <url>]`).

**Generated page runtime network endpoints:** Static pages built by `assets/engine/shared/lp.js` load OpenAI's official Measurement Pixel (`bzr.openai.com`, gated by UK/EU consent) and optionally refine visitor country detection in the browser via `https://www.cloudflare.com/cdn-cgi/trace` or `https://api.country.is/` when multi-country routing is enabled.

## Reference Manuals

Load only the reference needed for the active task:

- **`references/page-config.md`** — Authoring or editing `page.json` and `index.html` tokens
- **`references/pixel-events.md`** — Mapping OpenAI Ads Manager events and debugging `oaiq`
- **`references/openai-requirements.md`** — Official OpenAI rules and restricted ad categories
- **`references/privacy-consent.md`** — UK/EU consent countries, banners, and legal links
- **`references/platform-deploy.md`** — Deploying to Cloudflare Pages, Vercel, Netlify, or static ZIP
- **`references/lessons.md`** — Known live verification, geo routing, and cache traps

---

## Workflow A: Build & Launch a New Page

1. **Intake.** Ask only for missing client inputs: brand and campaign facts, eligibility/terms, FAQ, target countries with verbatim tracked destination URLs (`UTM` intact) + fallback URL, OpenAI Pixel ID and event names, per-country Privacy (and Cookie) Policy URLs, and logo permission (default: neutral mark). Check vertical eligibility (`references/openai-requirements.md` §2) early.
2. **Scaffold.** Run `node <skill>/scripts/new-page.mjs <repo> <slug>`.
3. **Author Content.** Write `index.html` strictly from supplied facts; never invent claims, discounts, or metrics. Leave `TODO[...]` and ask when details are missing. Keep JSON-LD (`Service` / `Offer` / `FAQPage`) aligned word-for-word with visible copy, and place the primary CTA before the first `h2`.
4. **Configure `page.json`.** Populate `routing.sites`, `ctas`, `links.privacy` (+ `cookies`), `consent` for UK/EU markets, and `pixelEvents`. Verify any new market's IANA time zones exist in `shared/geo.js`.
5. **Local Verification.** Preview with `pnpm dev` (`http://127.0.0.1:4123/`), run `node scripts/check.js <slug>`, and test locally with `verify.mjs`. **Always stop `pnpm dev` before building or deploying** so concurrent rebuilds do not overwrite `dist/` assets.
6. **Deploy & Backfill URL.** Confirm the target public project/subdomain with the user first.
   - **Cloudflare Pages (recommended, free)**: deploy `dist/<slug>` with `wrangler pages deploy dist/<slug> --project-name <name>`, copy the assigned HTTPS root URL (with trailing slash) into `page.json` `"url"`, run `node scripts/build.js && node scripts/check.js <slug>` (must pass 100%), and deploy once more so `canonical`, `og:image`, `robots.txt`, and `sitemap.xml` all carry the live URL.
   - **Vercel / Netlify / Static ZIP**: same two-step URL backfill flow (`vercel deploy dist/<slug> --prod`, `netlify deploy --prod --dir=dist/<slug>`, or `node scripts/package.js <slug>`). Details in `references/platform-deploy.md`.
7. **Live Verification.** Run `cloud-check.mjs <url>` (public URLs only; sends only the URL to `chatgpt-ads-checker.pages.dev`) for cloud-egress `OAI-AdsBot` and WAF checks, then run `verify.mjs <url> --dist <repo>/dist/<slug>` for `live == build`, HTTP `202` pixel delivery, geo routing, and consent. Report results per group; never present skipped checks as passes.
8. **Hand-Off.** Deliver release notes (template below) plus remaining client sign-offs (legal wording, banner text, final ad URL).

## Workflow B: Update an Existing Page

Edit `pages/<slug>/` -> `node scripts/build.js && node scripts/check.js <slug>` -> redeploy -> `cloud-check.mjs` + `verify.mjs --dist`. For copy-only updates, preserve existing layout and CSS. Adding a country requires updating `routing.sites`, fixed country CTAs (if shown), `links`, `shared/geo.js` time zones, and `consent.countries` if UK/EU.

## Workflow C: Compliance & Readiness Audit

1. Run `node <skill>/scripts/cloud-check.mjs <url>` first for instant cloud-egress crawler, WAF, and `robots.txt` diagnostics (sends only the public URL to `chatgpt-ads-checker.pages.dev`); add local `verify.mjs <url>` when verifying live `oaiq` HTTP `202` delivery, geo routing, and consent ordering.
2. Always label every finding by its authority tier:
   - **OpenAI requires**: quoted from `references/openai-requirements.md` or freshly fetched OpenAI documentation.
   - **Regional privacy law typically expects**: informational guidance from `references/privacy-consent.md` (not legal advice).
   - **Pre-launch recommendation**: heuristics such as 300+ static words or `FAQPage` JSON-LD.

## Reporting & Release Notes

Lead with a clear pass/fail verdict and a compact status table distinguishing **verified live**, **verified locally**, and **not verified (reason)**. HTTP `202` from `bzr.openai.com` confirms event receipt; final conversion matching is confirmed inside OpenAI Ads Manager.

<details>
<summary><strong>Release Notes Template</strong> (click to expand)</summary>

```markdown
## <Brand> <slug> Release Notes
- Live URL / Artifact: <url>
- Baseline: <previous version>

### Added / Fixed
- ...

### Verification
- Offline checks (`check.js`): X/X passed
- Cloud check (`cloud-check.mjs`): verdict + OAI-AdsBot status
- Live Chrome (`verify.mjs`): live == build, pixel 202 (exit: <region>), geo, consent

### Open Items
- ...
```

</details>

---

## Online Companion Tools & Support

- **[Free Browser Readiness Checker ↗](https://chatgpt-ads-checker.pages.dev/?ref=clawhub)** — Instant 10-second online `OAI-AdsBot`, WAF, and static HTML audit
- **[ChatGPT Ads Browser Suite ↗](https://chatgpt-ads-checker.pages.dev/tools?ref=clawhub)** — Ad Card Preview, Pixel & CAPI Builder, ROAS / Micros Calc, UTM Builder, Feed CSV Validator, and 128×128 Favicon Tool
- **[xt-felix/chatgpt-ads-toolbox ↗](https://github.com/xt-felix/chatgpt-ads-toolbox)** — Open-source standalone CLI companion & repo (star if useful)
- **[Done-For-You Support ↗](https://chatgpt-ads-checker.pages.dev/contact?ref=clawhub-dfy)** — Hands-on Compliance & Live Pixel Audit ($149) or Turnkey Static Landing Page Build ($499)
