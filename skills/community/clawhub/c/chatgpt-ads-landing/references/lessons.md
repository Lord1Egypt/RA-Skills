# Production Lessons & Verification Traps

Concrete pitfalls encountered in real ChatGPT Ads landing page builds and live verifications.

## Working with Client Material
- **Separate content updates from visual changes.** When asked to update copy or campaign terms, edit content only — do not restyle layouts or CSS uninvited.
- **Never invent claims or numbers.** Every discount, eligibility threshold, price, and guarantee must come directly from the client's brief or official site. Leave `TODO[...]` and ask when something is missing.
- **Do not use client trademarks or logos without authorization.** Default to a clean neutral geometric mark (`favicon.svg` + PNG touch icons) until the brand supplies approved logo assets.
- **Keep `pnpm dev` stopped before packaging or deploying.** Concurrent rebuilds from `dev.js` and `build.js`/`package.js` can overwrite `dist/` assets mid-flight and trigger false missing-asset failures.

## Verification Traps
- **Always byte-compare live vs local build (`verify.mjs --dist`).** Uploading an older ZIP or hitting stale CDN cache is the #1 cause of "I fixed it but canonical/pixel is still old."
- **Ads Manager event streams have a short live window (~15 minutes).** An empty stream an hour after testing proves nothing. In Chrome DevTools Network tab, filter for `events` (`bzr.openai.com`) and inspect the JSON request payload — event names are in the POST body, not the URL.
- **Ignore `<lastmod>`-only diffs in `sitemap.xml`.** `build.js` stamps the current build date on each run; `verify.mjs --dist` ignores `<lastmod>` so rebuild dates do not look like undeployed changes.
- **Confirm your proxy/VPN exit country before running OpenAI checks.** From restricted egress regions, OpenAI SDK endpoints and policy pages return HTTP `403`. Use `--no-proxy-server` if you need to test direct egress without inheriting a system proxy.
- **Some destination brand sites use bot-mitigation WAFs (Incapsula / Akamai / Cloudflare).** `curl` may receive a challenge page even when real browsers load normally; test destination redirects in Chrome, and test your own landing page with `OAI-AdsBot` via local `verify.mjs` or the online checker at `https://chatgpt-ads-checker.pages.dev/?ref=clawhub` *(note: the online checker receives the public URL you submit; only pass public URLs without secrets or tokens)*.
- **Never test cookies on `file://` URLs.** `localStorage` works on `file://`, but Pixel cookies require `http://localhost` or HTTPS.
- **Gracefully close Chrome before revisit tests** (`scripts/lib/cdp.mjs` handles this) so `localStorage` consent choices flush to disk.
- **Disable `scroll-behavior: smooth` before mid-page screenshots** so captures do not land mid-animation.

## Compliance Framing
- **Never escalate recommendations to "OpenAI requires."** Distinguish three categories clearly:
  1. **OpenAI requires** (quoted from `references/openai-requirements.md` or live official docs);
  2. **Regional privacy law typically expects** (`references/privacy-consent.md`, informational only);
  3. **Checklist recommendation** (such as 300+ static words or `FAQPage` JSON-LD).
- **Avoid brittle template-class assertions on custom HTML.** When auditing hand-crafted pages, inspect semantic HTML and rendered text rather than assuming starter class names.

## Geo Routing & Consent Nuances
- **Static sites have no server-side IP.** IANA time zone is the instant default signal (cleanly separating markets like US vs CA vs GB); optional IP lookup (`ipLookup: true`, 2s timeout) overrides after load only when the detected country matches a key in `routing.sites`.
- **Always state the exact `routing.fallback` destination.** Visitors outside listed countries land on `routing.fallback` — confirm that fallback matches the advertiser's intended global site.
- **Consent runs before Pixel init and never waits on IP.** UK/EU consent is triggered synchronously via time zone / browser language before `oaiq("init")` executes; document the edge case of a UK/EU IP visitor whose device time zone is set elsewhere.
- **Check exact CTA destination equivalence.** When testing geo routing, compare full resolved `href` values (including UTM + `oppref` query params), not hostnames alone.
